"""HTTP level: first start and settings; ADR-0001 security."""

import re

import pytest
from conftest import BASE, client_for, make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.web.app import create_app


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


# --- first start and settings ----------------------------------------------------------

def test_first_start_redirects_to_setup(config_dir):
    """SET-05 AC-SET-04."""
    response = client_for(config_dir).get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/setup"
    page = client_for(config_dir).get("/setup")
    assert page.status_code == 200
    assert 'name="library_root"' in page.text


def test_settings_page_shows_fields(configured):
    """SET-01 to SET-03."""
    page = configured.get("/settings")
    assert 'name="library_root"' in page.text and 'name="slicer_path"' not in page.text  # Q-090


def test_invalid_library_root_is_refused(config_dir, tmp_path):
    """SET-07, SET-17: a path below a file can never be created."""
    (tmp_path / "file.txt").write_text("x")
    response = client_for(config_dir).post("/settings", data={"library_root": str(tmp_path / "file.txt" / "lib")})
    assert response.status_code == 400
    assert "cannot be created" in response.text
    assert load_settings(config_dir).library_root is None


def test_saving_settings(config_dir, library):
    """SET-01, LIB-01, SET-04."""
    response = client_for(config_dir).post(
        "/settings", data={"library_root": str(library)}, follow_redirects=False)
    assert response.status_code == 303
    assert load_settings(config_dir).library_root == library


def test_changing_library_root_shows_other_models(configured, config_dir, tmp_path):
    """SET-06 AC-SET-09."""
    other = tmp_path / "other"
    make_model(other, "Toys/Dragon")
    configured.post("/settings", data={"library_root": str(other)})
    page = configured.get("/")
    assert "Dragon" in page.text and "Cable Clip" not in page.text


def test_library_override(config_dir, library, tmp_path):
    """RUN-07."""
    save_settings(config_dir, Settings(library, 8765))
    other = tmp_path / "copy"
    make_model(other, "Copied Model")
    page = client_for(config_dir, library_override=other).get("/")
    assert "Copied Model" in page.text


# --- local-only and security -----------------------------------------------------------

def test_health(configured):
    assert configured.get("/api/health").json()["app"] == "3dbutler"


def test_foreign_origin_is_rejected(configured):
    """ADR-0001: other web pages must not be able to trigger actions (CSRF)."""
    response = configured.post("/rescan", headers={"Origin": "https://evil.example"})
    assert response.status_code == 403


def test_same_origin_is_accepted(configured):
    response = configured.post("/rescan", headers={"Origin": BASE}, follow_redirects=False)
    assert response.status_code == 303


def test_foreign_host_is_rejected(config_dir):
    """ADR-0001: DNS rebinding protection."""
    client = TestClient(create_app(config_dir), base_url="http://evil.example")
    assert client.get("/api/health").status_code == 400


@pytest.mark.parametrize("path", ["/", "/settings", "/models/new", "/setup"])
def test_no_external_resources(configured, tmp_path, path):
    """NFR-01: scripts, styles and images only from the application itself."""
    web = client_for(tmp_path / "first start") if path == "/setup" else configured  # SET-05, Q-476
    page = web.get(path)
    assert ("Welcome to 3D Butler" in page.text) == (path == "/setup")
    for match in re.finditer(r'<(script|link|img)[^>]+(src|href)="([^"]+)"', page.text):
        assert match.group(3).startswith("/"), match.group(0)


def test_static_htmx_is_served(configured):
    response = configured.get("/static/vendor/htmx.min.js")
    assert response.status_code == 200
