"""Details pages in a real browser (specs/areas/details.md): the corrections of version 1.4.7 (Q-451, Q-452, Q-455)."""

import shutil

import pytest
from conftest import make_group, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e91"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e92"
LONG = "x" * 200


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK)
    return lambda: serve(library), library


def test_keywords_change_the_time_shown(page, live):
    """AC-DET-03: without loading the page again, and "More information" stays open."""
    start, _ = live
    page.goto(f"{start()}/models/{HOOK}")
    more = page.locator(".more-info")
    more.locator("summary").click()
    expect(more).to_contain_text("2026-01-01")
    page.evaluate("window.sameDocument = true")
    page.get_by_role("button", name="Edit keywords of Hook").click()
    page.get_by_role("combobox", name="Add keywords").fill("wall")
    page.keyboard.press("Enter")
    expect(more.locator("[data-changed]")).not_to_contain_text("2026-01-01")
    expect(more.locator("[data-changed]")).to_be_visible()
    assert page.evaluate("window.sameDocument")


def test_the_panel_names_the_reason(page, live):
    """INE-34: the folder was moved away; what was typed stays."""
    start, library = live
    page.goto(f"{start()}/models/{HOOK}")
    page.get_by_role("button", name="Edit creator of Hook").click()
    panel = page.get_by_role("dialog", name="Edit creator of Hook")
    field = panel.get_by_label("Creator")
    expect(field).to_be_editable()
    shutil.move(library / "Home/Hook", library.parent / "elsewhere")
    field.fill("Ann")
    field.press("Enter")
    expect(panel.get_by_role("status")).to_contain_text("The folder “Hook” is no longer there.")
    expect(field).to_have_value("Ann")
    field.press("Escape")
    page.get_by_role("button", name="Edit license of Hook").click()
    expect(page.get_by_role("dialog").get_by_role("status")).to_contain_text("The folder “Hook” is no longer there.")


@pytest.mark.parametrize("width", [1100, 600])
def test_long_texts_wrap(page, live, width):
    """AC-DET-06: on the page of a model and of a group."""
    start, library = live
    texts = {"description": f"https://example.org/{LONG}"}
    files = ("a.stl", "b.stl")
    make_model(library, "Long", title=LONG, id="long", keywords=[LONG], creator_name=LONG, license=LONG, files=files,
               file_info={"a.stl": {"part_name": LONG}}, **texts)
    make_model(library, "Shelf/Member", title=LONG, keywords=[LONG], files=files)
    make_group(library, "Shelf", id=SHELF, title=LONG, **texts)
    url = start()
    page.set_viewport_size({"width": width, "height": 800})
    for address in ("/models/long", "/models/long?group=part", f"/groups/{SHELF}"):
        page.goto(url + address)
        expect(page.locator(".title-row .field-label")).to_be_visible()  # the scripts have run
        wide = page.evaluate("""[...document.querySelectorAll("main *")].filter((n) => n.getClientRects().length
            && n.getBoundingClientRect().right > innerWidth + 1).map((n) => `${n.tagName}.${n.className}`)""")
        assert wide == [], address
        assert page.evaluate("document.documentElement.scrollWidth") <= width, address
        right = page.locator(".title-row a").last.bounding_box()
        assert right["x"] + right["width"] <= width, address
        for text in page.locator(".details .chip, .details .description, .member h3").all():
            box = text.bounding_box()
            assert text.evaluate("(n) => n.scrollWidth <= n.clientWidth + 1 || getComputedStyle(n).display === 'inline'")
            assert box["x"] + box["width"] <= width, address


@pytest.mark.parametrize("title", ["Hook", "Wall hook + Expansion", "Hook " * 30])
def test_a_title_uses_the_room_there_is(page, live, title):
    """DET-17: a short title and its pen icon are on one line; a long one fills its lines up to the icons."""
    start, library = live
    make_model(library, "Other", title=title.strip(), id="other")
    page.set_viewport_size({"width": 1100, "height": 800})
    page.goto(f"{start()}/models/other")
    button = page.locator(".title-row .field-label")
    height = button.bounding_box()["height"]
    if len(title) < 30:
        assert height < 45, height
    else:
        assert height > 60
    icons = page.locator(".title-row > a").first.bounding_box()
    box = button.bounding_box()
    assert 0 <= icons["x"] - box["x"] - box["width"] < 20
