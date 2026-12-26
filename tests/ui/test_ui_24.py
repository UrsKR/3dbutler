"""Step 24 in a real browser: the trail in the top bar and the category chips (SPEC-062 AC-1 to AC-7)."""

import json
import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e54"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e55"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e56"
LOOSE = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e57"
DEEP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e58"
LONG = [f"{name} with a rather long name" for name in ("Household", "Kitchen", "Drawers", "Dividers", "Cutlery", "Forks")]


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"24-{name}.png")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    group = library / "Home" / "Slatwall" / "Shelf"
    group.mkdir(parents=True)
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (group / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Hook", id=HOOK, keywords=["wall", "metal"], files=("a.stl", "b.stl"))
    make_model(library, "Loose", id=LOOSE)
    make_model(library, "/".join([*LONG, "Fork tray"]), id=DEEP)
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


def trail(page):
    return page.get_by_role("navigation", name="Location").get_by_role("link")


def test_the_way_back(page, live):
    """AC-1, AC-2."""
    url, _ = live
    page.goto(f"{url}/models/{CLOUD}")
    expect(trail(page)).to_have_text(["Home", "Slatwall", "Shelf"])
    shot(page, "member")
    trail(page).get_by_text("Shelf").click()
    expect(page.locator("h1")).to_have_text("Shelf")
    shot(page, "group")
    trail(page).get_by_text("Home").click()
    expect(page).to_have_url(f"{url}/?cat=Home")
    expect(page.locator(".model-card")).to_have_count(2)


def test_the_category_opens_the_panel(page, live):
    """AC-3, TRL-05: like the keywords next to it."""
    url, library = live
    page.goto(f"{url}/models/{HOOK}")
    shot(page, "model")
    button = page.get_by_role("button", name="Change category of Hook")
    expect(button).to_have_text("Home / Slatwall")
    expect(button).to_have_attribute("title", "Change category")
    button.click()
    panel = page.get_by_role("dialog", name="Change category of Hook")
    expect(panel.get_by_role("combobox", name="Path")).to_have_value("Home / Slatwall")
    expect(button).to_have_attribute("aria-expanded", "true")
    shot(page, "panel")
    page.keyboard.press("Escape")
    expect(panel).to_have_count(0)
    expect(button).to_be_focused()
    page.keyboard.press("Enter")
    page.get_by_role("combobox", name="Path").fill("Workshop")
    page.keyboard.press("Enter")
    expect(trail(page)).to_have_text(["Workshop"])
    expect(button).to_have_text("Workshop")
    assert (library / "Workshop/Hook").is_dir()


def test_the_category_of_a_group(page, live):
    """AC-4."""
    url, library = live
    page.goto(f"{url}/groups/{SHELF}")
    page.get_by_role("button", name="Change category of Shelf").click()
    page.get_by_role("combobox", name="Path").fill("Workshop")
    page.keyboard.press("Enter")
    expect(trail(page)).to_have_text(["Workshop"])
    assert (library / "Workshop/Shelf/Cloud").is_dir()
    page.locator(".group-keywords .chip").click()
    expect(page.get_by_role("dialog")).to_have_count(0)


def test_without_a_category(page, live):
    """AC-5, TRL-06."""
    url, library = live
    page.goto(f"{url}/models/{LOOSE}")
    expect(trail(page)).to_have_text(["Uncategorized"])
    hint = page.get_by_text("Add category")
    page.mouse.move(5, 700)
    expect(hint).to_be_hidden()
    page.locator("h1").hover()
    expect(hint).to_be_visible()
    shot(page, "uncategorized")
    hint.click()
    page.get_by_role("combobox", name="Path").fill("Garden")
    page.keyboard.press("Enter")
    expect(trail(page)).to_have_text(["Garden"])
    assert (library / "Garden/Loose").is_dir()


@pytest.mark.parametrize("width", [1280, 760, 480])
def test_a_long_path(page, live, width):
    """AC-6, TRL-03."""
    url, _ = live
    page.set_viewport_size({"width": width, "height": 700})
    page.goto(url)
    height = page.locator(".topbar").bounding_box()["height"]
    page.goto(f"{url}/models/{DEEP}")
    shot(page, f"long-{width}")
    bar = page.locator(".topbar").bounding_box()
    assert bar["height"] <= height + 1
    quit_button = page.get_by_role("button", name="Quit 3D Butler").bounding_box()
    assert quit_button["x"] + quit_button["width"] <= width
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(trail(page)).to_have_count(6)
    boxes = [link.bounding_box() for link in trail(page).all()]
    assert all(box["width"] > 10 for box in boxes)
    assert boxes[-1]["x"] + boxes[-1]["width"] <= page.locator(".topbar .actions").bounding_box()["x"]
    expect(trail(page).last).to_have_attribute("title", LONG[-1])


def style(locator, name):
    return locator.evaluate(f"(node) => getComputedStyle(node).{name}")


def test_highlights(page, live):
    """AC-8, TRL-09, TRL-10."""
    url, _ = live
    page.goto(f"{url}/models/{HOOK}")
    button = page.get_by_role("button", name="Change category of Hook")
    assert style(button, "backgroundColor") == "rgba(0, 0, 0, 0)" and style(button, "boxShadow") == "none"
    before = button.bounding_box()
    button.hover()
    yellow, line = style(button, "backgroundColor"), style(button, "boxShadow")
    assert yellow == "rgb(255, 243, 214)" and line.endswith("0px 0px 0px 1px")
    assert button.bounding_box() == before  # nothing moves
    assert button.bounding_box()["y"] < page.locator(".card-keywords .chip").first.bounding_box()["y"] + 10  # one line
    shot(page, "hover-chips")
    keywords = page.get_by_role("button", name="Edit keywords of Hook")
    before = keywords.bounding_box()
    keywords.hover()
    assert style(keywords, "boxShadow") == line and keywords.bounding_box() == before
    shot(page, "hover-keywords")
    for link in (trail(page).get_by_text("Home"), page.locator(".topbar").get_by_role("link", name="Overview")):
        assert "underline" not in style(link, "textDecorationLine")
        link.hover()
        assert "underline" in style(link, "textDecorationLine")
    shot(page, "hover-trail")
    page.goto(url)
    on_card = page.get_by_role("button", name="Change category of Hook")
    on_card.hover()
    assert style(on_card, "backgroundColor") == yellow and style(on_card, "boxShadow") == line
    shot(page, "hover-card")
    on_card = page.get_by_role("button", name="Edit keywords of Hook")
    on_card.hover()
    assert style(on_card, "boxShadow") == line
    shot(page, "hover-card-keywords")
    page.goto(f"{url}/groups/{SHELF}")
    members = page.locator(".group-keywords")
    before = members.bounding_box()
    assert before["width"] < 100  # as wide as its keywords
    members.hover()  # dashed: not to be clicked
    assert style(members, "boxShadow") == "none" and style(members, "outlineStyle") == "dashed"
    assert members.bounding_box() == before
    shot(page, "hover-group-keywords")


def test_the_keywords_page_has_icons(page, live):
    """SPEC-007 KEY-06, KEY-10: a checkmark for renaming, shown in the row in use, and a trash icon."""
    url, _ = live
    page.goto(f"{url}/keywords")
    row = page.get_by_role("row").filter(has=page.get_by_label("New name for metal"))
    rename, remove = row.get_by_role("button", name="Rename metal"), row.get_by_role("button")
    expect(rename).to_have_count(0)  # not visible
    row.hover()
    expect(rename).to_be_visible()
    shot(page, "keywords-page")
    page.mouse.move(5, 5)
    row.get_by_label("New name for metal").fill("steel")
    expect(rename).to_be_visible()
    assert remove.last.get_attribute("title") == "Remove metal from all models"
    page.keyboard.press("Tab")
    expect(rename).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.get_by_label("New name for steel")).to_be_visible()


