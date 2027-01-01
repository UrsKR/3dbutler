"""The boxes that explain a page, in a real browser (specs/areas/guidance.md, GDE-01 to GDE-14)."""

import pytest
from browser import shot
from conftest import make_group, make_model
from playwright.sync_api import expect

from threedbutler import sample

pytestmark = pytest.mark.ui

HEADING = "How your library is organized"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea3"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea5"
GUIDE = "How your library is organized"


@pytest.fixture
def live(tmp_path, serve):
    """No settings yet."""
    return serve()


@pytest.fixture
def live_hook(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK)
    make_model(library, "Home/Shelf/Board", keywords=["wall"])
    make_group(library, "Home/Shelf", id=SHELF)
    sample.add_sample(library)
    return serve(library, guide_seen=False, page_guide_seen=False)


def box_on(page):
    return page.get_by_role("complementary", name="How this page works")


def library_on(page):
    return page.get_by_role("complementary", name=GUIDE)


# --- the box of the overview (GDE-01, GDE-02, GDE-07) -------------------------------------------------------

def test_first_start(page, live, tmp_path):
    """AC-DLG-19."""
    page.goto(live)
    shot(page, "setup")
    page.get_by_role("link", name="A new or empty folder").click()
    page.get_by_label("Library folder", exact=True).fill(str(tmp_path / "Models"))
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("link", name="Not now").click()
    page.get_by_role("complementary", name="Adding models").get_by_role("link", name="Close").click()
    box = page.get_by_role("complementary", name=HEADING)
    expect(box).to_contain_text("We added a sample model, 3DBenchy")
    expect(box.get_by_role("button", name="Close")).to_be_in_viewport(ratio=1)
    lit = "e => getComputedStyle(e).boxShadow !== 'none'"
    places = page.locator(".categories, .keyword-filter")
    assert all(place.evaluate(lit) for place in places.all())
    shot(page, "box")
    page.locator(".keyword-filter").get_by_role("link", name="sample").click()  # the page can be used, the box stays
    expect(page).to_have_url(f"{live}/?kw=sample")
    expect(box).to_be_visible()
    page.keyboard.press("Escape")
    expect(box).to_be_hidden()
    assert not any(place.evaluate(lit) for place in places.all())
    page.goto(live)
    expect(page.locator(".model-card")).to_have_count(1)
    expect(box).to_be_hidden()
    page.get_by_role("link", name="3DBenchy").first.click()
    expect(page.locator(".viewer")).to_have_attribute("data-state", "ready", timeout=20000)
    expect(page.locator(".dimensions")).to_contain_text("60 × 31 × 48 mm")


def test_the_box_of_the_overview_from_the_footer(page, live, tmp_path):
    """AC-DLG-21 (GDE-02); GDE-05: also in a small window."""
    make_model(tmp_path / "Models", "Home/Hook")
    page.goto(live)
    box = page.get_by_role("complementary", name=HEADING)
    page.get_by_role("link", name="The folder with your current collection").click()
    page.get_by_label("Library folder", exact=True).fill(str(tmp_path / "Models"))
    page.get_by_role("button", name="Continue").click()
    expect(box).not_to_contain_text("3DBenchy")
    box.get_by_role("button", name="Close").click()
    page.goto(f"{live}/?q=hook")
    page.set_viewport_size({"width": 420, "height": 420})
    page.get_by_role("link", name="How this page works").click()
    expect(box).to_be_visible()
    assert page.evaluate("scrollY") == 0
    assert box.evaluate("d => d.scrollWidth <= d.clientWidth")
    bar = page.locator(".topbar").bounding_box()
    assert box.bounding_box()["y"] >= bar["y"] + bar["height"]
    expect(box.get_by_role("button", name="Close")).to_be_in_viewport(ratio=1)
    shot(page, "narrow")
    box.get_by_role("button", name="Close").click()
    expect(box).to_be_hidden()
    expect(page).to_have_url(f"{live}/?q=hook")


# --- the box of a model and of a group (GDE-01 to GDE-14) ---------------------------------------------------

