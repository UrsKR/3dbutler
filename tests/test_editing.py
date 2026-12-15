"""Step 2c: editing the record except the title (SPEC-006 DET-05, DET-05b, DET-13;
SPEC-002 MOD-04, MOD-07, MOD-09; SPEC-004 ADD-12)."""

import json

import pytest
from conftest import STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.editing import ConcurrentChange, InvalidSourceLinks, fingerprint, update_model
from threedbutler.importer import ImportRejected, UploadedFile, import_model
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CHANGES = {"description": "Printed in PETG.\nNeeds screws.", "source_urls": "https://example.org/a\n\nhttps://example.org/b\n",
           "creator_name": "Maker Max", "license": "CC BY 4.0"}


@pytest.fixture
def model(library):
    return make_model(library, "Home/Lid holder", id=ID, keywords=["kitchen"], custom_field="kept",
                      original_title="Old", license="CC0")


def sidecar(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))


# --- editing module (MOD-04, MOD-07, MOD-09, DET-05b) -----------------------------------------

def test_update_saves_fields(model):
    """DET-05, MOD-04: including the fetched fields."""
    stamp = fingerprint(model)
    update_model(model, stamp, **CHANGES)
    data = sidecar(model)
    assert data["description"] == "Printed in PETG.\nNeeds screws."
    assert data["source_urls"] == ["https://example.org/a", "https://example.org/b"]
    assert (data["creator_name"], data["license"]) == ("Maker Max", "CC BY 4.0")
    assert data["original_title"] == "Old"  # Q-104: no longer edited, kept untouched (MOD-07)


def test_update_keeps_everything_else(model):
    """MOD-07: unknown fields survive; id, title, keywords and creation time stay."""
    before = sidecar(model)
    update_model(model, fingerprint(model), **CHANGES)
    data = sidecar(model)
    for name in ("id", "title", "keywords", "created_at", "custom_field"):
        assert data[name] == before[name]
    assert data["updated_at"] != before["updated_at"]


def test_empty_values_are_cleared(model):
    update_model(model, fingerprint(model), description="  ", source_urls="",
                 creator_name="", license="")
    data = sidecar(model)
    assert data["description"] == "" and data["source_urls"] == []
    assert data["creator_name"] is None and data["license"] is None


def test_duplicate_source_links_are_merged(model):
    update_model(model, fingerprint(model), **{**CHANGES, "source_urls": "https://a.org\nhttps://a.org\n"})
    assert sidecar(model)["source_urls"] == ["https://a.org"]


def test_invalid_source_links_save_nothing(model):
    """DET-05b AC-7."""
    before = snapshot(model)
    with pytest.raises(InvalidSourceLinks) as error:
        update_model(model, fingerprint(model), **{**CHANGES, "source_urls": "https://ok.org\nftp://example.org/x\nnot a link"})
    assert error.value.entries == ["ftp://example.org/x", "not a link"]
    assert "ftp://example.org/x" in str(error.value)
    assert snapshot(model) == before


def test_change_elsewhere_is_detected(model):
    """MOD-09 AC-5: saved from a second tab in between."""
    stamp = fingerprint(model)
    update_model(model, fingerprint(model), **{**CHANGES, "creator_name": "Second tab"})
    before = snapshot(model)
    with pytest.raises(ConcurrentChange):
        update_model(model, stamp, **CHANGES)
    assert snapshot(model) == before
    assert sidecar(model)["creator_name"] == "Second tab"


