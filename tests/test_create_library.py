"""Step 1c: creating a missing library directory (SET-15 to SET-19, RUN-07, LIB-11)."""

import os

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler import cli, settings
from threedbutler.settings import (
    Settings,
    create_library_root,
    library_root_notice,
    load_settings,
    missing_directories,
    save_settings,
    validate_library_root,
)
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"


@pytest.fixture
def readonly_dir(tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o555)
    if os.access(locked, os.W_OK):
        locked.chmod(0o755)
        pytest.skip("running with permissions that ignore chmod")
    yield locked
    locked.chmod(0o755)


# --- settings module -------------------------------------------------------------------

def test_missing_directories_from_top(tmp_path):
    target = tmp_path / "new" / "3D Models"
    assert missing_directories(target) == [tmp_path / "new", target]
    assert missing_directories(tmp_path) == []


def test_notice_names_directories_to_create(tmp_path):
    """SET-16."""
    target = tmp_path / "new" / "3D Models"
    notice = library_root_notice(target)
    assert "will be created" in notice
    assert str(tmp_path / "new") in notice and str(target) in notice
    assert library_root_notice(tmp_path) is None


def test_create_with_parents(tmp_path):
    """SET-15 / Q-067."""
    target = tmp_path / "new" / "3D Models"
    create_library_root(target)
    assert target.is_dir()


def test_cannot_create_below_readonly(readonly_dir):
    """SET-17."""
    target = readonly_dir / "lib"
    assert "cannot be created" in validate_library_root(target)
    with pytest.raises(OSError):
        create_library_root(target)
    assert not target.exists()


def test_failed_creation_leaves_nothing(tmp_path, monkeypatch):
    """SET-17: nothing half-created."""
    real_mkdir = os.mkdir
    calls = []

    def failing_mkdir(path, *args, **kwargs):
        calls.append(path)
        if len(calls) == 2:
            raise OSError("disk full")
        return real_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(settings.os, "mkdir", failing_mkdir)
    with pytest.raises(OSError):
        create_library_root(tmp_path / "a" / "b")
    monkeypatch.undo()
    assert not (tmp_path / "a").exists()


# --- web -------------------------------------------------------------------------------

def test_saving_missing_directory_creates_it(config_dir, tmp_path):
    """SET-15 AC-8."""
    target = tmp_path / "new" / "3D Models"
    client = TestClient(create_app(config_dir), base_url=BASE)
    response = client.post("/settings", data={"library_root": str(target), "slicer_path": ""}, follow_redirects=False)
    assert response.status_code == 303
    assert target.is_dir()
    assert load_settings(config_dir).library_root == target
    assert 'id="model-count">0 models<' in client.get("/").text


def test_saving_uncreatable_directory_is_refused(config_dir, readonly_dir):
    """SET-17 AC-9."""
    client = TestClient(create_app(config_dir), base_url=BASE)
    response = client.post("/settings", data={"library_root": str(readonly_dir / "lib"), "slicer_path": ""})
    assert response.status_code == 400
    assert "cannot be created" in response.text
    assert load_settings(config_dir).library_root is None
    assert not (readonly_dir / "lib").exists()


def test_validate_api_gives_notice(config_dir, tmp_path):
    """SET-16."""
    client = TestClient(create_app(config_dir), base_url=BASE)
    data = client.get("/api/validate", params={"field": "library_root", "path": str(tmp_path / "x" / "y")}).json()
    assert data["error"] is None
    assert "will be created" in data["notice"]


def test_missing_library_at_start_is_not_created(config_dir, tmp_path):
    """LIB-11, SET-19 AC-10."""
    target = tmp_path / "drive" / "3D Models"
    save_settings(config_dir, Settings(target, None, 8765))
    client = TestClient(create_app(config_dir), base_url=BASE)
    page = client.get("/")
    assert not target.exists()
    assert "Create it" in page.text
    assert str(tmp_path / "drive") in page.text
    response = client.post("/library/create", follow_redirects=False)
    assert response.status_code == 303
    assert target.is_dir()
    assert 'id="model-count">0 models<' in client.get("/").text


def test_create_action_refuses_foreign_origin(config_dir, tmp_path):
    save_settings(config_dir, Settings(tmp_path / "gone", None, 8765))
    client = TestClient(create_app(config_dir), base_url=BASE)
    assert client.post("/library/create", headers={"Origin": "https://evil.example"}).status_code == 403
    assert not (tmp_path / "gone").exists()


def test_create_action_for_existing_library_changes_nothing(config_dir, library):
    make_model(library, "Home/A")
    save_settings(config_dir, Settings(library, None, 8765))
    client = TestClient(create_app(config_dir), base_url=BASE)
    assert client.post("/library/create", follow_redirects=False).status_code == 303
    assert 'id="model-count">1 model<' in client.get("/").text


def test_picker_new_folder(config_dir, tmp_path):
    """SET-18 AC-11."""
    client = TestClient(create_app(config_dir), base_url=BASE)
    response = client.post("/api/picker/folder", data={"path": str(tmp_path), "name": "Fresh: one"})
    assert response.status_code == 200
    assert response.json()["path"] == str(tmp_path / "Fresh- one")  # naming rule LIB-05
    assert (tmp_path / "Fresh- one").is_dir()


def test_picker_new_folder_existing_is_refused(config_dir, tmp_path):
    (tmp_path / "Fresh").mkdir()
    client = TestClient(create_app(config_dir), base_url=BASE)
    response = client.post("/api/picker/folder", data={"path": str(tmp_path), "name": "Fresh"})
    assert response.status_code == 409


def test_picker_new_folder_empty_name_is_refused(config_dir, tmp_path):
    client = TestClient(create_app(config_dir), base_url=BASE)
    assert client.post("/api/picker/folder", data={"path": str(tmp_path), "name": " . "}).status_code == 400


# --- command line ----------------------------------------------------------------------

def test_library_option_refuses_missing_path(monkeypatch, tmp_path, capsys):
    """RUN-07 AC-5."""
    started = []
    monkeypatch.setattr(cli, "run_server", lambda *a: started.append(a))
    monkeypatch.setattr(cli, "probe_port", lambda host, port: "free")
    monkeypatch.setattr(cli, "open_browser", lambda url: None)
    assert cli.main(["--library", str(tmp_path / "missing"), "--no-browser"]) == 1
    assert started == []
    assert str(tmp_path / "missing") in capsys.readouterr().err
    assert not (tmp_path / "missing").exists()
