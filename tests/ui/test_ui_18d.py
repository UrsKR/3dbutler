"""Step 18d in a real browser: renaming and moving a level in the panel below the result heading (SPEC-048 DEP-14,
DEP-15 with DEP-08, DEP-09; AC-12, AC-13). Replaces the browser test of the page of step 18c."""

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
RACK = "9a1e0c6e-0000-4000-8000-000000001841"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Drawers/Handle", id=RACK)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Lid rack")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def open_panel(page, url):
    page.goto(f"{url}/?view=grid&cat=Home%2FKitchen%2FDrawers")
    pen = page.get_by_role("button", name="Rename or move Home / Kitchen / Drawers")
    pen.click()
    return pen, page.get_by_role("dialog", name="Rename or move Home / Kitchen / Drawers")


def test_rename_with_enter(page, live):
    """AC-12: the panel holds the whole path; Enter saves; the overview shows the level at its new place."""
    url, library = live
    _pen, panel = open_panel(page, url)
    field = panel.get_by_role("combobox", name="Path")
    expect(field).to_have_value("Home / Kitchen / Drawers")
    expect(field).to_be_focused()
    expect(panel.get_by_role("status")).to_have_text("No change")  # AC-13
    field.fill("Home / Kitchen / Drawer parts")
    expect(panel.get_by_role("status")).to_have_text("Rename")
    field.press("Enter")
    expect(page.locator(".result-count")).to_contain_text("2 models in Home / Kitchen / Drawer parts")
    assert (library / "Home" / "Kitchen" / "Drawer parts" / "Handle").is_dir()


def test_status_and_refusal_before_saving(page, live):
    """AC-13: the operation in a word; a refused path in red, "Save" and Enter disabled."""
    url, library = live
    _pen, panel = open_panel(page, url)
    field = panel.get_by_role("combobox", name="Path")
    status = panel.get_by_role("status")
    save = panel.get_by_role("button", name="Save")
    field.fill("Home / Drawers")
    expect(status).to_have_text("Move")
    expect(save).to_be_enabled()
    field.fill("Home / Kitchen / Lid rack / Drawers")
    expect(status).to_have_text("Model folder in path")
    expect(status).to_have_class("panel-status path-error")
    expect(save).to_be_disabled()
    field.press("Enter")
    expect(panel).to_be_visible()
    assert (library / "Home" / "Kitchen" / "Drawers").is_dir()
    field.fill("Home / Drawers")
    expect(status).to_have_text("Move")
    save.click()  # DEP-09: with everything in it
    expect(page.locator(".result-count")).to_contain_text("2 models in Home / Drawers")
    assert (library / "Home" / "Drawers" / "Handle").is_dir()
    assert not (library / "Home" / "Kitchen" / "Drawers").exists()


def test_escape_cancel_and_click_outside(page, live):
    """AC-12, DEP-14: closed without saving; Escape and Cancel return the focus to the pen icon."""
    url, library = live
    pen, panel = open_panel(page, url)
    panel.get_by_role("combobox", name="Path").fill("Home / Elsewhere")
    page.keyboard.press("Escape")
    expect(panel).to_have_count(0)
    expect(pen).to_be_focused()
    expect(pen).to_have_attribute("aria-expanded", "false")
    pen.click()
    expect(panel.get_by_role("combobox", name="Path")).to_have_value("Home / Kitchen / Drawers")
    panel.get_by_role("button", name="Cancel").click()
    expect(panel).to_have_count(0)
    expect(pen).to_be_focused()
    pen.click()
    page.locator("h1, .result-count").first.click(position={"x": 2, "y": 2})
    expect(panel).to_have_count(0)
    assert (library / "Home" / "Kitchen" / "Drawers").is_dir()


def test_insert_a_level(page, live):
    """AC-20 (DEP-20): a path below the level's own inserts a level; the overview shows it."""
    url, library = live
    _pen, panel = open_panel(page, url)
    field = panel.get_by_role("combobox", name="Path")
    field.fill("Home / Kitchen / Drawers / Inner")
    expect(panel.get_by_role("status")).to_have_text("Move")
    field.press("Enter")
    expect(page.locator(".result-count")).to_contain_text("2 models in Home / Kitchen / Drawers / Inner")
    assert [p.name for p in (library / "Home" / "Kitchen" / "Drawers").iterdir()] == ["Inner"]
    assert (library / "Home" / "Kitchen" / "Drawers" / "Inner" / "Handle").is_dir()


def test_merge_a_level_back(page, live):
    """AC-22 (DEP-22): the reverse of inserting a level."""
    url, library = live
    _pen, panel = open_panel(page, url)
    field = panel.get_by_role("combobox", name="Path")
    field.fill("Home / Kitchen / Drawers / Inner")
    field.press("Enter")
    expect(page.locator(".result-count")).to_contain_text("in Home / Kitchen / Drawers / Inner")
    page.get_by_role("button", name="Rename or move Home / Kitchen / Drawers / Inner").click()
    field = page.get_by_role("combobox", name="Path")
    field.fill("Home / Kitchen / Drawers")
    expect(page.locator("#category-panel-status")).to_have_text("Merge")
    field.press("Enter")
    expect(page).to_have_url(f"{url}/?cat=Home%2FKitchen%2FDrawers")
    expect(page.locator(".result-count")).not_to_contain_text("Inner")
    assert sorted(p.name for p in (library / "Home" / "Kitchen" / "Drawers").iterdir()) == ["Handle", "Knob"]
