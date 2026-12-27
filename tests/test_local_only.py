"""Only on this computer and without the internet (specs/areas/vision.md, NFR-01; specs/areas/settings.md, RUN-02)."""

import re

import pytest
from conftest import BASE, client_for, make_model
from fastapi.testclient import TestClient
from project_files import ROOT

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

STATIC = ROOT / "src" / "threedbutler" / "web" / "static"


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


# --- other websites and computers (RUN-02) ------------------------------------------------------------------

def test_foreign_origin_is_rejected(client):
    """AC-SET-19, ADR-0001: other web pages must not be able to trigger actions (CSRF)."""
    response = client.post("/rescan", headers={"Origin": "https://evil.example"})
    assert response.status_code == 403


def test_same_origin_is_accepted(client):
    response = client.post("/rescan", headers={"Origin": BASE}, follow_redirects=False)
    assert response.status_code == 303


def test_foreign_host_is_rejected(config_dir):
    """AC-SET-19, ADR-0001: DNS rebinding protection."""
    client = TestClient(create_app(config_dir), base_url="http://evil.example")
    assert client.get("/api/health").status_code == 400


# --- nothing from the internet (NFR-01) ---------------------------------------------------------------------

@pytest.mark.parametrize("path", ["/", "/settings", "/models/new", "/setup"])
def test_no_external_resources(configured, tmp_path, path):
    """NFR-01: scripts, styles and images only from the application itself."""
    web = client_for(tmp_path / "first start") if path == "/setup" else configured  # SET-05, Q-476
    page = web.get(path)
    assert ("Welcome to 3D Butler" in page.text) == (path == "/setup")
    for match in re.finditer(r'<(script|link|img)[^>]+(src|href)="([^"]+)"', page.text):
        assert match.group(3).startswith("/"), match.group(0)


def test_static_htmx_is_served(client):
    response = client.get("/static/vendor/htmx.min.js")
    assert response.status_code == 200


def test_obj_loader_bundled_from_the_same_three_release():
    loader = STATIC / "vendor" / "three" / "examples" / "jsm" / "loaders" / "OBJLoader.js"
    assert loader.is_file()
    assert "from 'three';" in loader.read_text(encoding="utf-8")  # no other dependency
    assert "const REVISION = '187';" in (STATIC / "vendor" / "three" / "build" / "three.core.js").read_text(
        encoding="utf-8")
