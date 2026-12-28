"""Editing in place (specs/areas/editing-in-place.md)."""

import json
import re
import shutil

import pytest
from conftest import client_for, make_group, make_model, sidecar, snapshot

from threedbutler.editing import fingerprint
from threedbutler.settings import load_settings
from threedbutler.sidecar import read_sidecar

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e71"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e72"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e73"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
PAGE = f"/models/{HOOK}"
CHANGE = {"creator_name": "Ann", "title": "Pot", "source_urls": "https://example.org/a"}


@pytest.fixture
def web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, keywords=["wall"], license="CC BY 4.0", description="Holds.")
    make_group(library, "Home/Shelf", SHELF)
    make_model(library, "Home/Shelf/Cloud", id=CLOUD)
    return client_for(config_dir, library, follow_redirects=False)


def change(web, address, value):
    stamp = web.get(address).json()["fingerprint"]
    return web.post(address, data={"value": value, "fingerprint": stamp})


@pytest.fixture
def model(library):
    return make_model(library, "Home/Lid rack", id=ID, keywords=["kitchen"], custom_field="kept",
                      original_title="Old", license="CC0")


@pytest.fixture
def rack_client(config_dir, library, model):
    return client_for(config_dir, library)


def stamp(client, field="creator_name"):
    return client.get(f"{PAGE}/fields/{field}").json()["fingerprint"]


def save(client, field, value):
    return client.post(f"{PAGE}/fields/{field}", data={"value": value, "fingerprint": stamp(client, field)})


def cursor_forced(web):
    return "data-system-cursor" in web.get(f"/models/{HOOK}").text.split("<head>")[0]


# --- saving (INE-07) ----------------------------------------------------------------------------------------

def test_the_current_value_is_offered(web, library):
    """INE-07: the panel starts from the stored value."""
    assert web.get(f"/models/{HOOK}/fields/license").json()["value"] == "CC BY 4.0"
    assert web.get(f"/models/{HOOK}/fields/creator_name").json()["value"] == ""
    change(web, f"/models/{HOOK}/fields/source_urls", "https://example.org/a\nhttps://example.org/b")
    assert web.get(f"/models/{HOOK}/fields/source_urls").json()["value"] == "https://example.org/a\nhttps://example.org/b"


def test_an_unchanged_value_writes_nothing(web, library):
    before = sidecar(library / "Home" / "Hook")
    assert change(web, f"/models/{HOOK}/fields/license", "CC BY 4.0").status_code == 200
    assert sidecar(library / "Home" / "Hook") == before


@pytest.mark.parametrize(("address", "folder", "name"), [
    (f"/models/{HOOK}", "Home/Hook", "3dbutler.json"), (f"/groups/{SHELF}", "Home/Shelf", "3dbutler-group.json")])
def test_a_field_changed_elsewhere(web, library, address, folder, name):
    """INE-34, AC-LIB-13 (MOD-09)."""
    stamp = web.get(f"{address}/fields/description").json()["fingerprint"]
    data = sidecar(library / folder, name) | {"description": "by hand"}
    (library / folder / name).write_text(json.dumps(data), encoding="utf-8")
    answer = web.post(f"{address}/fields/description", data={"value": "typed", "fingerprint": stamp})
    assert answer.status_code == 409 and "Nothing was saved" in answer.json()["error"]
    assert sidecar(library / folder, name)["description"] == "by hand"


@pytest.mark.parametrize("address", [f"/models/{HOOK}/fields/created_at", f"/models/{HOOK}/fields/id", "/models/none/fields/license",
                                     "/groups/none/fields/description"])
def test_other_fields_and_models_are_refused(web, address):
    assert web.get(address).status_code == 404
    assert web.post(address, data={"value": "x", "fingerprint": ""}).status_code == 404


def test_edit_refuses_foreign_origin(rack_client, model):
    before = snapshot(model)
    data = {"fingerprint": fingerprint(model), "part_file": "model.stl", "part_name": "x"}
    for address in ("edit", "fields/creator_name"):
        response = rack_client.post(f"/models/{ID}/{address}", data=data, headers={"Origin": "https://evil.example"})
        assert response.status_code == 403
    assert snapshot(model) == before


# --- the reason if it fails (INE-34) ------------------------------------------------------------------------

