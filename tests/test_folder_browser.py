"""The folder browser (specs/areas/settings.md, SET-09 to SET-18; ADR-0002)."""

import os
from pathlib import Path

import pytest
from conftest import client_for
from fastapi.testclient import TestClient

from threedbutler.picker import BrowserPicker, PickerKind, default_start, windows_drives
from threedbutler.web.app import create_app


@pytest.fixture
def folders(tmp_path):
    (tmp_path / "Visible").mkdir()
    (tmp_path / "another").mkdir()
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "notes.txt").write_text("x")
    return tmp_path


def listed(listing):
    return [e.name for e in listing.entries]


# --- what is listed (SET-14) --------------------------------------------------------------------------------

def test_directories_only_sorted(folders):
    """SET-14 AC-SET-12: only directories, case-insensitive order."""
    listing = BrowserPicker().list_entries(folders, PickerKind.DIRECTORY)
    assert listed(listing) == ["another", "Visible"]
    assert all(e.type == "directory" for e in listing.entries)
    assert listing.path == str(folders)
    assert listing.parent == str(folders.parent)


def test_hidden_directories_on_request(folders):
    """SET-14 AC-SET-12."""
    listing = BrowserPicker().list_entries(folders, PickerKind.DIRECTORY, show_hidden=True)
    assert listed(listing) == [".hidden", "another", "Visible"]


def test_app_bundles_are_plain_directories(tmp_path):
    """SET-14: an .app bundle is just a folder."""
    (tmp_path / "Creality Print.app").mkdir()
    (tmp_path / "Utilities").mkdir()
    listing = BrowserPicker(platform="darwin").list_entries(tmp_path, PickerKind.DIRECTORY)
    assert listed(listing) == ["Creality Print.app", "Utilities"]


def test_the_kinds_of_things_to_pick():
    """SET-14, ADD-62."""
    assert [kind.value for kind in PickerKind] == ["directory", "folder-or-archive"]


def test_files_are_never_listed_in_directory_picker(folders):
    """SET-14."""
    assert "notes.txt" not in listed(BrowserPicker().list_entries(folders, PickerKind.DIRECTORY))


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


# --- where it starts (SET-11) -------------------------------------------------------------------------------

def test_missing_path_falls_back_to_default(tmp_path):
    """SET-11."""
    picker = BrowserPicker(home=tmp_path)
    listing = picker.list_entries(tmp_path / "missing", PickerKind.DIRECTORY)
    assert listing.path == str(tmp_path)


def test_file_path_starts_in_its_directory(tmp_path):
    """SET-11: an entered file path opens its directory."""
    (tmp_path / "notes.txt").write_text("x")
    listing = BrowserPicker().list_entries(tmp_path / "notes.txt", PickerKind.DIRECTORY)
    assert listing.path == str(tmp_path)


def test_root_has_no_parent():
    listing = BrowserPicker().list_entries(Path(Path.home().anchor), PickerKind.DIRECTORY)
    assert listing.parent is None


def test_default_start(tmp_path):
    """SET-11: the home directory."""
    assert default_start(PickerKind.DIRECTORY, platform="darwin", home=tmp_path) == tmp_path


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


# --- the pages and the addresses (SET-07, SET-09) -----------------------------------------------------------

def test_settings_page_has_choose_buttons(client):
    page = client.get("/settings")
    assert page.text.count('data-pick="directory"') == 1
    assert 'data-pick="application"' not in page.text  # Q-090: no slicer field
    assert '/static/picker.js' in page.text


def test_setup_page_has_choose_button(config_dir):
    page = client_for(config_dir).get("/setup?kind=new")
    assert 'data-pick="directory"' in page.text


def test_picker_api_lists_directories(client, tmp_path):
    """SET-14."""
    base = tmp_path / "pick"
    (base / "Visible").mkdir(parents=True)
    (base / ".hidden").mkdir()
    (base / "file.txt").write_text("x")
    data = client.get("/api/picker", params={"kind": "directory", "path": str(base)}).json()
    assert data["path"] == str(base)
    assert [e["name"] for e in data["entries"]] == ["Visible"]
    hidden = client.get("/api/picker", params={"kind": "directory", "path": str(base), "hidden": "1"}).json()
    assert [e["name"] for e in hidden["entries"]] == [".hidden", "Visible"]


def test_picker_api_rejects_unknown_kind(client):
    assert client.get("/api/picker", params={"kind": "files"}).status_code == 400
    assert client.get("/api/picker", params={"kind": "application"}).status_code == 400  # Q-090


def test_picker_api_is_local_only(config_dir):
    """ADR-0002: listing is protected like everything else."""
    foreign = TestClient(create_app(config_dir), base_url="http://evil.example")
    assert foreign.get("/api/picker", params={"kind": "directory"}).status_code == 400


def test_picker_script_is_served(client):
    assert client.get("/static/picker.js").status_code == 200


# --- "New folder" (SET-18) ----------------------------------------------------------------------------------

def test_picker_new_folder(config_dir, tmp_path):
    """SET-18."""
    client = client_for(config_dir)
    response = client.post("/api/picker/folder", data={"path": str(tmp_path), "name": "Fresh: one"})
    assert response.status_code == 200
    assert response.json()["path"] == str(tmp_path / "Fresh- one")  # naming rule LIB-05
    assert (tmp_path / "Fresh- one").is_dir()


def test_picker_new_folder_existing_is_refused(config_dir, tmp_path):
    (tmp_path / "Fresh").mkdir()
    client = client_for(config_dir)
    response = client.post("/api/picker/folder", data={"path": str(tmp_path), "name": "Fresh"})
    assert response.status_code == 409


def test_picker_new_folder_empty_name_is_refused(config_dir, tmp_path):
    client = client_for(config_dir)
    assert client.post("/api/picker/folder", data={"path": str(tmp_path), "name": " . "}).status_code == 400
