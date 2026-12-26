"""Step 18e in a real browser: the category in place on the details pages and the overview's cards, and the
grouping page (SPEC-048 DEP-16 to DEP-19, DEP-21; AC-14 to AC-19, AC-21)."""

import json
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
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000018f1"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18f1"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18f2"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Slatwall/Hook", id=HOOK)
    shelf = library / "Home" / "Slatwall" / "Shelf"
    shelf.mkdir(parents=True)
    (shelf / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": G_SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Shelf/Peg", keywords=["gift"])
    make_model(library, "Loose")
    make_model(library, "Garden/Hose clip")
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


def card(page, title):
    return page.locator("article.model-card", has=page.locator(".title", has_text=title))


def test_details_page_moves_the_model(page, live):
    """AC-14 (DEP-16)."""
    url, library = live
    page.goto(f"{url}/models/{HOOK}")
    pen = page.get_by_role("button", name="Change category of Hook")
    pen.click()
    panel = page.get_by_role("dialog", name="Change category of Hook")
    field = panel.get_by_role("combobox", name="Path")
    expect(field).to_have_value("Home / Slatwall")
    expect(panel.get_by_role("status")).to_have_text("No change")
    field.fill("Workshop / Wall")
    expect(panel.get_by_role("status")).to_have_text("Move")
    field.press("Enter")
    expect(page.get_by_role("navigation", name="Location").get_by_role("link")).to_have_text(["Workshop", "Wall"])
    assert (library / "Workshop" / "Wall" / "Hook").is_dir()


def test_member_leaves_its_group(page, live):
    """AC-15 (DEP-16, Q-302)."""
    url, library = live
    page.goto(f"{url}/models/{CLOUD}")
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_be_visible()
    expect(page.get_by_role("link", name="Change group")).to_have_count(1)  # DEP-17
    page.get_by_role("button", name="Change category of Cloud").click()
    field = page.get_by_role("combobox", name="Path")
    expect(field).to_have_value("Home / Slatwall")
    field.fill("Workshop")
    expect(page.locator("#category-panel-status")).to_have_text("Leave group")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link").first).to_have_text("Workshop")
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_have_count(0)
    assert (library / "Workshop" / "Cloud").is_dir()


def test_group_page(page, live):
    """AC-16 (DEP-16, DEP-18), AC-21 (DEP-21)."""
    url, library = live
    page.goto(f"{url}/groups/{G_SHELF}")
    expect(page.get_by_role("link", name="Add to a group")).to_have_count(0)
    keywords = page.locator(".model-keywords .group-keywords")
    expect(keywords).to_have_attribute(
        "title", "Keywords of a group come from its members; edit them on the members' pages.")
    expect(keywords.locator(".chip")).to_have_text(["wall", "gift"])
    expect(page.locator(".model-keywords .category-path")).to_have_text("Home / Slatwall")
    pen = page.get_by_role("button", name="Change category of Shelf")
    pen.click()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(pen).to_be_focused()
    pen.click()
    page.get_by_role("combobox", name="Path").fill("Workshop")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link").first).to_have_text("Workshop")
    assert (library / "Workshop" / "Shelf" / "Cloud").is_dir()


def test_card_changes_the_category_and_stays(page, live):
    """AC-18 (DEP-19, Q-306)."""
    url, library = live
    page.goto(f"{url}/?view=grid&cat=Home%2FSlatwall")
    button = card(page, "Hook").get_by_role("button", name="Change category of Hook")
    expect(button).to_have_text("Home / Slatwall")
    button.click()
    panel = page.get_by_role("dialog", name="Change category of Hook")
    panel.get_by_role("combobox", name="Path").fill("Workshop / Wall")
    expect(panel.get_by_role("status")).to_have_text("Move")
    panel.get_by_role("button", name="Save").click()
    expect(panel).to_have_count(0)
    expect(button).to_have_text("Workshop / Wall")  # stays until the overview is filtered again
    expect(button).to_be_focused()
    assert (library / "Workshop" / "Wall" / "Hook").is_dir()
    page.goto(f"{url}/?view=grid&cat=Home%2FSlatwall")
    expect(card(page, "Hook")).to_have_count(0)


def test_group_card_and_escape(page, live):
    """DEP-19 (Q-307), Escape returns the focus."""
    url, _ = live
    page.goto(f"{url}/?view=grid")
    button = card(page, "Shelf").get_by_role("button", name="Change category of Shelf")
    button.click()
    expect(page.get_by_role("dialog", name="Change category of Shelf")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(button).to_be_focused()


def test_add_category_on_hover(page, live):
    """AC-19 (DEP-19, Q-308)."""
    url, library = live
    page.goto(f"{url}/?view=grid")
    hint = card(page, "Loose").locator(".category-button .add-hint")
    expect(hint).to_have_text("Add category")
    expect(hint).to_be_hidden()
    card(page, "Loose").hover()
    expect(hint).to_be_visible()
    hint.click()
    page.get_by_role("combobox", name="Path").fill("Garden")
    page.get_by_role("button", name="Save").click()
    expect(card(page, "Loose").get_by_role("button", name="Change category of Loose")).to_have_text("Garden")
    assert (library / "Garden" / "Loose").is_dir()


def test_list_view_and_live_search(page, live):
    """DEP-19 in the list view and after the results are replaced by a filter."""
    url, _ = live
    page.goto(f"{url}/?view=list")
    page.get_by_role("searchbox").fill("hose")
    row = page.locator("tr.model-row", has=page.get_by_role("link", name="Hose clip"))
    expect(page.locator("tr.model-row")).to_have_count(1)
    row.get_by_role("button", name="Change category of Hose clip").click()
    expect(page.get_by_role("combobox", name="Path")).to_have_value("Garden")


def test_grouping_page(page, live):
    """AC-17 (DEP-17)."""
    url, _ = live
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("link", name="Add to a group").click()
    expect(page.get_by_role("heading", name="Group Hook", level=1)).to_be_visible()
    expect(page.get_by_role("radio")).to_have_count(2)
