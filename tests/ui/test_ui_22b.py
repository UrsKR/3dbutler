"""Step 22b in a real browser: "How this page works" (SPEC-052 AC-9, AC-10)."""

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

from threedbutler import sample
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea3"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea5"
GUIDE = "How your library is organized"


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"22b-{name}.png")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK)
    make_model(library, "Home/Shelf/Board", keywords=["wall"])
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (library / "Home/Shelf/3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    sample.add_sample(library)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    save_settings(tmp_path / "config", Settings(library, guide_seen=False, page_guide_seen=False))
    app = create_app(tmp_path / "config", cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def box_on(page):
    return page.get_by_role("complementary", name="How this page works")


def library_on(page):
    return page.get_by_role("complementary", name=GUIDE)


def test_from_the_first_box(page, live):
    """AC-9: the box stays while the page is used; after "Close" nothing is highlighted."""
    page.goto(live)
    library_on(page).get_by_role("link", name="Show me a model").click()
    expect(page.get_by_role("heading", name="3DBenchy", exact=True)).to_be_visible()
    box = box_on(page)
    expect(box).to_be_visible()
    expect(page.locator(".viewer")).to_have_attribute("data-state", "ready", timeout=20000)
    shot(page, "box")
    box_area = box.bounding_box()
    for needed in (page.get_by_role("link", name="Edit files"), page.locator(".file-actions").first):  # not covered
        area = needed.bounding_box()
        assert (area["x"] + area["width"] <= box_area["x"] or area["x"] >= box_area["x"] + box_area["width"]
                or area["y"] + area["height"] <= box_area["y"])
    creator = page.get_by_role("button", name="Edit creator of 3DBenchy")
    expect(creator.locator("svg")).to_be_visible()
    lit = "e => getComputedStyle(e).boxShadow !== 'none'"
    places = [creator, page.get_by_role("button", name="Rename 3DBenchy"), page.locator(".category-path-button"),
              page.locator(".keywords-button"), page.get_by_role("link", name="Edit files")]
    assert all(place.evaluate(lit) for place in places)
    creator.click()
    page.keyboard.press("Escape")  # closes the panel only
    expect(page.locator(".field-panel")).to_have_count(0)
    expect(box).to_be_visible()
    creator.click()
    page.get_by_label("Creator", exact=True).fill("Maker Max")
    page.keyboard.press("Enter")
    expect(page.locator("dd[data-field=creator_name]")).to_have_text("Maker Max")
    expect(box).to_be_visible()
    page.reload()  # e.g. after a new name
    expect(box).to_be_visible()
    page.get_by_role("link", name="Edit files").click()
    expect(page.locator("dialog[open]")).to_have_count(1)
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    expect(box).to_be_visible()
    box.get_by_role("button", name="Close").click()
    expect(box).to_be_hidden()
    page.mouse.move(5, 5)
    assert not any(place.evaluate(lit) for place in places)
    page.reload()
    expect(box).to_be_hidden()


def test_once_by_itself(page, live):
    """AC-10."""
    page.goto(f"{live}/models/{HOOK}")
    expect(box_on(page)).to_be_visible()
    page.goto(f"{live}/models/{sample.ID}")
    expect(page.get_by_role("button", name="Rename 3DBenchy")).to_be_visible()
    expect(box_on(page)).to_be_hidden()
    page.goto(f"{live}/models/{HOOK}")
    expect(page.get_by_role("button", name="Rename Hook")).to_be_visible()
    expect(box_on(page)).to_be_hidden()


def test_from_the_footer(page, live):
    """AC-2: the same model, without loading the page; Esc closes the box."""
    page.set_viewport_size({"width": 1000, "height": 420})  # the footer is below the window
    page.goto(f"{live}/models/{HOOK}")
    page.keyboard.press("Escape")
    expect(box_on(page)).to_be_hidden()
    page.get_by_role("link", name="How this page works").click()
    expect(box_on(page)).to_be_visible()
    expect(page).to_have_url(f"{live}/models/{HOOK}")
    page.wait_for_timeout(300)  # nothing scrolls it later
    assert page.evaluate("scrollY") == 0
    page.keyboard.press("Escape")
    expect(box_on(page)).to_be_hidden()


def test_from_the_overview(page, live):
    """GDE-14."""
    page.goto(live)
    library_on(page).get_by_role("button", name="Close").click()
    page.get_by_role("link", name="How this page works").click()
    library = library_on(page)
    shot(page, "library")
    library.get_by_role("link", name="Show me a model").click()
    expect(page.get_by_role("heading", name="3DBenchy", exact=True)).to_be_visible()
    expect(box_on(page)).to_be_visible()


@pytest.mark.parametrize(("address", "title", "back"), [(f"/models/{HOOK}", "Hook", "Back to the model"),
                                                        (f"/groups/{SHELF}", "Shelf", "Back to the group")])
def test_to_the_library_and_back(page, live, address, title, back):
    """AC-11."""
    page.goto(live + address)
    page.get_by_role("link", name="How this page works").click()
    if title == "Shelf":  # GDE-17
        add = page.get_by_role("link", name="Add model to this group")
        assert add.evaluate("e => getComputedStyle(e).boxShadow !== 'none'")
    shot(page, title.lower())
    for _ in range(2):
        box_on(page).get_by_role("link", name=GUIDE).click()
        library = library_on(page)
        expect(library).to_be_visible()
        expect(page.locator(".model-card").first).to_be_visible()
        shot(page, f"library-{title.lower()}")
        library.get_by_role("link", name=back).click()
        expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()
        expect(box_on(page)).to_be_visible()
    box_on(page).get_by_role("link", name=GUIDE).click()
    expect(library).to_be_visible()
    page.keyboard.press("Escape")
    expect(library).to_be_hidden()
    expect(page).to_have_url(f"{live}/")
    page.goto(live + address)
    expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()
    expect(box_on(page)).to_be_hidden()  # it was left


def test_in_a_small_window(page, live):
    page.set_viewport_size({"width": 420, "height": 700})
    page.goto(f"{live}/models/{HOOK}")
    expect(box_on(page).get_by_role("button", name="Close")).to_be_in_viewport(ratio=1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    shot(page, "narrow")
    page.get_by_text("More information").scroll_into_view_if_needed()
    page.mouse.wheel(0, 5000)
    more, box = page.locator(".more-info"), box_on(page).bounding_box()
    page.wait_for_function("y => document.querySelector('.more-info').getBoundingClientRect().bottom <= y", arg=box["y"])
    expect(more).to_be_in_viewport()
