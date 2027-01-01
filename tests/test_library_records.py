"""The record of a model (specs/areas/library.md, MOD-01 to MOD-11)."""

import json
import os
import re
import uuid

import pytest
from conftest import client_for, make_group, make_model, sidecar, snapshot

from threedbutler.editing import ConcurrentChange, change_field, fingerprint
from threedbutler.library import ProblemKind, scan_library
from threedbutler.sidecar import (
    SCHEMA_VERSION,
    SIDECAR_NAME,
    ModelRecord,
    SidecarError,
    read_sidecar,
    write_sidecar,
)

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CHANGES = {"description": "Printed in PETG.\nNeeds screws.", "source_urls": "https://example.org/a\n\nhttps://example.org/b\n",
           "creator_name": "Maker Max", "license": "CC BY 4.0"}
HOOK = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e01"
DAMAGED = [("keywords", [1, 2]), ("keywords", "desk"), ("source_urls", "https://example.org"), ("description", 7),
           ("license", ["MIT"]), ("creator_name", 1), ("preview_file", 3), ("file_info", ["a"]), ("created_at", 5),
           ("updated_at", {})]
KIT = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e03"


@pytest.fixture
def model(library):
    return make_model(library, "Home/Lid rack", id=ID, keywords=["kitchen"], custom_field="kept",
                      original_title="Old", license="CC0")


def save(directory, **fields):
    for field, value in fields.items():
        change_field(directory, fingerprint(directory), field, value)


@pytest.fixture
def web(config_dir, library):
    return client_for(config_dir, library, follow_redirects=False, raise_server_exceptions=False)


def titles(html):
    return re.findall(r'class="title"[^>]*>([^<]*)<', html)


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html))


# --- reading and writing (LIB-04, MOD-01 to MOD-07) ---------------------------------------------------------

def test_sidecar_name_is_visible():
    """LIB-04 / Q-028."""
    assert SIDECAR_NAME == "3dbutler.json"


def test_new_record_gets_uuid_and_timestamps():
    """MOD-03."""
    record = ModelRecord.new("  Cable Clip ")
    assert record.title == "Cable Clip"
    uuid.UUID(record.id)
    assert record.created_at and record.updated_at


@pytest.mark.parametrize("title", ["", "   "])
def test_title_is_required(title):
    """MOD-02 AC-LIB-10."""
    with pytest.raises(ValueError):
        ModelRecord.new(title)


def test_roundtrip_keeps_all_fields(tmp_path):
    """MOD-01."""
    record = ModelRecord.new("Cable Clip")
    record.description = "Printed in **PETG**"
    record.keywords = ["desk", "cable"]
    record.source_urls = ["https://www.printables.com/model/1", "https://makerworld.com/x"]
    record.creator_name = "Someone"
    record.license = "CC BY 4.0"
    record.preview_file = "clip.stl"
    record.file_info = {"clip.stl": {"part_name": "clip"}}
    write_sidecar(tmp_path, record)
    loaded = read_sidecar(tmp_path)
    assert loaded == record


def test_original_title_is_kept_as_unknown_field(tmp_path):
    """Q-104, MOD-07: the dropped field survives reading and writing unchanged."""
    record = ModelRecord.new("Cable Clip")
    record.extra = {"original_title": "Clip"}
    write_sidecar(tmp_path, record)
    loaded = read_sidecar(tmp_path)
    assert loaded.extra == {"original_title": "Clip"}
    assert not hasattr(loaded, "original_title")
    write_sidecar(tmp_path, loaded)
    assert '"original_title": "Clip"' in (tmp_path / "3dbutler.json").read_text(encoding="utf-8")


def test_new_sidecar_has_no_metadata_fetched_at(tmp_path):
    """MOD-07, AC-LIB-12: the withdrawn field is not written."""
    write_sidecar(tmp_path, ModelRecord.new("Cable Clip"))
    assert "metadata_fetched_at" not in json.loads((tmp_path / SIDECAR_NAME).read_text(encoding="utf-8"))
    assert not hasattr(ModelRecord.new("Cable Clip"), "metadata_fetched_at")


def test_metadata_fetched_at_is_kept_as_unknown_field(tmp_path):
    """MOD-07, AC-LIB-12: an old value is treated like any unknown field."""
    record = ModelRecord.new("Cable Clip")
    record.extra = {"metadata_fetched_at": "2026-03-01T10:00:00+00:00"}
    write_sidecar(tmp_path, record)
    loaded = read_sidecar(tmp_path)
    assert loaded.extra == {"metadata_fetched_at": "2026-03-01T10:00:00+00:00"}


def test_file_is_human_readable_json_with_schema_version(tmp_path):
    """LIB-04, MOD-06."""
    write_sidecar(tmp_path, ModelRecord.new("Cable Clip"))
    text = (tmp_path / SIDECAR_NAME).read_text(encoding="utf-8")
    assert "\n" in text  # indented
    data = json.loads(text)
    assert data["schema_version"] == SCHEMA_VERSION
    assert data["title"] == "Cable Clip"


def test_umlauts_are_written_readably(tmp_path):
    """NFR-05, NFR-10."""
    write_sidecar(tmp_path, ModelRecord.new("Zahnbürste"))
    assert "Zahnbürste" in (tmp_path / SIDECAR_NAME).read_text(encoding="utf-8")


def test_category_is_not_stored(tmp_path):
    """CAT-03."""
    write_sidecar(tmp_path, ModelRecord.new("X"))
    data = json.loads((tmp_path / SIDECAR_NAME).read_text(encoding="utf-8"))
    assert "category" not in data and "subcategory" not in data


