"""Step 18a in a real browser: the category tree with deeper levels (SPEC-048 DEP-02, DEP-03; AC-2, AC-3)."""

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
    make_model(library, "Home/Kitchen/Drawers/Handle")
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Home/Battery stand")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def test_tree_opens_level_by_level(page, live):
    """AC-2 (DEP-02, Q-287): Drawers appears once Kitchen is selected; each level filters what is below it."""
    page.goto(f"{live}/?view=grid")
    nav = page.get_by_role("navigation", name="Categories")
    expect(nav.get_by_role("link", name="Drawers")).to_have_count(0)
    nav.get_by_role("link", name="Kitchen 2").click()
    expect(page.locator(".model-card .title")).to_have_text(["Handle", "Lid rack"])
    nav.get_by_role("link", name="Drawers 1").click()
    expect(page.locator(".model-card .title")).to_have_text(["Handle"])
    expect(nav.get_by_role("link", name="Drawers 1")).to_have_attribute("aria-current", "page")
    expect(page.locator(".result-count")).to_contain_text("in Home / Kitchen / Drawers")


def test_uncategorized_within_a_level(page, live):
    """AC-3 (DEP-03): the entry within Home / Kitchen shows only Lid rack, headed with the path."""
    page.goto(f"{live}/?view=grid&cat=Home%2FKitchen")
    kitchen = page.get_by_role("navigation", name="Categories").locator("li", has=page.get_by_role(
        "link", name="Kitchen 2", exact=True)).last  # the innermost: Home's item contains it too
    kitchen.get_by_role("link", name="Uncategorized 1").click()
    expect(page.locator(".model-card .title")).to_have_text(["Lid rack"])
    expect(page.locator(".result-count")).to_contain_text("Home / Kitchen · Uncategorized")


def test_search_keeps_the_level(page, live):
    """DEP-02 with OVR-04: typing in the search keeps the selected level."""
    page.goto(f"{live}/?view=grid&cat=Home%2FKitchen")
    page.get_by_role("searchbox", name="Search").fill("a")
    expect(page).to_have_url(f"{live}/?q=a&cat=Home%2FKitchen&sort=title")
    expect(page.locator(".model-card .title")).to_have_text(["Handle", "Lid rack"])
