"""UI acceptance tests in a real browser (Playwright): SPEC-005, import dialog, NFR-02."""

import socket
import threading
import time
from urllib.parse import urlparse

import pytest
import uvicorn
from conftest import STL_BYTES, make_model

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live_server(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", keywords=["desk"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    config = tmp_path / "config"
    save_settings(config, Settings(library, 8765))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def card_titles(page):
    return sorted(page.locator(".model-card .title").all_inner_texts())


def test_overview_shows_all_models(page, live_server):
    url, _ = live_server
    page.goto(url)
    assert card_titles(page) == ["Cable Clip", "Lid rack", "Node Panel"]


def test_search_updates_while_typing(page, live_server):
    """OVR-04 AC-2: no Enter, no button."""
    url, _ = live_server
    page.goto(url)
    page.get_by_role("searchbox").press_sequentially("clip")
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert card_titles(page) == ["Cable Clip"]


def test_category_navigation_filters(page, live_server):
    """OVR-13."""
    url, _ = live_server
    page.goto(url)
    page.locator("nav.categories").get_by_role("link", name="Kitchen").click()
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert card_titles(page) == ["Lid rack"]


def test_import_dialog(page, live_server, tmp_path):
    """ADD-10, ADD-11: create a model from a file on disk."""
    url, library = live_server
    source = tmp_path / "Downloads" / "tidy.stl"
    source.parent.mkdir()
    source.write_bytes(STL_BYTES)
    page.goto(url)
    page.get_by_text("Add", exact=True).click()  # SPEC-005 OVR-17: in the "Add" menu
    page.get_by_role("link", name="Model", exact=True).click()
    dialog = page.get_by_role("dialog", name="Add model")  # SPEC-061 DLG-20
    dialog.get_by_label("Title").fill("Cable Tidy")
    dialog.get_by_label("Category", exact=True).fill("Home / Study")  # SPEC-048 DEP-06
    dialog.get_by_label("Files").set_input_files(str(source))
    dialog.get_by_role("button", name="Create model").click()
    page.wait_for_url("**/models/*")
    assert page.locator("h1").inner_text() == "Cable Tidy"
    assert (library / "Home" / "Study" / "Cable Tidy" / "tidy.stl").exists()


def test_no_requests_leave_the_machine(page, live_server):
    """NFR-01, NFR-02."""
    url, _ = live_server
    hosts = set()
    page.on("request", lambda request: hosts.add(urlparse(request.url).hostname))
    page.goto(url)
    page.goto(url + "/models/new")
    page.goto(url + "/settings")
    assert hosts == {"127.0.0.1"}