@pytest.mark.parametrize("field", CHANGE)
def test_the_reason_if_the_folder_is_gone(client, library, field):
    """INE-34, before the panel is open and after it."""
    directory = make_model(library, "Hook", id=HOOK)
    fingerprint = stamp(client)
    shutil.move(directory, library.parent / "elsewhere")
    gone = "The folder “Hook” is no longer there. Rescan the library."
    for response in (client.get(f"{PAGE}/fields/{field}"),
                     client.post(f"{PAGE}/fields/{field}", data={"value": CHANGE[field], "fingerprint": fingerprint})):
        assert response.status_code == 500 and response.json()["error"].endswith(gone)


@pytest.mark.parametrize("field", CHANGE)
def test_the_reason_if_the_record_is_damaged(client, library, field):
    directory = make_model(library, "Hook", id=HOOK)
    client.get(PAGE)
    (directory / "3dbutler.json").write_text("{broken", encoding="utf-8")
    response = client.get(f"{PAGE}/fields/{field}")
    assert response.status_code == 500 and "The record cannot be read" in response.json()["error"]


def test_the_reason_if_a_field_cannot_be_written(client, library, monkeypatch):
    directory = make_model(library, "Hook", id=HOOK)

    def refuse(*args):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr("threedbutler.editing.write_record", refuse)
    response = save(client, "creator_name", "Ann")
    assert response.status_code == 500
    assert response.json()["error"] == "The change could not be saved: Permission denied"
    assert read_sidecar(directory).creator_name is None


def test_the_reason_if_keywords_cannot_be_saved_or_read(client, library, monkeypatch):
    directory = make_model(library, "Hook", id=HOOK)
    fingerprint = client.get(f"{PAGE}/keywords").json()["fingerprint"]

    def refuse(*args):
        raise PermissionError(13, "Permission denied")
    with monkeypatch.context() as patch:
        patch.setattr("threedbutler.editing.write_sidecar", refuse)
        response = client.post(f"{PAGE}/keywords", data={"add": "wall", "fingerprint": fingerprint})
    assert (response.status_code, response.json()["error"]) == (500, "The change could not be saved: Permission denied")
    shutil.move(directory, library.parent / "elsewhere")
    for response in (client.get(f"{PAGE}/keywords"),
                     client.post(f"{PAGE}/keywords", data={"add": "wall", "fingerprint": fingerprint})):
        assert response.status_code == 500 and "is no longer there" in response.json()["error"]


# --- without JavaScript (INE-13) ----------------------------------------------------------------------------

def test_without_javascript_values_are_plain(web):
    """INE-13."""
    page = web.get(f"/models/{HOOK}").text
    assert "<dt>Creator</dt>" in page and "field-label" not in page and "Add description" not in page


# --- the pointer (INE-14, INE-15) ---------------------------------------------------------------------------

def test_the_setting_for_the_pointer(web, config_dir, library):
    """AC-EDT-07."""
    assert load_settings(config_dir).system_cursor is False and not cursor_forced(web)
    box = re.search(r'<input type="checkbox" name="system_cursor"[^>]*>', web.get("/settings").text).group(0)
    assert "checked" not in box
    form = {"library_root": str(library), "appearance": "system", "system_cursor": ["off", "on"]}
    assert web.post("/settings", data=form).status_code == 303
    assert load_settings(config_dir).system_cursor is True and cursor_forced(web)
    assert "checked" in re.search(r'<input type="checkbox" name="system_cursor"[^>]*>', web.get("/settings").text).group(0)
    web.post("/settings", data={"library_root": str(library)})  # a form without the field changes nothing
    assert load_settings(config_dir).system_cursor is True
    web.post("/settings", data=form | {"system_cursor": "off"})
    assert load_settings(config_dir).system_cursor is False


@pytest.mark.parametrize("value", ["yes", 1, None])
def test_a_malformed_setting_counts_as_off(config_dir, library, value):
    (config_dir / "settings.json").write_text(json.dumps({"library_root": str(library), "system_cursor": value}),
                                              encoding="utf-8")
    assert load_settings(config_dir).system_cursor is False


def test_the_pen_is_bundled(web):
    """INE-14: local pictures for normal and dense screens."""
    for name in ("pen.png", "pen-2x.png", "pen-off.png", "pen-off-2x.png"):
        answer = web.get(f"/static/{name}")
        assert answer.status_code == 200 and answer.headers["content-type"] == "image/png"
