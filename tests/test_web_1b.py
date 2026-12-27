"""The dialog for choosing a folder on HTTP level (SET-07, SET-09 to SET-14)."""

import pytest
from conftest import client_for, make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/A", files=("a.FCStd", "a.stl"), keywords=["desk"])
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd",))
    return client_for(config_dir)


# --- SET-09 to SET-14 path picker --------------------------------------------------------

def test_settings_page_has_choose_buttons(client):
    page = client.get("/settings")
    assert page.text.count('data-pick="directory"') == 1
    assert 'data-pick="application"' not in page.text  # Q-090: no slicer field
    assert '/static/picker.js' in page.text


def test_setup_page_has_choose_button(config_dir):
    page = client_for(config_dir).get("/setup")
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


def test_validate_api(client, tmp_path):
    """SET-07: immediate validation of typed or picked paths."""
    ok = client.get("/api/validate", params={"field": "library_root", "path": str(tmp_path)}).json()
    assert ok == {"error": None, "notice": None}
    (tmp_path / "file.txt").write_text("x")
    bad = client.get("/api/validate", params={"field": "library_root", "path": str(tmp_path / "file.txt")}).json()
    assert "not a folder" in bad["error"]
    assert client.get("/api/validate", params={"field": "slicer_path", "path": ""}).status_code == 400  # Q-090


def test_picker_script_is_served(client):
    assert client.get("/static/picker.js").status_code == 200