def test_hand_edit_without_new_timestamp_is_detected(model):
    """MOD-09: the content is compared, not only updated_at."""
    stamp = fingerprint(model)
    data = sidecar(model)
    data["description"] = "edited by hand"
    (model / "3dbutler.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    with pytest.raises(ConcurrentChange):
        update_model(model, stamp, **CHANGES)


def test_library_add_replaces_existing_entry(model, library):
    """The index shows the saved values without a full rescan (as ADD-47)."""
    index = Library(library)
    update_model(model, fingerprint(model), **CHANGES)
    entry = index.add(model)
    assert len(index.models) == 1
    assert index.get(ID) is entry and entry.record.creator_name == "Maker Max"


# --- import dialog follows DET-05b (ADD-12) ----------------------------------------------------

def test_import_refuses_typed_non_web_link(library, tmp_path):
    """ADD-12: refused with a message naming the entry; nothing is created."""
    stl = tmp_path / "a.stl"
    stl.write_bytes(STL_BYTES)
    with stl.open("rb") as stream, pytest.raises(ImportRejected, match="ftp://example.org/x"):
        import_model(library, "Clip", [UploadedFile("a.stl", stream)], source_urls=["ftp://example.org/x"])
    assert not any(library.iterdir())


def test_import_dialog_refuses_non_web_link(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    client = TestClient(create_app(config_dir), base_url=BASE)
    response = client.post("/models", data={"title": "Clip", "source_urls": "javascript:alert(1)"},
                           files={"files": ("a.stl", STL_BYTES)})
    assert response.status_code == 400
    assert "javascript:alert(1)" in response.text
    assert not any(library.iterdir())


# --- web (DET-05, DET-05b, MOD-09) -----------------------------------------------------------------

@pytest.fixture
def client(config_dir, library, model):
    save_settings(config_dir, Settings(library, 8765))
    return TestClient(create_app(config_dir), base_url=BASE)


def form(client, **changes):
    page = client.get(f"/models/{ID}/edit").text
    marker = 'name="fingerprint" value="'
    start = page.index(marker) + len(marker)
    return {**CHANGES, "fingerprint": page[start:page.index('"', start)], **changes}


def test_details_page_has_edit_link(client):
    assert f'href="/models/{ID}/edit"' in client.get(f"/models/{ID}").text


def test_edit_page_is_prefilled(client):
    page = client.get(f"/models/{ID}/edit")
    assert page.status_code == 200
    assert 'value="CC0"' in page.text
    assert "Original title" not in page.text and 'name="original_title"' not in page.text  # Q-104
    assert 'name="fingerprint"' in page.text
    assert 'name="title" value="Lid holder"' in page.text  # step 2i: the title is edited here too


def test_save(client, model):
    """DET-05: saved, back on the details page, overview updated."""
    response = client.post(f"/models/{ID}/edit", data=form(client), follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    assert "Maker Max" in client.get(f"/models/{ID}").text
    assert 'id="model-count">1 model<' in client.get("/", params={"q": "maker max"}).text


def test_save_invalid_link_keeps_input(client, model):
    """DET-05b AC-7."""
    before = snapshot(model)
    response = client.post(f"/models/{ID}/edit", data=form(client, source_urls="ftp://example.org/x"))
    assert response.status_code == 400
    assert "ftp://example.org/x" in response.text
    assert 'value="Maker Max"' in response.text  # the user's input is not lost
    assert snapshot(model) == before


def test_save_after_change_elsewhere(client, model):
    """MOD-09 AC-5: nothing saved, the user is asked to reload; the input stays visible."""
    first = form(client)
    second = form(client, creator_name="Second tab")
    assert client.post(f"/models/{ID}/edit", data=second, follow_redirects=False).status_code == 303
    response = client.post(f"/models/{ID}/edit", data=first)
    assert response.status_code == 409
    assert "changed" in response.text and f'href="/models/{ID}/edit"' in response.text
    assert 'value="Maker Max"' in response.text
    assert sidecar(model)["creator_name"] == "Second tab"


def test_edit_unknown_model(client):
    assert client.get("/models/unknown/edit").status_code == 404
    assert client.post("/models/unknown/edit", data=CHANGES).status_code == 404


def test_edit_refuses_foreign_origin(client, model):
    before = snapshot(model)
    response = client.post(f"/models/{ID}/edit", data=form(client), headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert snapshot(model) == before
