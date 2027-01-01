"""Editing in place in a real browser (specs/areas/editing-in-place.md)."""

import json
import shutil

import pytest
from browser import shot
from conftest import make_group, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e54"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e55"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e56"
FIRST = "Save or cancel your changes first."


@pytest.fixture
def live_wall(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Slatwall/Shelf", id=SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Hook", id=HOOK, keywords=["wall", "metal"], files=("a.stl", "b.stl"), license="CC BY 4.0")
    return serve(library), library


def label(page, field, title="Hook"):
    return page.get_by_role("button", name=f"Edit {field} of {title}")


def panel(page, field, title="Hook"):
    return page.get_by_role("dialog", name=f"Edit {field} of {title}")


def stored(library, folder="Home/Slatwall/Hook", name="3dbutler.json"):
    return json.loads((library / folder / name).read_text(encoding="utf-8"))


def cursor(locator):
    return locator.evaluate("(node) => getComputedStyle(node).cursor")


@pytest.fixture
def live_keywords(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, keywords=["gift"])
    make_model(library, "Home/Pot", keywords=["gift", "wall"])
    return serve(library), library


def keywords(library, name):
    return json.loads((library / name / "3dbutler.json").read_text(encoding="utf-8"))["keywords"]


@pytest.fixture
def live_hook(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK)
    return lambda: serve(library), library


# --- the place (INE-02, INE-14, INE-15) ---------------------------------------------------------------------

def test_the_label_opens_the_field(page, live_wall):
    """AC-DET-15, INE-05, INE-07: the page is not loaded again."""
    url, library = live_wall
    page.goto(f"{url}/models/{HOOK}?preview=b.stl")
    page.evaluate("window.samepage = true")
    shot(page, "page")
    label(page, "creator").hover()
    shot(page, "hover")
    label(page, "creator").click()
    field = panel(page, "creator").get_by_label("Creator")
    expect(field).to_be_focused()
    shot(page, "creator")
    field.fill("Maker Max")
    field.press("Enter")
    expect(panel(page, "creator")).to_have_count(0)
    expect(page.locator('dd[data-field="creator_name"]')).to_have_text("Maker Max")
    expect(label(page, "creator")).to_be_focused()
    assert page.evaluate("window.samepage") and stored(library)["creator_name"] == "Maker Max"
    expect(page.locator(".viewer-name")).to_have_text("b.stl")
    page.keyboard.press("Enter")
    expect(panel(page, "creator").get_by_label("Creator")).to_have_value("Maker Max")
    page.keyboard.press("Escape")
    expect(panel(page, "creator")).to_have_count(0)
    expect(label(page, "creator")).to_be_focused()


def test_a_link_stays_a_link(page, live_wall):
    """AC-DET-15, AC-EDT-07."""
    url, _ = live_wall
    page.goto(f"{url}/models/{HOOK}")
    link = page.get_by_role("link", name="CC BY 4.0")
    expect(link).to_have_attribute("href", "https://creativecommons.org/licenses/by/4.0/")
    assert "pen" in cursor(label(page, "license")) and cursor(link) == "pointer"
    icon = label(page, "license").locator("svg")
    page.mouse.move(5, 5)
    expect(icon).to_be_hidden()
    before = label(page, "license").bounding_box()
    for place in (link, label(page, "license")):  # INE-04: the row of the field
        page.mouse.move(5, 5)
        place.hover()
        expect(icon).to_be_visible()
        expect(label(page, "creator").locator("svg")).to_be_hidden()
    shot(page, "pen-icon")
    assert label(page, "license").bounding_box() == before
    page.context.route("https://creativecommons.org/**", lambda route: route.fulfill(body="terms"))
    with page.expect_popup():
        link.click()
    expect(page.get_by_role("dialog")).to_have_count(0)
    label(page, "license").click()
    panel(page, "license").get_by_label("License").fill("My own terms")
    panel(page, "license").get_by_role("button", name="Save").click()
    expect(page.get_by_text("My own terms")).to_be_visible()