def test_from_the_first_box(page, live_hook):
    """AC-DLG-22 (GDE-13, GDE-05): the box stays while the page is used; after "Close" nothing is highlighted."""
    page.goto(live_hook)
    library_on(page).get_by_role("link", name="Show me a model").click()
    expect(page.get_by_role("heading", name="3DBenchy", exact=True)).to_be_visible()
    box = box_on(page)
    expect(box).to_be_visible()
    expect(page.locator(".viewer")).to_have_attribute("data-state", "ready", timeout=20000)
    shot(page, "box")
    box_area = box.bounding_box()
    for needed in (page.get_by_role("button", name="Add files"), page.locator(".file-actions").first):  # not covered
        area = needed.bounding_box()
        assert (area["x"] + area["width"] <= box_area["x"] or area["x"] >= box_area["x"] + box_area["width"]
                or area["y"] + area["height"] <= box_area["y"])
    creator = page.get_by_role("button", name="Edit creator of 3DBenchy")
    expect(creator.locator("svg")).to_be_visible()
    lit = "e => getComputedStyle(e).boxShadow !== 'none'"
    places = [creator, page.get_by_role("button", name="Rename 3DBenchy"), page.locator(".category-path-button"),
              page.locator(".keywords-button"), page.get_by_role("button", name="Add files")]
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
    page.get_by_role("link", name="Delete model").click()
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


def test_once_by_itself(page, live_hook):
    """AC-DLG-20."""
    page.goto(f"{live_hook}/models/{HOOK}")
    expect(box_on(page)).to_be_visible()
    page.goto(f"{live_hook}/models/{sample.ID}")
    expect(page.get_by_role("button", name="Rename 3DBenchy")).to_be_visible()
    expect(box_on(page)).to_be_hidden()
    page.goto(f"{live_hook}/models/{HOOK}")
    expect(page.get_by_role("button", name="Rename Hook")).to_be_visible()
    expect(box_on(page)).to_be_hidden()


def test_the_box_of_a_model_from_the_footer(page, live_hook):
    """AC-DLG-21: the same model, without loading the page; Esc closes the box."""
    page.set_viewport_size({"width": 1000, "height": 420})  # the footer is below the window
    page.goto(f"{live_hook}/models/{HOOK}")
    page.keyboard.press("Escape")
    expect(box_on(page)).to_be_hidden()
    page.get_by_role("link", name="How this page works").click()
    expect(box_on(page)).to_be_visible()
    expect(page).to_have_url(f"{live_hook}/models/{HOOK}")
    page.wait_for_timeout(300)  # nothing scrolls it later
    assert page.evaluate("scrollY") == 0
    page.keyboard.press("Escape")
    expect(box_on(page)).to_be_hidden()


def test_from_the_overview(page, live_hook):
    """GDE-14."""
    page.goto(live_hook)
    library_on(page).get_by_role("button", name="Close").click()
    page.get_by_role("link", name="How this page works").click()
    library = library_on(page)
    shot(page, "library")
    library.get_by_role("link", name="Show me a model").click()
    expect(page.get_by_role("heading", name="3DBenchy", exact=True)).to_be_visible()
    expect(box_on(page)).to_be_visible()


@pytest.mark.parametrize(("address", "title", "back"), [(f"/models/{HOOK}", "Hook", "Back to the model"),
                                                        (f"/groups/{SHELF}", "Shelf", "Back to the group")])
def test_from_one_box_to_the_other_and_back(page, live_hook, address, title, back):
    """AC-DLG-23."""
    page.goto(live_hook + address)
    page.get_by_role("link", name="How this page works").click()
    if title == "Shelf":  # GDE-13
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
    expect(page).to_have_url(f"{live_hook}/")
    page.goto(live_hook + address)
    expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()
    expect(box_on(page)).to_be_hidden()  # it was left


def test_in_a_small_window(page, live_hook):
    page.set_viewport_size({"width": 420, "height": 700})
    page.goto(f"{live_hook}/models/{HOOK}")
    expect(box_on(page).get_by_role("button", name="Close")).to_be_in_viewport(ratio=1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    shot(page, "narrow")
    page.get_by_text("More information").scroll_into_view_if_needed()
    page.mouse.wheel(0, 5000)
    more, box = page.locator(".more-info"), box_on(page).bounding_box()
    page.wait_for_function("y => document.querySelector('.more-info').getBoundingClientRect().bottom <= y", arg=box["y"])
    expect(more).to_be_in_viewport()