def test_unknown_fields_are_preserved(tmp_path):
    """MOD-07 AC-LIB-12."""
    write_sidecar(tmp_path, ModelRecord.new("X"))
    path = tmp_path / SIDECAR_NAME
    data = json.loads(path.read_text(encoding="utf-8"))
    data["foo"] = 1
    path.write_text(json.dumps(data), encoding="utf-8")

    record = read_sidecar(tmp_path)
    record.description = "changed"
    write_sidecar(tmp_path, record)
    assert json.loads(path.read_text(encoding="utf-8"))["foo"] == 1


def test_failed_write_keeps_previous_content(tmp_path, monkeypatch):
    """MOD-05 AC-LIB-11."""
    write_sidecar(tmp_path, ModelRecord.new("Original"))
    before = (tmp_path / SIDECAR_NAME).read_bytes()
    record = read_sidecar(tmp_path)
    record.title = "Changed"

    def broken_replace(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", broken_replace)
    with pytest.raises(OSError):
        write_sidecar(tmp_path, record)
    monkeypatch.undo()

    assert (tmp_path / SIDECAR_NAME).read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == [SIDECAR_NAME]  # no temp file left


def test_invalid_json_raises(tmp_path):
    (tmp_path / SIDECAR_NAME).write_text("{not json", encoding="utf-8")
    with pytest.raises(SidecarError):
        read_sidecar(tmp_path)


@pytest.mark.parametrize("missing", ["id", "title"])
def test_missing_required_field_raises(tmp_path, missing):
    data = {"schema_version": 1, "id": str(uuid.uuid4()), "title": "X"}
    del data[missing]
    (tmp_path / SIDECAR_NAME).write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SidecarError):
        read_sidecar(tmp_path)


def test_newer_schema_version_is_refused(tmp_path):
    """MOD-06: never misread a file from a newer 3D Butler."""
    data = {"schema_version": SCHEMA_VERSION + 1, "id": str(uuid.uuid4()), "title": "X"}
    (tmp_path / SIDECAR_NAME).write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SidecarError):
        read_sidecar(tmp_path)


# --- changes to a record (MOD-07, MOD-09) -------------------------------------------------------------------

def test_update_keeps_everything_else(model):
    """MOD-07: unknown fields survive; id, title, keywords and creation time stay."""
    before = sidecar(model)
    save(model, **CHANGES)
    data = sidecar(model)
    for name in ("id", "title", "keywords", "created_at", "custom_field"):
        assert data[name] == before[name]
    assert data["updated_at"] != before["updated_at"]


def test_change_elsewhere_is_detected(model):
    """MOD-09 AC-LIB-13: saved from a second tab in between."""
    stamp = fingerprint(model)
    save(model, creator_name="Second tab")
    before = snapshot(model)
    with pytest.raises(ConcurrentChange):
        change_field(model, stamp, "creator_name", "Maker Max")
    assert snapshot(model) == before
    assert sidecar(model)["creator_name"] == "Second tab"


def test_hand_edit_without_new_timestamp_is_detected(model):
    """MOD-09: the content is compared, not only updated_at."""
    stamp = fingerprint(model)
    data = sidecar(model)
    data["description"] = "edited by hand"
    (model / "3dbutler.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    with pytest.raises(ConcurrentChange):
        change_field(model, stamp, "creator_name", "Maker Max")


# --- a damaged record stops nothing (MOD-11) ----------------------------------------------------------------

def test_invalid_sidecar_is_reported_and_others_still_load(library):
    make_model(library, "Home/Good")
    bad = library / "Home" / "Bad"
    bad.mkdir()
    (bad / "3dbutler.json").write_text("{broken", encoding="utf-8")
    result = scan_library(library)
    assert [m.record.title for m in result.models] == ["Good"]
    assert [(p.kind, p.path.name) for p in result.problems] == [(ProblemKind.INVALID_SIDECAR, "Bad")]


@pytest.mark.parametrize("field, value", DAMAGED)
def test_damaged_record(web, library, field, value):
    """AC-LIB-14."""
    make_model(library, "Good")
    folder = make_model(library, "Bad", id=HOOK)
    record = folder / "3dbutler.json"
    record.write_text(json.dumps({**json.loads(record.read_text(encoding="utf-8")), field: value}), encoding="utf-8")
    before = record.read_bytes()
    assert titles(web.get("/").text) == ["Good"]
    page = web.get(web.post("/rescan").headers["location"])
    assert page.status_code == 200 and titles(page.text) == ["Good"]
    assert "Details cannot be read" in page.text and field in plain(page.text)
    assert record.read_bytes() == before


def test_damaged_group_record(web, library):
    """AC-LIB-14 for a group record."""
    make_model(library, "Good")
    make_group(library, "Kit", KIT)
    make_model(library, "Kit/A")
    record = library / "Kit" / "3dbutler-group.json"
    record.write_text(json.dumps({**json.loads(record.read_text(encoding="utf-8")), "description": 7}), encoding="utf-8")
    page = web.get("/")
    assert page.status_code == 200 and "Good" in titles(page.text) and "Kit" not in titles(page.text)


def test_an_odd_part_name_is_left_out(web, library):
    """One odd entry among the part names does not make the whole record unreadable."""
    make_model(library, "Hook", id=HOOK, files=("a.stl", "b.stl"), file_info={"a.stl": "odd", "b.stl": {"part_name": "B"}})
    for address in ("/", f"/models/{HOOK}", f"/models/{HOOK}/part-names"):
        assert web.get(address).status_code == 200, address
    assert web.get(web.post("/rescan").headers["location"]).status_code == 200


def test_empty_fields_are_no_damage(web, library):
    """null stands for "not set", also in records changed by hand."""
    make_model(library, "Hook", id=HOOK, keywords=None, description=None, file_info=None, license=None)
    assert titles(web.get("/").text) == ["Hook"]
