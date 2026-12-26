"""Step 25a: creator, license, source links and description in place; the pen cursor's setting (SPEC-063)."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e71"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e72"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e73"


@pytest.fixture
def web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, keywords=["wall"], license="CC BY 4.0", description="Holds.")
    folder = library / "Home" / "Shelf"
    folder.mkdir(parents=True)
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (folder / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    make_model(library, "Home/Shelf/Cloud", id=CLOUD)
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


def change(web, address, value):
    stamp = web.get(address).json()["fingerprint"]
    return web.post(address, data={"value": value, "fingerprint": stamp})


def sidecar(directory, name="3dbutler.json"):
    return json.loads((directory / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(("field", "typed", "stored"), [
    ("creator_name", " Maker Max ", "Maker Max"), ("creator_name", "", None), ("license", "CC0 1.0", "CC0 1.0"),
    ("source_urls", "https://example.org/a\n\nhttps://example.org/b", ["https://example.org/a", "https://example.org/b"]),
    ("description", "Two\nlines\n", "Two\nlines")])
def test_one_field_is_saved(web, library, field, typed, stored):
    """INE-01, INE-06, INE-07, AC-1: only the edited field and the time of the change differ."""
    directory = library / "Home" / "Hook"
    record = read_sidecar(directory)
    record.creator_name = "Somebody"
    from threedbutler.sidecar import write_sidecar
    write_sidecar(directory, record)
    before = sidecar(directory)
    assert change(web, f"/models/{HOOK}/fields/{field}", typed).status_code == 200
    after = sidecar(directory)
    assert after.pop(field, None) == stored
    before.pop(field, None)
    assert after.pop("updated_at") != before.pop("updated_at")
    assert after == before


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


def test_a_wrong_source_link(web, library):
    """INE-06, AC-3."""
    before = sidecar(library / "Home" / "Hook")
    answer = change(web, f"/models/{HOOK}/fields/source_urls", "https://example.org/x\nftp://example.org/x")
    assert answer.status_code == 400 and "ftp://example.org/x" in answer.json()["error"]
    assert sidecar(library / "Home" / "Hook") == before


@pytest.mark.parametrize(("address", "folder", "name"), [
    (f"/models/{HOOK}", "Home/Hook", "3dbutler.json"), (f"/groups/{SHELF}", "Home/Shelf", "3dbutler-group.json")])
def test_changed_elsewhere(web, library, address, folder, name):
    """INE-07, AC-4 (MOD-09)."""
    stamp = web.get(f"{address}/fields/description").json()["fingerprint"]
    data = sidecar(library / folder, name) | {"description": "by hand"}
    (library / folder / name).write_text(json.dumps(data), encoding="utf-8")
    answer = web.post(f"{address}/fields/description", data={"value": "typed", "fingerprint": stamp})
    assert answer.status_code == 409 and "Nothing was saved" in answer.json()["error"]
    assert sidecar(library / folder, name)["description"] == "by hand"


def test_the_description_of_a_group(web, library):
    """INE-01, AC-7: a group has only its description."""
    assert change(web, f"/groups/{SHELF}/fields/description", "Hooks and a cloud.").status_code == 200
    assert sidecar(library / "Home" / "Shelf", "3dbutler-group.json")["description"] == "Hooks and a cloud."
    assert ">Hooks and a cloud.</div>" in web.get(f"/groups/{SHELF}").text
    assert web.get(f"/groups/{SHELF}/fields/license").status_code == 404


@pytest.mark.parametrize("address", [f"/models/{HOOK}/fields/created_at", f"/models/{HOOK}/fields/id", "/models/none/fields/license",
                                     "/groups/none/fields/description"])
def test_other_fields_and_models_are_refused(web, address):
    assert web.get(address).status_code == 404
    assert web.post(address, data={"value": "x", "fingerprint": ""}).status_code == 404


def test_without_javascript_values_are_plain(web):
    """INE-13."""
    page = web.get(f"/models/{HOOK}").text
    assert "<dt>Creator</dt>" in page and "field-label" not in page and "Add description" not in page


# --- INE-15: Force system cursor ---------------------------------------------------------------------------

def cursor_forced(web):
    return "data-system-cursor" in web.get(f"/models/{HOOK}").text.split("<head>")[0]


def test_the_setting(web, config_dir, library):
    """AC-13."""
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
    for name in ("pen.png", "pen-2x.png"):
        answer = web.get(f"/static/{name}")
        assert answer.status_code == 200 and answer.headers["content-type"] == "image/png"