def test_the_labels_are_equally_wide(page, live_wall):
    """INE-02: creator, license and source links; the width is that of the highlight."""
    url, _ = live_wall
    page.goto(f"{url}/models/{HOOK}")
    boxes = [label(page, field).bounding_box() for field in ("creator", "license", "source links")]
    assert len({(box["x"], box["width"]) for box in boxes}) == 1


def test_only_the_label_edits(page, live_wall):
    """INE-02, AC-DET-15: the same for every field, with a link, a text or nothing in it."""
    url, library = live_wall
    path = library / "Home/Slatwall/Hook/3dbutler.json"
    path.write_text(json.dumps(stored(library) | {"description": "Holds.", "license": "My own terms"}), encoding="utf-8")
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    page.goto(f"{url}/models/{HOOK}")
    values = [page.locator(f'dd[data-field="{name}"]') for name in ("creator_name", "license", "source_urls")]
    for value in (*values, page.locator(".description")):
        value.hover()
        assert "pen" not in cursor(value)
        value.click(position={"x": 10, "y": 8})
        expect(page.get_by_role("dialog")).to_have_count(0)
    for field in ("creator", "license", "source links", "description"):
        assert "pen" in cursor(label(page, field))
        label(page, field).click()
        expect(panel(page, field)).to_be_visible()
        page.keyboard.press("Escape")


def test_the_pen_and_its_setting(page, live_wall):
    """AC-EDT-07, INE-14, INE-15."""
    url, _ = live_wall
    page.goto(url)
    for name in ("Change category of Hook", "Edit keywords of Hook"):
        assert "pen" in cursor(page.get_by_role("button", name=name))
    assert cursor(page.locator(".model-card a").first) == "pointer"
    page.get_by_role("link", name="Settings").click()
    box = page.get_by_label("Force system cursor")
    expect(box).not_to_be_checked()
    shot(page, "settings")
    assert box.bounding_box()["y"] > page.get_by_label("Light").bounding_box()["y"] + 15  # a line of its own
    box.check()
    page.get_by_role("dialog").get_by_role("button", name="Save").click()
    expect(page.locator("html[data-system-cursor]")).to_have_count(1)
    assert cursor(page.get_by_role("button", name="Change category of Hook")) == "pointer"
    page.reload()
    assert cursor(page.get_by_role("button", name="Change category of Hook")) == "pointer"
    page.goto(f"{url}/models/{HOOK}")
    assert cursor(label(page, "license")) == "pointer"


# --- the panel (INE-32, INE-33) -----------------------------------------------------------------------------

def test_one_panel_at_a_time(page, live_wall):
    """AC-EDT-03."""
    url, _ = live_wall
    page.goto(f"{url}/models/{HOOK}")
    label(page, "license").click()
    expect(panel(page, "license")).to_be_visible()
    label(page, "creator").click()
    expect(panel(page, "creator")).to_be_visible()
    expect(page.get_by_role("dialog")).to_have_count(1)
    page.get_by_role("button", name="Change category of Hook").click()
    expect(page.get_by_role("dialog", name="Change category of Hook")).to_be_visible()
    expect(page.get_by_role("dialog")).to_have_count(1)
    page.mouse.click(600, 60)
    expect(page.get_by_role("dialog")).to_have_count(0)
    label(page, "license").click()
    expect(page.get_by_role("dialog")).to_have_count(1)
    page.mouse.click(600, 60)
    expect(page.get_by_role("dialog")).to_have_count(0)


@pytest.mark.parametrize(("address", "opener"), [("/", "Change category of Hook"), (f"/models/{HOOK}", "Change category of Hook"),
                                                 ("/categories", "Rename or move Home")])