def test_leaving_a_group_is_a_warning(page, live):
    """AC-9, TRL-11."""
    url, _ = live
    page.goto(f"{url}/models/{CLOUD}")
    page.get_by_role("button", name="Change category of Cloud").click()
    status = page.locator("#category-panel-status")
    expect(status).to_have_text("No change")
    muted = style(status, "color")
    page.get_by_role("combobox", name="Path").fill("Workshop")
    expect(status).to_have_text("Leave group")
    red = style(status, "color")
    assert red != muted
    expect(page.get_by_role("button", name="Save")).to_be_enabled()
    shot(page, "leave-group")
    page.get_by_role("combobox", name="Path").fill("Home / Slatwall")
    expect(status).to_have_text("No change")
    assert style(status, "color") == muted
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("button", name="Change category of Hook").click()
    page.get_by_role("combobox", name="Path").fill("Workshop")
    expect(status).to_have_text("Move")
    assert style(status, "color") == muted


@pytest.mark.parametrize("view", ["grid", "list"])
def test_the_group_mark_leads_to_the_group(page, live, view):
    """SPEC-014 GRP-04."""
    url, _ = live
    page.goto(f"{url}/?view={view}")
    shot(page, f"group-mark-{view}")
    page.get_by_text("Group · 1 member").click()
    expect(page).to_have_url(f"{url}/groups/{SHELF}")
