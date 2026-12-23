"""SPEC-011 (SET-02 to SET-07)."""

import json
from pathlib import Path

import platformdirs
import pytest

from threedbutler.settings import (
    DEFAULT_PORT,
    Settings,
    SettingsError,
    default_config_dir,
    load_settings,
    save_settings,
    validate_library_root,
)


def test_defaults_when_no_file(config_dir):
    settings = load_settings(config_dir)
    assert settings == Settings(library_root=None, port=DEFAULT_PORT)
    assert DEFAULT_PORT == 8765


def test_roundtrip(config_dir, tmp_path):
    """SET-02, SET-03, AC-3."""
    settings = Settings(library_root=tmp_path / "lib", port=9000)
    save_settings(config_dir, settings)
    assert load_settings(config_dir) == settings


def test_file_is_human_readable(config_dir, tmp_path):
    """SET-04."""
    save_settings(config_dir, Settings(library_root=tmp_path, port=DEFAULT_PORT))
    files = list(config_dir.iterdir())
    assert [f.name for f in files] == ["settings.json"]
    assert json.loads(files[0].read_text(encoding="utf-8"))["library_root"] == str(tmp_path)


def test_save_creates_config_dir(tmp_path):
    save_settings(tmp_path / "new" / "dir", Settings(None, DEFAULT_PORT))
    assert (tmp_path / "new" / "dir" / "settings.json").exists()


def test_corrupt_file_raises(config_dir):
    (config_dir / "settings.json").write_text("{broken", encoding="utf-8")
    with pytest.raises(SettingsError):
        load_settings(config_dir)


def test_default_config_dir_uses_platform_location(monkeypatch):
    """SET-04: OS-specific per-user configuration directory."""
    monkeypatch.delenv("THREEDBUTLER_CONFIG_DIR")
    assert default_config_dir() == Path(platformdirs.user_config_dir("3DButler", appauthor=False))


def test_default_config_dir_can_be_overridden(monkeypatch, tmp_path):
    monkeypatch.setenv("THREEDBUTLER_CONFIG_DIR", str(tmp_path / "x"))
    assert default_config_dir() == tmp_path / "x"


def test_validate_library_root(tmp_path):
    """SET-07, SET-15: a missing but creatable directory is valid."""
    assert validate_library_root(tmp_path) is None
    assert validate_library_root(tmp_path / "missing") is None
    (tmp_path / "file.txt").write_text("x")
    assert "not a directory" in validate_library_root(tmp_path / "file.txt")


def test_old_settings_file_with_slicer_still_loads(config_dir, tmp_path):
    """Q-090: a slicer path from before SPEC-010 was withdrawn is ignored. SPEC-055 Q-270: such an old file
    has no last seen version and counts as having seen 1.0.0."""
    (config_dir / "settings.json").write_text(json.dumps(
        {"library_root": str(tmp_path), "slicer_path": "/Applications/Creality Print.app", "port": 9000}), encoding="utf-8")
    assert load_settings(config_dir) == Settings(library_root=tmp_path, port=9000, last_seen_version="1.0.0")


def test_saved_file_has_no_slicer(config_dir, tmp_path):
    """Q-090."""
    save_settings(config_dir, Settings(library_root=tmp_path))
    assert "slicer_path" not in json.loads((config_dir / "settings.json").read_text(encoding="utf-8"))