def test_a_changed_category_is_not_lost(page, live_keywords, address, opener):
    """AC-EDT-04: on a card, on a details page and for a level."""
    url, library = live_keywords
    page.goto(url + address)
    page.get_by_role("button", name=opener).click()
    panel = page.get_by_role("dialog", name=opener)
    field, status = panel.get_by_role("combobox", name="Path"), panel.get_by_role("status")
    page.mouse.click(700, 700)  # nothing typed yet
    expect(panel).to_have_count(0)
    page.get_by_role("button", name=opener).click()
    field.fill("Workshop")
    page.mouse.click(700, 700)
    expect(status).to_have_text(FIRST)
    expect(panel.get_by_role("button", name="Save")).to_be_enabled()  # the check of the path has come back
    expect(status).to_have_text(FIRST)
    expect(field).to_have_value("Workshop")
    expect(field).to_be_focused()
    page.get_by_role("button", name=opener).click()  # not even the place itself
    expect(field).to_have_value("Workshop")
    field.fill("Workshop / Wall")
    expect(status).not_to_have_text(FIRST)
    field.press("Enter")
    expect(panel).to_have_count(0)
    page.wait_for_load_state()
    assert (library / "Workshop/Wall/Hook").is_dir()


SIGNS = """button => [button, ...button.querySelectorAll("*")].map((node) => {
    const style = getComputedStyle(node);
    return [style.outlineStyle, style.boxShadow, style.backgroundColor, style.visibility].join();
}).join("|")"""
PLACES = [("/categories", "Rename or move Home"), ("/keywords", "Rename gift"), ("/", "Change category of Hook"),
          ("/", "Edit keywords of Hook"), (f"/models/{HOOK}", "Change category of Hook"),
          (f"/models/{HOOK}", "Edit keywords of Hook"), (f"/models/{HOOK}", "Edit creator of Hook")]


@pytest.mark.parametrize(("address", "opener"), PLACES)
def test_a_place_opened_with_the_mouse_is_not_marked_afterwards(page, live_keywords, address, opener):
    """AC-EDT-10 (INE-35): it has the focus, but only the keyboard shows it."""
    page.goto(live_keywords[0] + address)
    place = page.get_by_role("button", name=opener, exact=True)
    opener = opener.replace("Edit keywords", "Keywords")  # the name of its panel
    page.mouse.move(5, 5)
    before = place.evaluate(SIGNS)
    for leave in ("Escape", "Cancel", "Escape"):
        place.click()
        expect(page.get_by_role("dialog", name=opener)).to_be_visible()
        cancel = page.get_by_role("button", name="Cancel")
        if leave == "Cancel" and cancel.count():  # the panel for keywords has none
            cancel.click()
        else:
            page.keyboard.press("Escape")
        page.mouse.move(5, 5)
        expect(page.get_by_role("dialog", name=opener)).to_have_count(0)
        expect(place).to_be_focused()
        assert place.evaluate(SIGNS) == before
    page.keyboard.press("Shift")  # from now on with the keyboard
    marked = place.evaluate(SIGNS)
    assert marked != before
    page.keyboard.press("Enter")
    expect(page.get_by_role("dialog", name=opener)).to_be_visible()
    page.keyboard.press("Escape")
    expect(place).to_be_focused()
    assert place.evaluate(SIGNS) == marked


@pytest.mark.parametrize(("address", "opener"), PLACES[:2])
def test_the_pen_of_a_row(page, live_keywords, address, opener):
    """INE-30, DEP-25: on the pages for managing categories and keywords; the table is no wider than needed."""
    page.goto(live_keywords[0] + address)
    row = page.get_by_role("row").filter(has=page.get_by_role("button", name=opener))
    pen = row.get_by_role("button", name=opener).locator("svg")
    page.locator("h1").hover()
    expect(pen).to_be_hidden()
    row.get_by_role("link").hover()
    expect(pen).to_be_visible()
    shot(page, f"pen-{address[1:]}")
    table, area = page.locator(".manage-table").bounding_box(), page.locator(".manage-page").bounding_box()
    assert table["width"] < area["width"] * 0.7


