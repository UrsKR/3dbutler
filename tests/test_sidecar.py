"""SPEC-002 (MOD-01 to MOD-07), LIB-04: the sidecar file."""

import json
import os
import uuid

import pytest

from threedbutler.sidecar import (
    SCHEMA_VERSION,
    SIDECAR_NAME,
    ModelRecord,
    SidecarError,
    read_sidecar,
    write_sidecar,
)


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
    """MOD-02 AC-1."""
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
    """SPEC-002 MOD-10, AC-6: the withdrawn field is not written."""
    write_sidecar(tmp_path, ModelRecord.new("Cable Clip"))
    assert "metadata_fetched_at" not in json.loads((tmp_path / SIDECAR_NAME).read_text(encoding="utf-8"))
    assert not hasattr(ModelRecord.new("Cable Clip"), "metadata_fetched_at")


def test_metadata_fetched_at_is_kept_as_unknown_field(tmp_path):
    """SPEC-002 MOD-10, AC-6: an old value is treated like any unknown field (MOD-07)."""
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
    """MOD-07 AC-4."""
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
    """MOD-05 AC-3."""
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
