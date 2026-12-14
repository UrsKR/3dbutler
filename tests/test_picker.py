"""Path picker backend (SET-09 to SET-14, ADR-0002)."""

import os
from pathlib import Path

import pytest

from threedbutler.picker import BrowserPicker, PickerKind, default_start, windows_drives


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "Visible").mkdir()
    (tmp_path / "another").mkdir()
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "notes.txt").write_text("x")
    return tmp_path


def names(listing):
    return [e.name for e in listing.entries]


def test_directories_only_sorted(tree):
    """SET-14 AC-7: only directories, case-insensitive order."""
    listing = BrowserPicker().list_entries(tree, PickerKind.DIRECTORY)
    assert names(listing) == ["another", "Visible"]
    assert all(e.type == "directory" and not e.selectable for e in listing.entries)
    assert listing.path == str(tree)
    assert listing.parent == str(tree.parent)


def test_hidden_directories_on_request(tree):
    """SET-13 AC-7."""
    listing = BrowserPicker().list_entries(tree, PickerKind.DIRECTORY, show_hidden=True)
    assert names(listing) == [".hidden", "another", "Visible"]


def test_macos_app_bundles_are_applications(tmp_path):
    """SET-10 AC-5: the bundle is selected as one item, not opened."""
    (tmp_path / "Creality Print.app").mkdir()
    (tmp_path / "Utilities").mkdir()
    picker = BrowserPicker(platform="darwin")
    listing = picker.list_entries(tmp_path, PickerKind.APPLICATION)
    entries = {e.name: e for e in listing.entries}
    assert entries["Creality Print.app"].type == "application"
    assert entries["Creality Print.app"].selectable
    assert entries["Utilities"].type == "directory"
    # In the directory picker an .app bundle is just a directory.
    assert {e.name for e in picker.list_entries(tmp_path, PickerKind.DIRECTORY).entries} == {
        "Creality Print.app", "Utilities"}


def test_windows_executables(tmp_path):
    (tmp_path / "CrealityPrint.exe").write_bytes(b"MZ")
    (tmp_path / "readme.txt").write_text("x")
    listing = BrowserPicker(platform="win32").list_entries(tmp_path, PickerKind.APPLICATION)
    assert [(e.name, e.type) for e in listing.entries] == [("CrealityPrint.exe", "application")]


def test_linux_executables_and_appimages(tmp_path):
    executable = tmp_path / "creality-print"
    executable.write_text("#!/bin/sh\n")
    executable.chmod(0o755)
    (tmp_path / "Creality.AppImage").write_bytes(b"x")
    (tmp_path / "data.bin").write_bytes(b"x")
    listing = BrowserPicker(platform="linux").list_entries(tmp_path, PickerKind.APPLICATION)
    assert names(listing) == ["creality-print", "Creality.AppImage"]  # case-insensitive order


def test_files_are_never_listed_in_directory_picker(tree):
    """SET-14."""
    assert "notes.txt" not in names(BrowserPicker().list_entries(tree, PickerKind.DIRECTORY))


def test_missing_path_falls_back_to_default(tmp_path):
    """SET-11."""
    picker = BrowserPicker(home=tmp_path)
    listing = picker.list_entries(tmp_path / "missing", PickerKind.DIRECTORY)
    assert listing.path == str(tmp_path)


def test_file_path_starts_in_its_directory(tmp_path):
    """SET-11: an entered application path opens its parent directory."""
    app = tmp_path / "Creality Print.app"
    app.mkdir()
    listing = BrowserPicker(platform="darwin").list_entries(app, PickerKind.APPLICATION)
    assert listing.path == str(tmp_path)


def test_unreadable_directory_reports_error(tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0)
    try:
        if os.access(locked, os.R_OK):
            pytest.skip("running with permissions that ignore chmod")
        listing = BrowserPicker().list_entries(locked, PickerKind.DIRECTORY)
        assert listing.entries == []
        assert listing.error
    finally:
        locked.chmod(0o755)


def test_root_has_no_parent():
    listing = BrowserPicker().list_entries(Path(Path.home().anchor), PickerKind.DIRECTORY)
    assert listing.parent is None


def test_default_start(tmp_path):
    """SET-11: home for directories; /Applications for applications on macOS."""
    assert default_start(PickerKind.DIRECTORY, platform="darwin", home=tmp_path) == tmp_path
    assert default_start(PickerKind.APPLICATION, platform="darwin", home=tmp_path) == Path("/Applications")
    assert default_start(PickerKind.APPLICATION, platform="linux", home=tmp_path) == tmp_path


def test_windows_drives_are_offered():
    """SET-14: drive letters as starting points on Windows."""
    assert windows_drives(exists=lambda p: p in {"C:\\", "D:\\"}) == ["C:\\", "D:\\"]


def test_roots_on_unix(tmp_path):
    listing = BrowserPicker(platform="darwin", home=tmp_path).list_entries(tmp_path, PickerKind.DIRECTORY)
    assert listing.roots == [str(tmp_path), "/"]


def test_native_choose_is_not_active():
    """ADR-0002: option A is prepared as an interface, not implemented."""
    with pytest.raises(NotImplementedError):
        BrowserPicker().choose(PickerKind.DIRECTORY, None)