@pytest.mark.parametrize(("address", "opener"), [place for place in PLACES if "keywords" not in place[1]])
def test_a_panel_without_changes_only_closes(page, live_keywords, address, opener):
    """INE-32, INE-05: with a second click on its place, and also with Enter; nothing is saved."""
    page.goto(live_keywords[0] + address)
    sent = []
    page.on("request", lambda request: sent.append(request.url) if request.method == "POST" else None)
    place = page.get_by_role("button", name=opener, exact=True)
    panel = page.get_by_role("dialog", name=opener)
    for leave in (place.click, lambda: page.keyboard.press("Enter")):
        place.click()
        expect(panel.get_by_role("button", name="Save")).to_be_enabled()
        leave()
        expect(panel).to_have_count(0)
        expect(place).to_be_focused()
    page.wait_for_load_state("networkidle")
    assert sent == []


@pytest.mark.parametrize(("address", "last"), [("/categories", "Rename or move Shelf 39"), ("/keywords", "Rename word 39")])
def test_the_panel_of_the_last_row_is_in_view(page, tmp_path, serve, address, last):
    """DEP-25, INE-25: with its buttons, at the end of a long list."""
    library = tmp_path / "library"
    for number in range(40):
        make_model(library, f"Shelf {number:02}/Hook", keywords=[f"word {number:02}"])
    page.goto(serve(library) + address)
    page.get_by_role("button", name=last).click()
    expect(page.get_by_role("dialog", name=last)).to_be_in_viewport(ratio=0.99)  # parts of a pixel


def test_an_empty_name_of_a_keyword_is_refused(page, live_keywords):
    """KEY-06, KEY-07, INE-34: the panel also says beforehand that keywords can be merged."""
    url, library = live_keywords
    page.goto(f"{url}/keywords")
    page.get_by_role("button", name="Rename gift").click()
    panel = page.get_by_role("dialog", name="Rename gift")
    expect(panel).to_contain_text("The name of another keyword merges the two.")
    panel.get_by_label("New name").fill(" ")
    page.keyboard.press("Enter")
    expect(panel.get_by_role("status")).to_have_text("Please enter the new name of the keyword.")
    assert keywords(library, "Home/Hook") == ["gift"]


@pytest.mark.parametrize(("address", "first", "second"), [
    ("/categories", "Rename or move Home", "Rename or move Garden"), ("/keywords", "Rename gift", "Rename wall")])
def test_only_one_pen_is_shown(page, tmp_path, serve, address, first, second):
    """AC-EDT-10 (INE-35), INE-30."""
    library = tmp_path / "library"
    make_model(library, "Home/Hook", keywords=["gift"])
    make_model(library, "Garden/Pot", keywords=["wall"])
    page.goto(serve(library) + address)
    page.get_by_role("button", name=first).click()
    page.keyboard.press("Escape")
    page.get_by_role("button", name=second).hover()
    expect(page.locator(".manage-table button svg[data-icon=pencil]").filter(visible=True)).to_have_count(1)


def test_a_category_on_a_card_keeps_filter_and_scroll(page, tmp_path, serve):
    """AC-EDT-06."""
    library = tmp_path / "library"
    for number in range(24):  # enough cards to scroll
        make_model(library, f"Home/Slatwall/Hook {number:02}")
    url = serve(library)
    address = f"{url}/?cat=Home%2FSlatwall"
    page.set_viewport_size({"width": 1000, "height": 600})
    page.goto(address)
    button = page.get_by_role("button", name="Change category of Hook 15")
    button.scroll_into_view_if_needed()
    before = page.evaluate("scrollY")
    assert before > 0
    button.click()
    path = page.get_by_role("dialog", name="Change category of Hook 15").get_by_role("combobox", name="Path")
    path.fill("Garden")
    path.press("Enter")  # Playwright may scroll for a click on "Save", which moves when the hint of the panel arrives
    expect(button).to_have_text("Garden")
    expect(page.locator(".model-card")).to_have_count(24)
    expect(page).to_have_url(address)
    assert page.evaluate("scrollY") == before


def test_another_place_waits(page, live_keywords):
    """AC-EDT-04: the click opens nothing else."""
    url, _ = live_keywords
    page.goto(url)
    page.get_by_role("button", name="Change category of Pot").click()
    page.get_by_role("combobox", name="Path").fill("Workshop")
    page.get_by_role("button", name="Edit keywords of Hook").click()
    expect(page.get_by_role("dialog", name="Keywords of Hook")).to_have_count(0)
    expect(page.get_by_role("dialog", name="Change category of Pot").get_by_role("status")).to_have_text(FIRST)


