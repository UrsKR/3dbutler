"""Categories in a real browser (specs/areas/categories.md)."""

import re

import pytest
from browser import card, expect_category, shot
from conftest import make_group, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e54"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e55"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e56"
LOOSE = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e57"
DEEP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e58"
LONG = [f"{name} with a rather long name" for name in ("Household", "Kitchen", "Drawers", "Dividers", "Cutlery", "Forks")]
RACK = "9a1e0c6e-0000-4000-8000-000000001821"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000018f1"


@pytest.fixture
def live_study(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", keywords=["desk"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return serve(library), library


def card_titles(page):
    return sorted(page.locator(".model-card .title").all_inner_texts())


@pytest.fixture
def live_types(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", files=("clip.FCStd", "clip.stl"))
    make_model(library, "Home/Battery stand", files=("battery.3mf",))
    make_model(library, "Node Panel", files=("case.FCStd",))
    return serve(library)


def visible_titles(page):
    return sorted(page.locator(".model-card .title, .model-row .title").all_inner_texts())


@pytest.fixture
def live_drawers(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Drawers/Handle")
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Home/Battery stand")
    return serve(library)


@pytest.fixture
def live_trail(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Slatwall/Shelf", id=SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Hook", id=HOOK, keywords=["wall", "metal"], files=("a.stl", "b.stl"))
    make_model(library, "Loose", id=LOOSE)
    make_model(library, "/".join([*LONG, "Fork tray"]), id=DEEP)
    return serve(library), library


def trail(page):
    return page.get_by_role("navigation", name="Location").get_by_role("link")


def style(locator, name):
    return locator.evaluate(f"(node) => getComputedStyle(node).{name}")


@pytest.fixture
def live_kitchen(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Kitchen/Pot stand")
    return serve(library), library


@pytest.fixture
def live_rack(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=ID)
    make_model(library, "Garden/Hose clip")
    return serve(library), library


@pytest.fixture
def live_slatwall(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Slatwall/Hook", id=HOOK)
    make_group(library, "Home/Slatwall/Shelf", id=G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Shelf/Peg", keywords=["gift"])
    make_model(library, "Loose")
    make_model(library, "Garden/Hose clip")
    return serve(library), library


@pytest.fixture
def live_garden(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Garden/Hose clip")
    return serve(library), library


@pytest.fixture
def live_levels(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Drawers/Handle", id=RACK)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Lid rack")
    return serve(library), library


def open_panel(page, url):
    page.goto(f"{url}/categories")
    pen = page.get_by_role("button", name="Rename or move Home / Kitchen / Drawers")
    pen.click()
    return pen, page.get_by_role("dialog", name="Rename or move Home / Kitchen / Drawers")


def expect_moved(page, old, new):
    """DEP-26."""
    expect(page.get_by_role("status").filter(has_text="is now")).to_have_text(f"“{old}” is now “{new}”.")
    expect(page.get_by_role("button", name=f"Rename or move {new}", exact=True)).to_be_visible()


def number(page, path):
    row = page.get_by_role("row").filter(has=page.get_by_role("button", name=f"Rename or move {path}", exact=True))
    return row.get_by_role("link")


# --- the side bar (DEP-02, DEP-03) --------------------------------------------------------------------------

def test_category_navigation_filters(page, live_study):
    """DEP-02."""
    url, _ = live_study
    page.goto(url)
    page.locator("nav.categories").get_by_role("link", name="Kitchen").click()
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert card_titles(page) == ["Lid rack"]


def test_uncategorized_models(page, live_types):
    """DEP-03: the root's entry is "Uncategorized"."""
    page.goto(live_types)
    page.locator("nav.categories > ul > li > a.without").click()
    expect(page.locator("nav.categories > ul > li > a.without")).to_contain_text("Uncategorized")
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert visible_titles(page) == ["Node Panel"]


def test_uncategorized_models_within_a_level(page, live_types):
    """DEP-03: the entry within a level is "Uncategorized" too."""
    page.goto(live_types)
    page.locator("nav.categories li li > a.without").click()
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert visible_titles(page) == ["Battery stand"]


def test_tree_opens_level_by_level(page, live_drawers):
    """AC-CAT-03 (DEP-02, Q-287): Drawers appears once Kitchen is selected; each level filters what is below it."""
    page.goto(f"{live_drawers}/?view=grid")
    nav = page.get_by_role("navigation", name="Categories")
    expect(nav.get_by_role("link", name="Drawers")).to_have_count(0)
    nav.get_by_role("link", name="Kitchen 2").click()
    expect(page.locator(".model-card .title")).to_have_text(["Handle", "Lid rack"])
    nav.get_by_role("link", name="Drawers 1").click()
    expect(page.locator(".model-card .title")).to_have_text(["Handle"])
    expect(nav.get_by_role("link", name="Drawers 1")).to_have_attribute("aria-current", "page")
    expect_category(page, "Home / Kitchen / Drawers")


def test_heading_of_uncategorized_within_a_level(page, live_drawers):
    """AC-CAT-03 (DEP-03): the entry within Home / Kitchen shows only Lid rack; the path is only in the top bar."""
    page.goto(f"{live_drawers}/?view=grid&cat=Home%2FKitchen")
    kitchen = page.get_by_role("navigation", name="Categories").locator("li", has=page.get_by_role(
        "link", name="Kitchen 2", exact=True)).last  # the innermost: Home's item contains it too
    kitchen.get_by_role("link", name="Uncategorized 1").click()
    expect(page.locator(".model-card .title")).to_have_text(["Lid rack"])
    expect_category(page, "Home / Kitchen / Uncategorized")
    expect(page.locator(".result-count")).to_have_text("1 model")


def test_search_keeps_the_level(page, live_drawers):
    """DEP-02 with OVR-04: typing in the search keeps the selected level."""
    page.goto(f"{live_drawers}/?view=grid&cat=Home%2FKitchen")
    page.get_by_role("searchbox", name="Search").fill("a")
    expect(page).to_have_url(f"{live_drawers}/?q=a&cat=Home%2FKitchen&sort=title")
    expect(page.locator(".model-card .title")).to_have_text(["Handle", "Lid rack"])


# --- the trail (TRL-01 to TRL-03, TRL-10) -------------------------------------------------------------------

def test_the_way_back(page, live_trail):
    """AC-CAT-05, AC-EDT-01."""
    url, _ = live_trail
    page.goto(f"{url}/models/{CLOUD}")
    expect(trail(page)).to_have_text(["Home", "Slatwall", "Shelf"])
    shot(page, "member")
    trail(page).get_by_text("Shelf").click()
    expect(page.locator("h1")).to_have_text("Shelf")
    shot(page, "group")
    trail(page).get_by_text("Home").click()
    expect(page).to_have_url(f"{url}/?cat=Home")
    expect(page.locator(".model-card")).to_have_count(2)


@pytest.mark.parametrize("width", [1280, 760, 480])
def test_a_long_path(page, live_trail, width):
    """AC-CAT-06, TRL-03."""
    url, _ = live_trail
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


def test_highlights(page, live_trail):
    """AC-EDT-01, TRL-10, INE-04, KWO-09."""
    url, _ = live_trail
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


# --- a path while typing (DEP-13, DEP-15) -------------------------------------------------------------------

def test_details_page_describes_the_path_while_typing(page, live_kitchen):
    """AC-CAT-08 (CAT-09, CAT-13) with the panel (DEP-16, DEP-15): a refused path disables the button."""
    url, library = live_kitchen
    page.goto(f"{url}/models/{RACK}")
    page.get_by_role("button", name="Change category of Lid rack").click()
    field = page.get_by_role("combobox", name="Path")
    status = page.locator("#category-panel-status")
    move = page.get_by_role("button", name="Save", exact=True)
    expect(status).to_have_text("No change")
    field.fill("home / kitchen / Lids")
    expect(status).to_have_text("Move")
    field.fill("Home / Kitchen / Pot stand")
    expect(status).to_have_text("Model folder in path")
    expect(move).to_be_disabled()
    field.fill("Home //Lids")
    expect(status).to_have_text("Empty level")
    expect(move).to_be_disabled()
    field.fill("home / kitchen / Lids")
    expect(move).to_be_enabled()
    move.click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link")).to_have_text(["Home", "Kitchen", "Lids"])
    assert (library / "Home" / "Kitchen" / "Lids" / "Lid rack").is_dir()  # AC-CAT-08


def test_new_model_page_describes_the_path(page, live_kitchen):
    """DEP-06, DEP-13 on New model: new levels are named as new."""
    url, _ = live_kitchen
    page.goto(f"{url}/models/new")
    page.get_by_role("combobox", name="Category").fill("Garden / Tools")
    expect(page.locator("#category-status")).to_have_text("New: Garden / Tools.")
    expect(page.get_by_role("button", name="Add model")).to_be_enabled()


# --- the category of a model or group (CAT-04, DEP-14, DEP-16, DEP-19) --------------------------------------

def test_move_model(page, live_rack):
    """AC-CAT-09, AC-CAT-08."""
    url, library = live_rack
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("button", name="Change category of Lid rack").click()  # DEP-16
    page.get_by_label("Path", exact=True).fill("garden / Tools")  # DEP-06
    page.get_by_role("button", name="Save").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    expect(page.get_by_role("navigation", name="Location").get_by_role("link")).to_have_text(["Garden", "Tools"])
    assert (library / "Garden" / "Tools" / "Lid rack").is_dir()
    assert not (library / "Home").exists()
    page.goto(url)
    expect(page.locator(".categories")).not_to_contain_text("Home")


def test_the_category_opens_the_panel(page, live_trail):
    """AC-CAT-12, TRL-05: like the keywords next to it."""
    url, library = live_trail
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


def test_the_category_of_a_group(page, live_trail):
    """AC-CAT-14."""
    url, library = live_trail
    page.goto(f"{url}/groups/{SHELF}")
    page.get_by_role("button", name="Change category of Shelf").click()
    page.get_by_role("combobox", name="Path").fill("Workshop")
    page.keyboard.press("Enter")
    expect(trail(page)).to_have_text(["Workshop"])
    assert (library / "Workshop/Shelf/Cloud").is_dir()
    page.locator(".group-keywords .chip").click()
    expect(page.get_by_role("dialog")).to_have_count(0)


def test_without_a_category(page, live_trail):
    """AC-CAT-05, AC-EDT-01, INE-12."""
    url, library = live_trail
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


def test_leaving_a_group_is_a_warning(page, live_trail):
    """AC-CAT-13, TRL-11."""
    url, _ = live_trail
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


def test_details_page_moves_the_model(page, live_slatwall):
    """AC-CAT-12 (DEP-16)."""
    url, library = live_slatwall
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


def test_a_category_takes_a_member_out_of_its_group(page, live_slatwall):
    """AC-CAT-13 (DEP-16, Q-302)."""
    url, library = live_slatwall
    page.goto(f"{url}/models/{CLOUD}")
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_be_visible()
    expect(page.get_by_role("link", name="Change group")).to_have_count(1)  # MEM-08
    page.get_by_role("button", name="Change category of Cloud").click()
    field = page.get_by_role("combobox", name="Path")
    expect(field).to_have_value("Home / Slatwall")
    field.fill("Workshop")
    expect(page.locator("#category-panel-status")).to_have_text("Leave group")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link").first).to_have_text("Workshop")
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_have_count(0)
    assert (library / "Workshop" / "Cloud").is_dir()


def test_card_changes_the_category_and_stays(page, live_slatwall):
    """AC-CAT-15 (DEP-19, Q-306)."""
    url, library = live_slatwall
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


def test_category_without_javascript(browser, live_slatwall):
    """AC-EDT-08: plain text on the card, links on the page of the model."""
    url, _ = live_slatwall
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    try:
        page.goto(url)
        expect(card(page, "Hook")).to_contain_text("Home / Slatwall")
        expect(page.get_by_role("button", name=re.compile("category"))).to_have_count(0)
        page.goto(f"{url}/models/{HOOK}")
        expect(page.get_by_role("link", name="Slatwall", exact=True)).to_be_visible()
        expect(page.get_by_role("button", name=re.compile("category|^Change"))).to_have_count(0)
    finally:
        context.close()


def test_group_card_and_escape(page, live_slatwall):
    """DEP-19 (Q-307), Escape returns the focus."""
    url, _ = live_slatwall
    page.goto(f"{url}/?view=grid")
    button = card(page, "Shelf").get_by_role("button", name="Change category of Shelf")
    button.click()
    expect(page.get_by_role("dialog", name="Change category of Shelf")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(button).to_be_focused()


def room_on_the_left(button):
    """From the edge of the highlight to the text."""
    return button.evaluate("""b => { const r = document.createRange(); r.selectNodeContents(b);
        return Math.round(10 * (r.getBoundingClientRect().left - b.getBoundingClientRect().left)) / 10; }""")


def test_room_to_the_left_of_a_category(page, live_trail):
    """AC-EDT-01 (INE-04): the text itself stays in line with the title above it."""
    url, _ = live_trail
    page.goto(f"{url}/models/{HOOK}")
    button = page.get_by_role("button", name="Change category of Hook")
    room = room_on_the_left(button)
    assert room > 3
    for view, frame in (("grid", ".model-card"), ("list", "td")):
        page.goto(f"{url}/?view={view}")
        assert room_on_the_left(button) == room
        cell = page.locator(frame).filter(has=button).last
        inside, outside = button.bounding_box(), cell.bounding_box()
        assert outside["x"] < inside["x"] and inside["x"] + inside["width"] < outside["x"] + outside["width"]
        if view == "grid":
            assert abs(inside["x"] + room - cell.locator(".title").bounding_box()["x"]) < .6
        button.hover()
        shot(page, f"hover-category-{view}")


def test_a_category_in_the_side_bar_under_the_pointer(page, live_trail):
    """AC-OVR-35 (OVR-41)."""
    url, _ = live_trail
    page.goto(url)
    home = page.locator(".categories").get_by_role("link", name="Home")
    home.hover()
    assert style(home, "backgroundColor") == "rgb(255, 243, 214)"
    shot(page, "hover-side-bar")
    home.click()
    expect(home).to_have_attribute("aria-current", re.compile(".+"))
    home.hover()
    assert style(home, "backgroundColor") == "rgb(230, 238, 252)"


def test_add_category_on_hover(page, live_slatwall):
    """AC-EDT-01 (DEP-19, Q-308)."""
    url, library = live_slatwall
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


def test_list_view_and_live_search(page, live_slatwall):
    """DEP-19 in the list view and after the results are replaced by a filter."""
    url, _ = live_slatwall
    page.goto(f"{url}/?view=list")
    page.get_by_role("searchbox").fill("hose")
    row = page.locator("tr.model-row", has=page.get_by_role("link", name="Hose clip"))
    expect(page.locator("tr.model-row")).to_have_count(1)
    row.get_by_role("button", name="Change category of Hose clip").click()
    expect(page.get_by_role("combobox", name="Path")).to_have_value("Garden")


# --- levels (DEP-08, DEP-14, DEP-20, DEP-22) ----------------------------------------------------------------

def test_rename_a_level(page, live_garden):
    """AC-CAT-17, AC-CAT-24 (DEP-08, DEP-25, DEP-26): from the side bar and back to it."""
    url, library = live_garden
    page.goto(url)
    page.get_by_role("link", name="Manage categories").click()
    shot(page, "manage")
    page.get_by_role("button", name="Rename or move Home / Kitchen").click()
    expect(page.get_by_label("Path")).to_have_value("Home / Kitchen")
    shot(page, "manage-panel")
    page.get_by_label("Path").fill("Home / Cooking")
    page.get_by_role("button", name="Save").click()
    expect_moved(page, "Home / Kitchen", "Home / Cooking")
    shot(page, "manage-done")
    number(page, "Home / Cooking").click()
    expect_category(page, "Home / Cooking")
    categories = page.locator("nav.categories")
    expect(categories).to_contain_text("Cooking")
    expect(categories).not_to_contain_text("Kitchen")
    assert (library / "Home" / "Cooking" / "Lid rack").is_dir()


def test_refused_name_of_a_level(page, live_garden):
    """AC-CAT-20, AC-CAT-21."""
    url, library = live_garden
    page.goto(url + "/categories")
    page.get_by_role("button", name="Rename or move Home", exact=True).click()
    make_model(library, "Garden/Kitchen/Rake")  # DEP-22: a merge is refused on a name clash
    page.get_by_label("Path").fill("garden")
    expect(page.locator(".category-panel .panel-status")).to_have_text("Name clash: Kitchen")
    expect(page.get_by_role("button", name="Save")).to_be_disabled()
    assert (library / "Home").is_dir()


def test_rename_with_enter(page, live_levels):
    """AC-CAT-17: the panel holds the whole path; Enter saves; the page shows the level at its new place."""
    url, library = live_levels
    _pen, panel = open_panel(page, url)
    field = panel.get_by_role("combobox", name="Path")
    expect(field).to_have_value("Home / Kitchen / Drawers")
    expect(field).to_be_focused()
    expect(panel.get_by_role("status")).to_have_text("No change")  # AC-CAT-17
    field.fill("Home / Kitchen / Drawer parts")
    expect(panel.get_by_role("status")).to_have_text("Rename")
    field.press("Enter")
    expect_moved(page, "Home / Kitchen / Drawers", "Home / Kitchen / Drawer parts")
    expect(number(page, "Home / Kitchen / Drawer parts")).to_have_text("2 models")
    assert (library / "Home" / "Kitchen" / "Drawer parts" / "Handle").is_dir()


def test_status_and_refusal_before_saving(page, live_levels):
    """AC-CAT-17: the operation in a word; a refused path in red, "Save" and Enter disabled."""
    url, library = live_levels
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
    expect_moved(page, "Home / Kitchen / Drawers", "Home / Drawers")
    assert (library / "Home" / "Drawers" / "Handle").is_dir()
    assert not (library / "Home" / "Kitchen" / "Drawers").exists()


def test_escape_cancel_and_click_outside(page, live_levels):
    """AC-CAT-17, DEP-14: closed without saving; Escape and Cancel return the focus to the pen icon."""
    url, library = live_levels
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
    page.locator("h1").click(position={"x": 2, "y": 2})
    expect(panel).to_have_count(0)
    assert (library / "Home" / "Kitchen" / "Drawers").is_dir()


def test_insert_a_level(page, live_levels):
    """AC-CAT-19 (DEP-20): a path below the level's own inserts a level; the page shows it."""
    url, library = live_levels
    _pen, panel = open_panel(page, url)
    field = panel.get_by_role("combobox", name="Path")
    field.fill("Home / Kitchen / Drawers / Inner")
    expect(panel.get_by_role("status")).to_have_text("Move")
    field.press("Enter")
    expect_moved(page, "Home / Kitchen / Drawers", "Home / Kitchen / Drawers / Inner")
    assert [p.name for p in (library / "Home" / "Kitchen" / "Drawers").iterdir()] == ["Inner"]
    assert (library / "Home" / "Kitchen" / "Drawers" / "Inner" / "Handle").is_dir()


def test_merge_a_level_back(page, live_levels):
    """AC-CAT-20 (DEP-22): the reverse of inserting a level."""
    url, library = live_levels
    _pen, panel = open_panel(page, url)
    field = panel.get_by_role("combobox", name="Path")
    field.fill("Home / Kitchen / Drawers / Inner")
    field.press("Enter")
    expect_moved(page, "Home / Kitchen / Drawers", "Home / Kitchen / Drawers / Inner")
    page.get_by_role("button", name="Rename or move Home / Kitchen / Drawers / Inner").click()
    field = page.get_by_role("combobox", name="Path")
    field.fill("Home / Kitchen / Drawers")
    expect(page.locator("#category-panel-status")).to_have_text("Merge")
    field.press("Enter")
    expect_moved(page, "Home / Kitchen / Drawers / Inner", "Home / Kitchen / Drawers")
    expect(page.get_by_role("button", name="Inner")).to_have_count(0)
    assert sorted(p.name for p in (library / "Home" / "Kitchen" / "Drawers").iterdir()) == ["Handle", "Knob"]


# --- the Categories page (DEP-23 to DEP-26) -----------------------------------------------------------------

def test_the_tree_on_the_categories_page(page, live_levels):
    """AC-CAT-23, DEP-24, DEP-25: deeper levels are indented; also with the keyboard."""
    url, _ = live_levels
    page.goto(f"{url}/categories")
    names = [page.get_by_role("button", name=f"Rename or move {path}", exact=True)
             for path in ("Home", "Home / Kitchen", "Home / Kitchen / Drawers")]
    starts = [name.bounding_box()["x"] for name in names]
    assert starts[0] + 10 < starts[1] < starts[2] - 10
    names[1].focus()
    page.keyboard.press("Enter")
    expect(page.get_by_role("dialog", name="Rename or move Home / Kitchen")).to_be_visible()


def test_a_refused_path_on_the_categories_page(page, live_levels):
    """AC-CAT-25 (DEP-25): in red, and nothing can be saved; also in the last row of a small window."""
    url, library = live_levels
    make_model(library, "Zoo/Kitchen/Lion")
    page.set_viewport_size({"width": 640, "height": 480})
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    page.goto(f"{url}/categories")
    page.get_by_role("button", name="Rename or move Zoo", exact=True).click()
    panel = page.get_by_role("dialog", name="Rename or move Zoo")
    panel.get_by_role("combobox", name="Path").fill("Home")
    expect(panel.get_by_role("status")).to_have_text("Name clash: Kitchen")
    expect(panel.get_by_role("status")).to_have_class("panel-status path-error")
    expect(panel.get_by_role("button", name="Save")).to_be_disabled()
    expect(panel).to_be_in_viewport(ratio=1)
    shot(page, "manage-refused")


def test_the_pens_in_the_side_bar(page, live_slatwall):
    """AC-OVR-34 (OVR-40): next to their headings, which keep their names, and in the same place."""
    url, _ = live_slatwall
    page.goto(url)
    shot(page, "side-bar")
    places = []
    for name in ("Categories", "Keywords"):
        heading = page.locator(".sidebar").get_by_role("heading", name=name, exact=True).bounding_box()
        pen = page.get_by_role("link", name=f"Manage {name.lower()}").bounding_box()
        assert abs(heading["y"] + heading["height"] / 2 - pen["y"] - pen["height"] / 2) < 2
        places.append(pen["x"] - heading["x"] - heading["width"])
    assert places[0] == pytest.approx(places[1], abs=1) and 0 <= places[0] < 12
