"""Only on this computer and without the internet (specs/areas/vision.md, NFR-01; specs/areas/settings.md, RUN-02)."""

import re

import pytest
from conftest import BASE, client_for, make_model
from fastapi.testclient import TestClient
from project_files import ROOT

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import AREAS, create_app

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


def every_address():
    """(method, address) of every page and action, and one of the scripts."""
    for route in (route for area in AREAS for route in area.router.routes):
        for method in route.methods:
            yield method, re.sub(r"{[^}]*}", "x", route.path)
    yield "GET", "/static/app.css"


@pytest.mark.parametrize("sender", ["cross-site", "same-site"])
def test_requests_from_other_websites_are_refused(configured, sender):
    """AC-SET-43 (RUN-11): at every address, before anything is done; "same-site" is another port of this computer."""
    addresses = set(every_address())
    assert {("GET", "/api/validate"), ("GET", "/api/picker"), ("GET", "/models/import-folder"), ("POST", "/quit")} <= addresses
    answers = {(method, address): configured.request(method, address, headers={"Sec-Fetch-Site": sender}, follow_redirects=False)
               for method, address in addresses}
    assert [address for address, answer in answers.items() if answer.status_code != 403] == []


@pytest.mark.parametrize("address", ["/api/validate?field=library_root&path=", "/api/picker?path=", "/models/import-folder?path="])
def test_a_folder_named_by_another_website_is_not_looked_for(configured, tmp_path, address):
    """AC-SET-43 (RUN-11), AC-SET-44 (RUN-12): nothing on the page repeats the address, so that no click sends it again."""
    folder = tmp_path / "Somewhere"
    make_model(folder, "Hook")
    refused = configured.get(address + str(folder), headers={"Sec-Fetch-Site": "cross-site"})
    assert "cannot be opened from other websites" in refused.text
    assert "Somewhere" not in refused.text and "Hook" not in refused.text and "<form" not in refused.text
    assert re.findall(r'<a [^>]*href="([^"]*)"', refused.text) == ["/"]


@pytest.mark.parametrize("sender", [{}, {"Sec-Fetch-Site": "none"}, {"Sec-Fetch-Site": "same-origin"}])
def test_requests_of_the_user_are_answered(configured, tmp_path, sender):
    """AC-SET-46 (RUN-14)."""
    assert "Cable Clip" in configured.get("/", headers=sender).text
    answer = configured.get("/api/validate", params={"field": "library_root", "path": str(tmp_path)}, headers=sender)
    assert answer.status_code == 200 and answer.json()["error"] is None
    assert configured.post("/rescan", headers=sender, follow_redirects=False).status_code == 303


@pytest.mark.parametrize(("address", "headers", "status"), [
    ("/", {}, 200), ("/settings", {}, 200), ("/nowhere", {}, 404), ("/static/app.css", {}, 200), ("/api/health", {}, 200),
    ("/models/bulk-import", {}, 303), ("/", {"Sec-Fetch-Site": "cross-site"}, 403), ("/", {"Host": "evil.example"}, 400)])
def test_no_page_can_be_embedded(configured, address, headers, status):
    """AC-SET-45 (RUN-13)."""
    answer = configured.get(address, headers=headers, follow_redirects=False)
    assert answer.status_code == status
    assert answer.headers["content-security-policy"] == "frame-ancestors 'none'"
    assert answer.headers["x-frame-options"] == "DENY"


def test_an_answer_to_a_dialog_cannot_be_embedded_either(configured):
    """AC-SET-45 (RUN-13), DLG-03."""
    answer = configured.post("/rescan", headers={"X-Dialog": "1"})
    assert answer.status_code == 204 and answer.headers["x-frame-options"] == "DENY"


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
