"""HTTP level: SPEC-005, SPEC-011, import dialog (SPEC-004), LIB-11, NFR-02, NFR-07 / ADR-0001 security."""

import re

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"


def client_for(config_dir, library_override=None):
    return TestClient(create_app(config_dir, library_override=library_override), base_url=BASE)


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


# --- first start and settings ----------------------------------------------------------

def test_first_start_redirects_to_setup(config_dir):
    """SET-05 AC-1."""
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
    """SET-02, SET-04."""
    response = client_for(config_dir).post(
        "/settings", data={"library_root": str(library)}, follow_redirects=False)
    assert response.status_code == 303
    assert load_settings(config_dir).library_root == library


def test_changing_library_root_shows_other_models(configured, config_dir, tmp_path):
    """SET-06 AC-2."""
    other = tmp_path / "other"
    make_model(other, "Toys/Dragon")
    configured.post("/settings", data={"library_root": str(other)})
    page = configured.get("/")
    assert "Dragon" in page.text and "Cable Clip" not in page.text


def test_missing_library_root_is_explained(config_dir, tmp_path):
    """LIB-11 AC-10."""
    missing = tmp_path / "unplugged-drive"
    save_settings(config_dir, Settings(missing, 8765))
    page = client_for(config_dir).get("/")
    assert str(missing) in page.text
    assert 'href="/settings"' in page.text


def test_library_override(config_dir, library, tmp_path):
    """RUN-07."""
    save_settings(config_dir, Settings(library, 8765))
    other = tmp_path / "copy"
    make_model(other, "Copied Model")
    page = client_for(config_dir, library_override=other).get("/")
    assert "Copied Model" in page.text


# --- overview --------------------------------------------------------------------------

def test_overview_lists_cards_with_placeholder(configured):
    """OVR-01, OVR-02, OVR-09, OVR-12 AC-1."""
    page = configured.get("/")
    assert page.text.count('class="model-card"') == 3
    assert 'id="model-count">3 models<' in page.text
    assert "placeholder.svg" in page.text
    assert "Home / Study" in page.text
    assert "desk" in page.text


def test_overview_search(configured):
    """OVR-04."""
    page = configured.get("/", params={"q": "clip"})
    assert page.text.count('class="model-card"') == 1
    assert 'id="model-count">1 model<' in page.text


def test_htmx_request_returns_only_results(configured):
    """OVR-04: live update while typing replaces only the result list."""
    partial = configured.get("/", params={"q": "clip"}, headers={"HX-Request": "true"})
    assert "<html" not in partial.text
    assert 'id="results"' in partial.text
    assert partial.text.count('class="model-card"') == 1


def test_category_navigation(configured):
    """OVR-13."""
    page = configured.get("/")
    assert "/?cat=Home" in page.text
    assert "cat=Home%2FKitchen" in page.text  # SPEC-048 DEP-02
    filtered = configured.get("/", params={"cat": "Home", "sub": "Kitchen"})
    assert filtered.text.count('class="model-card"') == 1
    assert "Lid rack" in filtered.text


def test_keyword_filter(configured):
    """OVR-05."""
    page = configured.get("/", params=[("kw", "desk"), ("kw", "cable")])
    assert page.text.count('class="model-card"') == 1


def test_card_links_to_details(configured):
    """OVR-03, DET-01."""
    page = configured.get("/", params={"q": "lid"})
    link = re.search(r'href="(/models/[0-9a-f-]{36})"', page.text).group(1)
    details = configured.get(link)
    assert details.status_code == 200
    assert "Lid rack" in details.text
    assert "model.stl" in details.text


def test_unknown_model_is_404(configured):
    assert configured.get("/models/00000000-0000-0000-0000-000000000000").status_code == 404


def test_rescan(configured, library):
    """OVR-11."""
    configured.get("/")  # index is built on first use
    make_model(library, "Home/Added Later")
    assert "Added Later" not in configured.get("/").text
    configured.post("/rescan")
    assert "Added Later" in configured.get("/").text


# --- import dialog ---------------------------------------------------------------------

def test_new_model_form(configured):
    """ADD-10, OVR-10."""
    assert 'href="/models/new"' in configured.get("/").text
    form = configured.get("/models/new")
    for field in ("title", "category", "keywords", "description", "source_urls", "files"):  # SPEC-048 DEP-06
        assert f'name="{field}"' in form.text
    assert "multiple" in form.text
    assert "<option value=\"Home\">" in form.text or 'value="Home"' in form.text  # existing categories offered


def test_import_via_form(configured, library):
    """ADD-10, ADD-11, ADD-12."""
    response = configured.post(
        "/models",
        data={"title": "Cable Tidy", "category": "Home", "subcategory": "Study",
              "keywords": "desk, cable", "description": "", "source_urls": "https://www.printables.com/model/2\n"},
        files=[("files", ("tidy.stl", STL_BYTES, "model/stl"))],
        follow_redirects=False)
    assert response.status_code == 303
    assert (library / "Home" / "Study" / "Cable Tidy" / "tidy.stl").exists()
    details = configured.get(response.headers["location"])
    assert "Cable Tidy" in details.text
    assert "Cable Tidy" in configured.get("/").text


def test_import_without_model_file_is_refused(configured, library):
    """ADD-13 AC-5."""
    response = configured.post(
        "/models", data={"title": "Only PDF"}, files=[("files", ("a.pdf", b"%PDF", "application/pdf"))])
    assert response.status_code == 400
    assert "at least one model file" in response.text
    assert not any(p.name == "Only PDF" for p in library.rglob("*"))


def test_import_without_title_is_refused(configured):
    response = configured.post("/models", data={"title": " "}, files=[("files", ("a.stl", STL_BYTES, "model/stl"))])
    assert response.status_code == 400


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
    """NFR-02: scripts, styles and images only from the application itself."""
    web = client_for(tmp_path / "first start") if path == "/setup" else configured  # SET-05, Q-476
    page = web.get(path)
    assert ("Welcome to 3D Butler" in page.text) == (path == "/setup")
    for match in re.finditer(r'<(script|link|img)[^>]+(src|href)="([^"]+)"', page.text):
        assert match.group(3).startswith("/"), match.group(0)


def test_static_htmx_is_served(configured):
    response = configured.get("/static/vendor/htmx.min.js")
    assert response.status_code == 200
