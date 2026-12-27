"""The overview in a real browser (specs/areas/overview.md)."""

import re

import pytest
from conftest import make_model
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
    expect(page.locator(".result-count")).to_contain_text("in Home")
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
