"""The overview in a real browser (specs/areas/overview.md)."""

import re
from itertools import pairwise

import pytest
from browser import card, shot
from conftest import make_group, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

TRAY = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
BASELINE = """icon => {
    const probe = document.createElement('span');
    probe.style.cssText = 'display:inline-block;width:0;height:0;vertical-align:baseline';
    icon.parentElement.insertBefore(probe, icon);
    const baseline = probe.getBoundingClientRect().top;
    probe.remove();
    return {baseline, bottom: icon.getBoundingClientRect().bottom};
}"""


@pytest.fixture
def live(tmp_path, serve):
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
def live_clips(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", files=("clip.FCStd", "clip.stl"), keywords=["desk"])
    make_model(library, "Home/Paper Clip", files=("paper.3mf",), keywords=["desk"])
    make_model(library, "Home/Battery stand", files=("battery.3mf",), keywords=["desk"])
    make_model(library, "Garden Clip", files=("garden.stl",))
    return serve(library)


def type_search(page, text):
    page.get_by_role("searchbox").press_sequentially(text)
    expect(page).to_have_url(re.compile(r"q=" + text))


@pytest.fixture
def live_own(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Desk Tray", id=TRAY, creator_name="Own creation")
    make_model(library, "Home/Hook", creator_name="Maker Max")
    make_model(library, "Home/Clip")
    return serve(library)


@pytest.fixture
def live_gifts(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", keywords=["gift"], created_at="2023-01-01T00:00:00+00:00")
    make_model(library, "Home/Pot", keywords=["gift", "wall"], created_at="2025-01-01T00:00:00+00:00")
    return serve(library), library


def titles(page):
    return page.locator(".model-card .title")


# --- the entries (OVR-01, OVR-02, OVR-12) -------------------------------------------------------------------

def test_overview_shows_all_models(page, live):
    url, _ = live
    page.goto(url)
    assert card_titles(page) == ["Cable Clip", "Lid rack", "Node Panel"]


# --- grid and list (OVR-07) ---------------------------------------------------------------------------------

def test_list_view_keeps_search_and_survives_reload(page, live_types):
    """OVR-07 AC-OVR-02."""
    page.goto(live_types)
    page.get_by_role("searchbox").press_sequentially("clip")
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    page.get_by_role("link", name="List").click()
    page.wait_for_selector(".model-row")
    assert visible_titles(page) == ["Cable Clip"]
    assert page.get_by_role("searchbox").input_value() == "clip"
    page.goto(live_types)
    page.wait_for_selector(".model-row")
    assert page.locator(".model-card").count() == 0


def test_list_thumbnail_opens_the_model(page, live_types):
    """OVR-07: in the list view, clicking the small thumbnail opens the model's page."""
    page.goto(f"{live_types}/?view=list")
    row = page.locator(".model-row", has_text="Battery stand")
    row.locator("img.thumbnail").click()
    expect(page.get_by_role("heading", name="Battery stand", level=1)).to_be_visible()
    assert "/models/" in page.url


# --- the search (OVR-04) ------------------------------------------------------------------------------------

def test_search_updates_while_typing(page, live):
    """OVR-04 AC-OVR-05: no Enter, no button."""
    url, _ = live
    page.goto(url)
    page.get_by_role("searchbox").press_sequentially("clip")
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert card_titles(page) == ["Cable Clip"]


def test_category_keeps_typed_search(page, live_clips):
    """AC-2a."""
    page.goto(live_clips)
    type_search(page, "clip")
    page.locator("nav.categories").get_by_role("link", name=re.compile(r"^Home")).click()
    expect(page.locator(".model-card")).to_have_count(2)
    assert visible_titles(page) == ["Cable Clip", "Paper Clip"]
    expect(page.get_by_role("searchbox")).to_have_value("clip")


def test_keyword_keeps_typed_search(page, live_clips):
    page.goto(live_clips)
    type_search(page, "paper")
    page.locator("nav.keyword-filter").get_by_role("link", name=re.compile(r"^desk")).click()
    expect(page.locator(".model-card")).to_have_count(1)
    expect(page.get_by_role("searchbox")).to_have_value("paper")


def test_file_type_keeps_typed_search(page, live_clips):
    page.goto(live_clips)
    type_search(page, "clip")
    page.locator("nav.filetype-filter").get_by_role("link", name=re.compile(r"^STL")).click()
    expect(page.locator(".model-card")).to_have_count(2)
    assert visible_titles(page) == ["Cable Clip", "Garden Clip"]
    expect(page.get_by_role("searchbox")).to_have_value("clip")


def test_cleared_search_is_not_restored(page, live_clips):
    """Clearing the field and then filtering shows all models of the category."""
    page.goto(live_clips + "/?q=clip")
    page.get_by_role("searchbox").fill("")
    page.locator("nav.categories").get_by_role("link", name=re.compile(r"^Home")).click()
    expect(page.locator(".model-card")).to_have_count(3)
    expect(page.get_by_role("searchbox")).to_have_value("")


# --- file types (OVR-08) ------------------------------------------------------------------------------------

def test_file_type_filter(page, live_types):
    """OVR-08."""
    page.goto(live_types)
    page.locator("nav.filetype-filter").get_by_role("link", name="FCStd").click()
    page.wait_for_function("document.querySelectorAll('.model-card').length === 2")
    assert visible_titles(page) == ["Cable Clip", "Node Panel"]


# --- own creations (OWN-04, OWN-05) -------------------------------------------------------------------------

def test_filter_and_icon(page, live_own):
    """AC-OVR-03: the filter shows only the own creation; its card shows the icon, visible and named."""
    page.goto(f"{live_own}/?view=grid")
    expect(page.locator(".model-card")).to_have_count(3)
    page.locator(".own-filter").get_by_role("link", name="Own creations").click()
    expect(page.locator(".model-card")).to_have_count(1)
    card = page.locator(".model-card")
    expect(card).to_contain_text("Desk Tray")
    icon = card.get_by_role("img", name="Own creation")
    expect(icon).to_be_visible()
    box = icon.bounding_box()
    assert 10 <= box["width"] <= 24 and 10 <= box["height"] <= 24  # a small icon


@pytest.mark.parametrize("view", ["grid", "list"])
def test_icon_stays_above_the_baseline(page, live_own, view):
    """OWN-05: the icon does not reach below the letters' baseline."""
    page.goto(f"{live_own}/?view={view}")
    found = page.locator(f'[data-model-id="{TRAY}"] .own-icon').evaluate(BASELINE)
    assert found["bottom"] <= found["baseline"] + 0.5


# --- search, filters and sorting together (OVR-21 to OVR-24) ------------------------------------------------

def test_filters_keep_the_sorting(page, live_gifts):
    """AC-OVR-08."""
    url, _ = live_gifts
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
    expect(page).to_have_url(re.compile("cat=Home"))
    expect(page.get_by_label("Sort")).to_have_value("title")


def test_the_new_models_stay_selected(page, live_gifts):
    """AC-OVR-18."""
    url, library = live_gifts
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


def test_back_shows_the_overview_as_it_was(page, live_gifts):
    """AC-OVR-15: also after a second search, and within the overview."""
    url, _ = live_gifts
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


# --- the way back to the results (OVR-27 to OVR-33) ---------------------------------------------------------

HOOK = "9a1e0c6e-0000-4000-8000-000000002681"
SHELF = "9a1e0c6e-0000-4000-8000-000000002682"
PEG = "9a1e0c6e-0000-4000-8000-000000002683"
LONG_KEYWORD = "a rather long keyword " * 3 + "has 80 letters"


@pytest.fixture
def live_results(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Hook", id=HOOK, keywords=["wall", LONG_KEYWORD], creator_name="Own creation")
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Peg", id=PEG, creator_name="Own creation")
    make_model(library, "wall/Lid")
    return serve(library)


def trail(page):
    return page.get_by_role("navigation", name="Location").get_by_role("link")


def open_card(page, title):
    card(page, title).get_by_role("link", name=title).first.click()
    expect(page.locator("h1")).to_have_text(title)


def open_member(page, title):
    page.locator("main").get_by_role("link", name=title, exact=True).first.click()
    expect(page.locator("h1")).to_have_text(title)


def test_the_way_back_to_a_filter(page, live_results):
    """AC-OVR-21 (OVR-27)."""
    page.goto(f"{live_results}/?own=1")
    page.get_by_label("Sort").select_option("added")
    expect(page).to_have_url(re.compile("sort=added"))
    open_card(page, "Hook")
    expect(trail(page)).to_have_text(["Own creations"])
    expect(page.locator(".category-path")).to_have_text("Home / Kitchen")
    trail(page).click()
    expect(page).to_have_url(f"{live_results}/?own=1&sort=added")
    expect(page.locator(".model-card")).to_have_count(2)
    expect(page.get_by_label("Sort")).to_have_value("added")


def test_the_way_back_keeps_everything(page, live_results):
    """AC-OVR-21 (OVR-27): search, filters, category and view."""
    page.goto(f"{live_results}/?cat=Home&kw=wall&ft=stl&own=1&view=list")
    page.get_by_role("searchbox").fill("hook")
    expect(page).to_have_url(re.compile("q=hook"))
    page.get_by_role("link", name="Hook", exact=True).first.click()
    trail(page).click()
    expect(page.get_by_role("searchbox")).to_have_value("hook")
    assert {part for part in page.url.split("?")[1].split("&")} == {"q=hook", "cat=Home", "kw=wall", "ft=stl", "own=1"}
    expect(page.locator(".model-row")).to_have_count(1)


def test_several_filters_in_the_trail(page, live_results):
    """AC-OVR-22 (OVR-28, OVR-33): also when the model is opened before the results of the search are there."""
    page.goto(f"{live_results}/?cat=Home&kw=WALL&own=1")
    page.get_by_role("searchbox").fill("hook")
    open_card(page, "Hook")
    expect(trail(page)).to_have_text(["hook + 2 more"])
    expect(trail(page).locator("svg")).to_have_attribute("data-icon", "search")
    expect(trail(page)).to_have_attribute(
        "title", "Search: hook\nKeyword: wall\nCreator: Own creations\nCategory: Home")
    expect(trail(page)).to_have_accessible_name("Search: hook + 2 more")
    shot(page, "trail-several")


@pytest.mark.parametrize("query", ["", "?cat=Home", "?cat=Home&direct=1", "?q=%20&sort=added"])
def test_only_a_category_is_no_filter(page, live_results, query):
    """AC-OVR-23 (OVR-29); the filter from before is forgotten (OVR-30)."""
    page.goto(f"{live_results}/?own=1")
    page.goto(f"{live_results}/{query}")
    page.goto(f"{live_results}/models/{HOOK}")
    expect(trail(page)).to_have_text(["Home", "Kitchen"])


def test_the_entry_stays_from_page_to_page(page, live_results):
    """AC-OVR-24 (OVR-27, OVR-30)."""
    page.goto(f"{live_results}/?own=1")
    open_card(page, "Shelf")
    expect(trail(page)).to_have_text(["Own creations"])
    open_member(page, "Peg")
    expect(trail(page)).to_have_text(["Own creations", "Shelf"])
    page.get_by_role("button", name="Rename Peg").click()
    page.get_by_role("textbox", name="Title").fill("Round peg")
    page.keyboard.press("Enter")
    page.get_by_role("button", name="Rename and save").click()
    expect(page.locator("main h1")).to_have_text("Round peg")
    expect(trail(page)).to_have_text(["Own creations", "Shelf"])
    shot(page, "trail-member")
    page.locator(".topbar").get_by_role("link", name="Overview").click()
    open_card(page, "Shelf")
    open_member(page, "Round peg")
    expect(trail(page)).to_have_text(["Home", "Shelf"])


def test_the_browser_goes_back_to_a_filter(page, live_results):
    """OVR-30: the overview seen last counts, also after "Back" of the browser."""
    page.goto(f"{live_results}/?own=1")
    page.goto(live_results)
    page.go_back()
    open_card(page, "Hook")
    expect(trail(page)).to_have_text(["Own creations"])


def test_a_page_kept_by_the_browser_counts_again(page, live_results):
    """OVR-30: "Back" can show the overview without loading it; the browser then only sends "pageshow"."""
    page.goto(f"{live_results}/?own=1")
    page.evaluate("() => { sessionStorage.clear(); window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true})) }")
    open_card(page, "Hook")
    expect(trail(page)).to_have_text(["Own creations"])


def test_every_tab_has_its_own_way_back(page, live_results):
    """AC-OVR-25 (OVR-30)."""
    other = page.context.new_page()
    page.goto(f"{live_results}/?own=1")
    other.goto(live_results)
    open_card(page, "Hook")
    open_card(other, "Hook")
    expect(trail(page)).to_have_text(["Own creations"])
    expect(trail(other)).to_have_text(["Home", "Kitchen"])


@pytest.mark.parametrize("view", ["grid", "list"])
def test_the_model_open_last_is_in_view(page, tmp_path, serve, view):
    """AC-OVR-26 (OVR-31): only on the way back, not whenever the overview is opened."""
    library = tmp_path / "library"
    for number in range(200):
        make_model(library, f"Model {number:03}", keywords=["wall"])
    url = serve(library)
    page.goto(f"{url}/?kw=wall&view={view}")
    last = page.locator("[data-model-id]").last
    last.get_by_role("link", name="Model 199").first.click()
    trail(page).click()
    expect(page).to_have_url(f"{url}/?kw=wall")
    expect(last).to_be_in_viewport()
    page.goto(url)
    expect(page.locator("[data-model-id]").first).to_be_in_viewport()
    expect(last).not_to_be_in_viewport()


def test_the_group_of_the_member_open_last_is_in_view(page, tmp_path, serve):
    """OVR-31: the overview shows the group, not the member."""
    library = tmp_path / "library"
    for number in range(100):
        make_model(library, f"Model {number:03}", keywords=["wall"])
    make_group(library, "Shelf", id=SHELF)
    make_model(library, "Shelf/Peg", id=PEG, keywords=["wall"])
    page.goto(f"{serve(library)}/?kw=wall")
    open_card(page, "Shelf")
    open_member(page, "Peg")
    trail(page).first.click()
    expect(card(page, "Shelf")).to_be_in_viewport()


@pytest.mark.parametrize("width", [1280, 760, 480])
def test_a_long_keyword_in_the_trail(page, live_results, width):
    """AC-OVR-27 (OVR-32)."""
    assert len(LONG_KEYWORD) == 80
    page.set_viewport_size({"width": width, "height": 700})
    page.goto(live_results)
    height = page.locator(".topbar").bounding_box()["height"]
    page.goto(f"{live_results}/?own=1&kw={LONG_KEYWORD}")
    page.goto(f"{live_results}/models/{HOOK}")
    expect(trail(page)).to_have_text([f"{LONG_KEYWORD} + 1 more"])
    shot(page, f"trail-long-{width}")
    assert page.locator(".topbar").bounding_box()["height"] <= height + 1
    entry, actions = trail(page).bounding_box(), page.locator(".topbar .actions").bounding_box()
    assert entry["width"] > 10 and entry["x"] + entry["width"] <= actions["x"]
    assert actions["x"] + actions["width"] <= width
    page.get_by_role("button", name="Quit 3D Butler").click(trial=True)
    more = trail(page).locator(".more").bounding_box()  # only the name is shortened
    assert more["x"] + more["width"] <= entry["x"] + entry["width"] + 1
    trail(page).hover()
    assert "underline" in trail(page).evaluate("node => getComputedStyle(node).textDecorationLine")


@pytest.mark.parametrize("query", ["q=hook", "kw=wall", "own=1&ft=stl", "ft=stl"])
def test_the_trail_keeps_its_line(page, live_results, query):
    """OVR-32: chips, tags and icons do not lift the text; it is on the line of a pure category path."""
    def lines():
        page.goto(f"{live_results}/models/{PEG}")
        return page.locator(".trail li:first-child a > .name, .trail li:first-child a:not(.results), .trail [data-group] a").evaluate_all(
            """nodes => nodes.map((node) => {
                const probe = document.createElement('span');
                probe.style.cssText = 'display:inline-block;width:0;height:0;vertical-align:baseline';
                node.prepend(probe);
                const line = probe.getBoundingClientRect().bottom;
                probe.remove();
                return line;
            })""")
    pure = lines()
    page.goto(f"{live_results}/?{query}")
    found = lines()
    assert len(pure) == len(found) == 2 and max(pure + found) - min(pure + found) <= .5, (pure, found)


@pytest.mark.parametrize(("query", "name", "spoken", "icon", "look"), [
    ("q=hook", "hook", "Search: hook", "search", None),
    ("kw=Wall", "wall", "Keyword: wall", None, "chip"),
    ("own=1", "Own creations", "Creator: Own creations", "hammer", None),
    ("ft=stl", "STL", "File type: STL", None, "type"),
    ("adopted=last", "New models", "Rescan: New models", "refresh-cw", None),
])
def test_the_trail_shows_the_kind(page, live_results, query, name, spoken, icon, look):
    """AC-OVR-28 (OVR-28)."""
    page.goto(f"{live_results}/?{query}")
    page.goto(f"{live_results}/models/{HOOK}")
    entry = trail(page)
    expect(entry).to_have_text([name])
    expect(entry).to_have_accessible_name(spoken)
    expect(entry).to_have_attribute("title", spoken)
    expect(entry.locator("svg")).to_have_count(1 if icon else 0)
    if icon:
        expect(entry.locator("svg")).to_have_attribute("data-icon", icon)
    looks = entry.locator("span").first.evaluate(
        "node => { const s = getComputedStyle(node); return [s.backgroundColor, s.borderTopStyle] }")
    assert (looks[0] != "rgba(0, 0, 0, 0)", looks[1] == "solid") == (look == "chip", look == "type")
    shot(page, f"trail-{query.split('=')[0]}")


@pytest.mark.parametrize("query", ["q=hook&own=1", "kw=wall", "own=1", "ft=stl"])
def test_nothing_sticks_out_of_the_entry(page, live_results, query):
    """OVR-32: WebKit, the engine of the window on macOS, cuts off what is higher than the entry."""
    page.goto(f"{live_results}/?{query}")
    page.goto(f"{live_results}/models/{HOOK}")
    entry = trail(page).bounding_box()
    parts = [part.bounding_box() for part in trail(page).locator("> *").all()]
    assert parts and all(part["y"] >= entry["y"] - .5 and part["y"] + part["height"] <= entry["y"] + entry["height"] + .5
                         for part in parts), (entry, parts)


def test_a_category_named_like_a_keyword(page, live_results):
    """AC-OVR-28 (OVR-28): a pure category path has neither chip nor icon."""
    page.goto(f"{live_results}/?cat=wall")
    open_card(page, "Lid")
    expect(trail(page)).to_have_text(["wall"])
    expect(trail(page).locator("svg, .chip, .type")).to_have_count(0)


def test_the_trail_without_javascript(browser, live_results):
    """OVR-32."""
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    page.goto(f"{live_results}/?own=1")
    page.goto(f"{live_results}/models/{HOOK}")
    expect(trail(page)).to_have_text(["Home", "Kitchen"])
    context.close()


# --- the filter in the top bar of the overview (OVR-34 to OVR-38) -------------------------------------------

def place(page):
    """The entries after "Overview": links, and last what is shown now."""
    return page.get_by_role("navigation", name="Location").locator("li > *")


def main_link(page):
    return page.get_by_role("navigation", name="Main").get_by_role("link", name="Overview")


LOOK = """entry => [...entry.querySelectorAll("*")].filter((e) => !e.closest(".visually-hidden") && !e.closest("svg"))
    .map((e) => [e.className, e.textContent])
    .concat([...entry.querySelectorAll("svg")].map((e) => ["icon", e.dataset.icon]))"""


@pytest.mark.parametrize(("query", "text", "spoken"), [
    ("q=hook", "hook", "Search: hook"),
    ("kw=WALL", "wall", "Keyword: wall"),
    ("own=1", "Own creations", "Creator: Own creations"),
    ("ft=stl", "STL", "File type: STL"),
    ("adopted=last", "New models", "Rescan: New models"),
    ("q=hook&kw=wall&own=1&cat=Home", "hook + 2 more", "Search: hook + 2 more"),
])
def test_the_top_bar_reads_as_on_a_model(page, live_results, query, text, spoken):
    """AC-1 of SPEC-070 (OVR-34, OVR-36): the same words, icon, chip or tag, and tooltip, but no link."""
    page.goto(live_results)
    height = page.locator(".topbar").bounding_box()["height"]
    page.goto(f"{live_results}/?{query}")
    assert page.locator(".topbar").bounding_box()["height"] == height
    shot(page, f"overview-bar-{query.split('=')[0]}-{len(query)}")
    entry = place(page)
    expect(entry).to_have_count(1)
    expect(entry).to_have_attribute("aria-current", "page")
    expect(entry).to_have_text(spoken)  # with the kind, which only screen readers get
    expect(trail(page)).to_have_count(0)
    expect(main_link(page)).not_to_have_attribute("aria-current", "page")
    here = entry.evaluate(LOOK), entry.get_attribute("title")
    left = entry.bounding_box()["x"]
    page.goto(f"{live_results}/models/{HOOK}")
    expect(trail(page)).to_have_text([text])
    assert here == (trail(page).evaluate(LOOK), trail(page).get_attribute("title"))
    assert abs(left - trail(page).bounding_box()["x"]) < 8  # "Overview" is bold only where it is the present page


def test_the_top_bar_follows_the_search(page, live_results):
    """AC-2 of SPEC-070 (OVR-34, OVR-37)."""
    page.goto(f"{live_results}/?kw=wall")
    expect(place(page).locator(".chip")).to_have_text("wall")
    page.get_by_role("searchbox").press_sequentially("hook")
    expect(place(page)).to_have_text(["Search: hook + 1 more"])
    expect(place(page).locator("svg")).to_have_attribute("data-icon", "search")
    expect(place(page).locator(".chip")).to_have_count(0)
    page.get_by_role("searchbox").fill("")
    expect(place(page)).to_have_text(["Keyword: wall"])
    expect(place(page).locator(".chip")).to_have_text("wall")


def test_a_search_takes_the_place_of_the_category(page, live_results):
    """OVR-34, OVR-35, OVR-37: and the category comes back; with nothing selected, only "Overview" is left."""
    page.goto(f"{live_results}/?cat=Home/Kitchen")
    page.get_by_role("searchbox").fill("hook")
    expect(place(page)).to_have_text(["Search: hook"])
    page.get_by_role("searchbox").fill(" ")
    expect(place(page)).to_have_text(["Home", "Kitchen"])
    page.goto(live_results)
    location = page.locator("nav.trail")
    expect(location).to_be_hidden()
    expect(main_link(page)).to_have_attribute("aria-current", "page")
    page.get_by_role("searchbox").fill("hook")
    expect(place(page)).to_have_text(["Search: hook"])
    expect(main_link(page)).not_to_have_attribute("aria-current", "page")
    page.get_by_role("searchbox").fill("")
    expect(location).to_be_hidden()
    expect(main_link(page)).to_have_attribute("aria-current", "page")


def test_a_category_in_the_top_bar_of_the_overview(page, live_results):
    """AC-3 of SPEC-070 (OVR-35, OVR-36); the sorting stays, as in the side bar (OVR-21)."""
    page.goto(f"{live_results}/?cat=Home/Kitchen")
    expect(place(page)).to_have_text(["Home", "Kitchen"])
    expect(trail(page)).to_have_text(["Home"])
    shot(page, "overview-bar-category")
    page.get_by_label("Sort").select_option("added")
    expect(page).to_have_url(re.compile("sort=added"))
    trail(page).click()
    expect(page).to_have_url(f"{live_results}/?cat=Home&sort=added")
    expect(place(page)).to_have_text(["Home"])


def test_overview_in_the_top_bar_takes_everything_back(page, live_results):
    """AC-4 of SPEC-070 (OVR-35, OVR-36)."""
    page.goto(f"{live_results}/?q=hook&kw=wall")
    expect(page.locator(".model-card")).to_have_count(1)
    main_link(page).click()
    expect(page).to_have_url(f"{live_results}/")
    expect(page.locator(".model-card")).to_have_count(3)
    expect(place(page)).to_have_count(0)


@pytest.mark.parametrize("width", [1280, 760, 480])
@pytest.mark.parametrize("query", [f"own=1&kw={LONG_KEYWORD}", f"cat=Home/{LONG_KEYWORD}"])
def test_a_long_entry_in_the_top_bar_of_the_overview(page, live_results, width, query):
    """AC-5 of SPEC-070 (OVR-38)."""
    page.set_viewport_size({"width": width, "height": 700})
    page.goto(live_results)
    height = page.locator(".topbar").bounding_box()["height"]
    page.goto(f"{live_results}/?{query}")
    shot(page, f"overview-bar-long-{width}-{query[:3]}")
    assert page.locator(".topbar").bounding_box()["height"] <= height + 1
    entry, actions = place(page).last.bounding_box(), page.locator(".topbar .actions").bounding_box()
    assert entry["width"] > 10 and entry["x"] + entry["width"] <= actions["x"]
    assert actions["x"] + actions["width"] <= width
    page.locator(".topbar").get_by_text("Add", exact=True).click()
    expect(page.get_by_role("link", name="Add model")).to_be_visible()
    page.get_by_role("button", name="Quit 3D Butler").click(trial=True)


@pytest.mark.parametrize(("width", "shown"), [(1280, 6), (760, 6), (640, 1), (480, 1)])
def test_a_deep_category_in_the_top_bar_of_the_overview(page, live_results, width, shown):
    """OVR-38: nothing overlaps, also in the smallest window, 640 wide with "Open in browser"; there, the last level is enough."""
    page.set_viewport_size({"width": width, "height": 700})
    page.goto(f"{live_results}/?cat=Household/Kitchen/Drawers/Dividers/Cutlery/Dessert spoons")
    if width >= 640:
        page.locator(".open-in-browser").evaluate("link => link.hidden = false")
    shot(page, f"overview-bar-deep-{width}")
    entries = [entry for entry in place(page).all() if entry.is_visible()]
    assert len(entries) == shown
    boxes = [page.locator(".topbar .site").bounding_box(), *(e.bounding_box() for e in entries),
             page.locator(".topbar .actions").bounding_box()]
    assert all(a["x"] + a["width"] <= b["x"] for a, b in pairwise(boxes)), boxes
    expect(place(page).last).to_have_text("Dessert spoons")


def test_the_top_bar_does_not_show_the_category_first(page, live_results):
    """OVR-34: the entry is drawn with the bar, not only when the other scripts have run."""
    page.route("**/overview.js*", lambda route: route.abort())
    page.goto(f"{live_results}/?q=hook&cat=Home")
    expect(place(page)).to_have_text(["Search: hook"])


def test_the_top_bar_after_going_back_in_the_browser(page, live_results):
    """OVR-37, OVR-22."""
    page.goto(f"{live_results}/?own=1")
    page.get_by_role("searchbox").fill("hook")
    expect(page).to_have_url(re.compile("q=hook"))
    open_card(page, "Hook")
    page.go_back()
    expect(page.get_by_role("searchbox")).to_have_value("hook")
    expect(place(page)).to_have_text(["Search: hook + 1 more"])


def test_the_top_bar_of_the_overview_without_javascript(browser, live_results):
    """OVR-38 (TRL-08): the category, as on a details page (OVR-32)."""
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    page.goto(f"{live_results}/?cat=Home/Kitchen")
    expect(place(page)).to_have_text(["Home", "Kitchen"])
    context.close()
