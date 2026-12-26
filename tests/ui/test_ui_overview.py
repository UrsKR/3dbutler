"""The overview in a real browser (specs/areas/overview.md): the corrections of version 1.4.6 (Q-443, Q-444, Q-446)."""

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


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", keywords=["gift"], created_at="2023-01-01T00:00:00+00:00")
    make_model(library, "Home/Pot", keywords=["gift", "wall"], created_at="2025-01-01T00:00:00+00:00")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(config, cache_dir=tmp_path / "cache"), host="127.0.0.1",
                                           port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def titles(page):
    return page.locator(".model-card .title")


def test_back_shows_the_overview_as_it_was(page, live):
    """AC-OVR-15: also after a second search, and within the overview."""
    url, _ = live
    page.goto(url)
    search = page.get_by_role("searchbox", name="Search")
    search.fill("hook")
    expect(titles(page)).to_have_text(["Hook"])
    titles(page).click()
    expect(page.locator("h1")).to_have_text("Hook")
    page.go_back()
    expect(titles(page)).to_have_text(["Hook"])
    expect(page.locator(".topbar")).to_be_visible()
    expect(search).to_have_value("hook")
    page.get_by_label("Sort").select_option("added")
    search.fill("")
    expect(titles(page)).to_have_text(["Pot", "Hook"])
    search.fill("pot")
    expect(titles(page)).to_have_text(["Pot"])
    page.go_back()
    expect(titles(page)).to_have_text(["Pot", "Hook"])
    expect(search).to_have_value("")
    expect(page.get_by_label("Sort")).to_have_value("added")
    page.get_by_role("button", name="Edit keywords of Hook").click()  # the page works as before
    expect(page.get_by_role("dialog", name="Keywords of Hook")).to_be_visible()


def test_filters_keep_the_sorting(page, live):
    """AC-OVR-08."""
    url, _ = live
    page.goto(url)
    page.get_by_label("Sort").select_option("added")
    expect(titles(page)).to_have_text(["Pot", "Hook"])
    page.get_by_role("navigation", name="Keywords").get_by_role("link", name="gift").click()
    expect(page.get_by_role("navigation", name="Keywords").locator(".selected")).to_have_count(1)
    expect(page.get_by_label("Sort")).to_have_value("added")
    expect(titles(page)).to_have_text(["Pot", "Hook"])
    page.get_by_label("Sort").select_option("title")  # and back
    expect(titles(page)).to_have_text(["Hook", "Pot"])
    page.get_by_role("navigation", name="Categories").get_by_role("link", name="Home").click()
    expect(page.locator(".result-count")).to_contain_text("in Home")
    expect(page.get_by_label("Sort")).to_have_value("title")


def test_a_rescan_keeps_search_and_sorting(page, live):
    """AC-OVR-11."""
    url, library = live
    page.goto(f"{url}/?cat=Home")
    page.get_by_label("Sort").select_option("added")
    expect(titles(page)).to_have_text(["Pot", "Hook"])
    page.get_by_role("searchbox", name="Search").fill("hook")
    expect(titles(page)).to_have_text(["Hook"])
    make_model(library, "Home/Hook 2", created_at="2026-01-01T00:00:00+00:00")
    page.get_by_role("button", name="Rescan library").click()
    expect(titles(page)).to_have_text(["Hook 2", "Hook"])
    expect(page.get_by_role("searchbox", name="Search")).to_have_value("hook")
    expect(page.locator(".result-count")).to_contain_text("in Home")


def test_the_new_models_stay_selected(page, live):
    """AC-OVR-18."""
    url, library = live
    for name in ("New hook", "New pot"):
        (library / name).mkdir()
        (library / name / "a.stl").write_bytes(b"solid x\nendsolid x\n")
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    page.get_by_role("link", name="Show them").click()
    expect(titles(page)).to_have_text(["New hook", "New pot"])
    page.get_by_role("searchbox", name="Search").fill("hook")
    expect(titles(page)).to_have_text(["New hook"])
    page.get_by_role("link", name="Show all models").click()
    expect(titles(page)).to_have_count(4)
