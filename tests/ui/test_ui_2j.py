"""Step 2j in a real browser: renaming a category (SPEC-017 CAT-06, D-6)."""

import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Garden/Hose clip")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def test_rename_subcategory(page, live):
    """AC-10."""
    url, library = live
    page.goto(url)
    categories = page.locator("nav.categories")
    categories.get_by_role("link", name="Kitchen").click()
    page.get_by_role("button", name="Rename or move Home / Kitchen").click()  # SPEC-048 DEP-08, DEP-14
    page.get_by_label("Path").fill("Home / Cooking")
    page.get_by_role("button", name="Save").click()
    expect(page.locator(".result-count")).to_contain_text("in Home / Cooking")
    expect(categories).to_contain_text("Cooking")
    expect(categories).not_to_contain_text("Kitchen")
    assert (library / "Home" / "Cooking" / "Lid rack").is_dir()


def test_refusal(page, live):
    """AC-11."""
    url, library = live
    page.goto(url + "/?cat=Home")
    page.get_by_role("button", name="Rename or move Home").click()
    make_model(library, "Garden/Kitchen/Rake")  # SPEC-048 DEP-22: a merge is refused on a name clash
    page.get_by_label("Path").fill("garden")
    expect(page.locator(".category-panel .panel-status")).to_have_text("Name clash: Kitchen")
    expect(page.get_by_role("button", name="Save")).to_be_disabled()
    assert (library / "Home").is_dir()