# --- saving (INE-07) ----------------------------------------------------------------------------------------

def test_a_change_made_elsewhere(page, live_wall):
    """AC-LIB-13."""
    url, library = live_wall
    page.goto(f"{url}/models/{HOOK}")
    label(page, "creator").click()
    field = panel(page, "creator").get_by_label("Creator")
    field.fill("Typed")
    path = library / "Home/Slatwall/Hook/3dbutler.json"
    path.write_text(json.dumps(stored(library) | {"creator_name": "By hand"}), encoding="utf-8")
    field.press("Enter")
    expect(panel(page, "creator").get_by_role("status")).to_contain_text("Nothing was saved")
    expect(field).to_have_value("Typed")
    assert stored(library)["creator_name"] == "By hand"


def test_after_other_changes_on_the_page(page, live_wall):
    """INE-07: keywords changed on the same page are no change made elsewhere."""
    url, library = live_wall
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("button", name="Edit keywords of Hook").click()
    page.get_by_role("combobox", name="Add keywords").fill("new")
    page.keyboard.press("Enter")
    expect(page.locator(".keyword-panel .chip")).to_have_count(3)
    page.keyboard.press("Escape")
    label(page, "creator").click()
    panel(page, "creator").get_by_label("Creator").fill("Max")
    page.keyboard.press("Enter")
    expect(page.locator('dd[data-field="creator_name"]')).to_have_text("Max")
    assert stored(library)["keywords"] == ["wall", "metal", "new"]


# --- the reason if it fails (INE-34) ------------------------------------------------------------------------

def test_a_refused_keyword_stays_in_the_panel(page, live_keywords):
    """AC-EDT-09."""
    url, library = live_keywords
    page.goto(f"{url}/keywords")
    page.get_by_role("button", name="Rename gift").click()
    panel = page.get_by_role("dialog", name="Rename gift")
    field = panel.get_by_label("New name")
    field.fill("gift, wall")
    field.press("Enter")
    expect(panel.get_by_role("status")).to_have_text("A keyword cannot contain a comma.")
    expect(field).to_have_value("gift, wall")
    expect(field).to_be_focused()
    assert keywords(library, "Home/Hook") == ["gift"]
    field.fill("present")
    field.press("Enter")
    expect(page.locator(".notice")).to_have_text("Renamed “gift” to “present” in 2 models.")
    expect(page).to_have_url(f"{url}/keywords")
    assert keywords(library, "Home/Hook") == ["present"]
    page.get_by_role("button", name="Rename present").click()  # the new list can be used at once
    again = page.get_by_role("dialog", name="Rename present")
    expect(again.get_by_role("button", name="Cancel").locator("kbd")).to_have_text("Esc")
    again.get_by_label("New name").fill("wall")
    again.get_by_role("button", name="Save").click()
    expect(page.locator(".notice")).to_have_text("Renamed “present” to “wall” in 2 models.")
    assert keywords(library, "Home/Pot") == ["wall"]


def test_a_keyword_is_kept_without_an_answer(page, live_keywords):
    """INE-34: 3D Butler does not answer."""
    url, _ = live_keywords
    page.goto(f"{url}/keywords")
    page.route("**/keywords/rename", lambda route: route.abort())
    page.get_by_role("button", name="Rename gift").click()
    panel = page.get_by_role("dialog", name="Rename gift")
    panel.get_by_label("New name").fill("present")
    panel.get_by_role("button", name="Save").click()
    expect(panel.get_by_role("status")).to_have_text("The change could not be saved: 3D Butler did not answer.")
    expect(panel.get_by_label("New name")).to_have_value("present")


def test_the_panel_names_the_reason(page, live_hook):
    """INE-34: the folder was moved away; what was typed stays."""
    start, library = live_hook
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
