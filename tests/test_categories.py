"""Categories: what they are, the side bar, search and the trail (specs/areas/categories.md)."""

import re
from urllib.parse import quote

import pytest
from conftest import NEEDS_SPACED_NAMES, STL_BYTES, client_for, make_group, make_model

from threedbutler.library import Library, ProblemKind, scan_library
from threedbutler.settings import Settings, save_settings

HANDLE = "9a1e0c6e-0000-4000-8000-000000001801"
RACK = "9a1e0c6e-0000-4000-8000-000000001802"
GROUP = "9a1e0c6e-0000-4000-8000-000000001803"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e50"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e51"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e52"
LOOSE = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e53"
LEVELS = [("/?cat=Home", "Home", "Home"), ("/?cat=Home%2FSlatwall", "Slatwall", "Slatwall")]


def by_title(result):
    return {m.record.title: m for m in result.models}


@pytest.fixture
def lib(library):
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"],
               created_at="2026-01-03T00:00:00+00:00", updated_at="2026-02-01T00:00:00+00:00")
    make_model(library, "Home/Study/Pen Holder", keywords=["Desk"],
               created_at="2026-01-01T00:00:00+00:00", updated_at="2026-03-01T00:00:00+00:00")
    make_model(library, "Home/Kitchen/Lid rack",
               created_at="2026-01-02T00:00:00+00:00", updated_at="2026-01-02T00:00:00+00:00")
    make_model(library, "Replacements/Kitchen/Hinge")
    make_model(library, "Replacements/Spare Knob", keywords=["Kitchen"])
    make_model(library, "Node Panel", description="Tag reader with an ESP32",
               original_title="Badge Scanner", creator_name="Maker Joe")
    return Library(library)


def titles(models):
    return sorted(m.record.title for m in models)


@pytest.fixture
def shelves(library):
    make_model(library, "Home/Study/A", files=("a.FCStd", "a.stl"))
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd",))
    make_model(library, "Home/Kitchen/D", files=("d.stl", "notes.pdf"))
    return Library(library)


@pytest.fixture
def deep(library):
    """AC-CAT-03: "Handle" in Home / Kitchen / Drawers, "Lid rack" in Home / Kitchen, and more around them."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE, keywords=["grip"])
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Battery stand")
    make_model(library, "Loose cube")
    return library


@pytest.fixture
def http(config_dir, deep):
    return client_for(config_dir, deep)


def card_titles(html: str) -> list[str]:
    return re.findall(r'<span class="card-title"><span class="title">([^<]+)</span>', html)


def nav(page: str) -> str:
    return page[page.index('<nav class="categories"'):page.index("</nav>", page.index('<nav class="categories"'))]


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/A", files=("a.FCStd", "a.stl"), keywords=["desk"])
    make_model(library, "Home/B", files=("b.3mf",))
    make_model(library, "C", files=("c.FCStd",))
    return client_for(config_dir)


def cards(page):
    return page.text.count('class="model-card"')


@pytest.fixture
def quiet_web(config_dir, library):
    return client_for(config_dir, library, follow_redirects=False, raise_server_exceptions=False)


def found_titles(html):
    return re.findall(r'class="title"[^>]*>([^<]*)<', html)


@pytest.fixture
def trail_web(config_dir, library):
    make_group(library, "Home/Slatwall/Shelf", SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD)
    make_model(library, "Home/Slatwall/Hook", id=HOOK, files=("a.stl", "b.stl"))
    make_model(library, "Loose", id=LOOSE)
    return client_for(config_dir, library, follow_redirects=False)


def trail(page):
    nav = re.search(r'<nav class="trail" aria-label="Location"[^>]*>(.*?)</nav>', page, re.DOTALL)
    return re.findall(r'<a href="([^"]*)" title="([^"]*)">([^<]*)</a>', nav.group(1)) if nav else None


# --- what a category is (CAT-01 to CAT-03, CAT-09, CAT-10, DEP-04) ------------------------------------------

def test_category_and_subcategory_from_location(library):
    """CAT-01 AC-CAT-01, LIB-02."""
    make_model(library, "Home/Kitchen/Lid rack")
    model = by_title(scan_library(library))["Lid rack"]
    assert model.path == ("Home", "Kitchen")


def test_category_without_subcategory(library):
    """CAT-02 AC-CAT-01."""
    make_model(library, "Home/Battery stand")
    model = by_title(scan_library(library))["Battery stand"]
    assert model.path == ("Home",)


def test_model_without_category(library):
    """CAT-02 / Q-043."""
    make_model(library, "Node Panel")
    model = by_title(scan_library(library))["Node Panel"]
    assert model.path == ()


@NEEDS_SPACED_NAMES
def test_category_names_are_trimmed(library):
    """CAT-09: 'Deck Boxes ' (trailing space) is shown as 'Deck Boxes'."""
    make_model(library, "Toys & Gaming/Deck Boxes /Card Box v2")
    model = by_title(scan_library(library))["Card Box v2"]
    assert model.path == ("Toys & Gaming", "Deck Boxes")


def test_models_deeper_than_two_levels_are_listed(library):
    """CAT-01: listed with the whole path, nothing reported."""
    make_model(library, "Toys & Gaming/Miniatures/Dark Lord/Parts/Cloud")
    result = scan_library(library)
    assert [m.path for m in result.models] == [("Toys & Gaming", "Miniatures", "Dark Lord", "Parts")]
    assert result.problems == []


def test_candidate_at_fourth_level_is_adopted(library):
    """AC-CAT-02 (CAT-01, DEP-04): adopted with the whole path; nothing needs sorting; no group guessed (Q-291)."""
    folder = library / "Home" / "Kitchen" / "Drawers" / "Handle"
    folder.mkdir(parents=True)
    (folder / "handle.stl").write_bytes(STL_BYTES)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert len(report.adopted) == 1
    model = lib.models[0]
    assert model.title == "Handle"
    assert model.path == ("Home", "Kitchen", "Drawers")
    assert model.location == "Home / Kitchen / Drawers"
    assert not (library / "Home" / "Kitchen" / "Drawers" / "3dbutler-group.json").exists()
    assert not lib.groups
    assert not lib.problems
    assert "NEEDS_SORTING" not in ProblemKind.__members__


def test_model_with_record_at_any_depth(library):
    """CAT-01 (Q-240): no maximum depth."""
    make_model(library, "A/B/C/D/E/Deep part")
    lib = Library(library)
    assert [m.path for m in lib.models] == [("A", "B", "C", "D", "E")]
    assert not lib.problems


def test_third_level_folder_with_model_folders_is_a_level(library):
    """DEP-04, Q-291: a third-level folder with model sub-folders is a level, not a group."""
    for name in ("Hook", "Bracket"):
        folder = library / "Home" / "Slatwall" / "Shelf" / name
        folder.mkdir(parents=True)
        (folder / f"{name.lower()}.stl").write_bytes(STL_BYTES)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert len(report.adopted) == 2
    assert not lib.groups
    assert not (library / "Home" / "Slatwall" / "Shelf" / "3dbutler-group.json").exists()
    assert {m.location for m in lib.models} == {"Home / Slatwall / Shelf"}


# --- the side bar and the filter (DEP-02, DEP-03, CAT-10, CAT-12) -------------------------------------------

def test_category_filter_includes_subcategories(lib):
    """DEP-02, DEP-05 AC-CAT-03."""
    assert titles(lib.search(path=["Home"])) == ["Cable Clip", "Lid rack", "Pen Holder"]
    assert titles(lib.search(path=[" home "])) == ["Cable Clip", "Lid rack", "Pen Holder"]


def test_subcategory_belongs_to_category(lib):
    """CAT-10 / Q-045."""
    assert titles(lib.search(path=["Home", "Kitchen"])) == ["Lid rack"]
    assert titles(lib.search(path=["Replacements", "Kitchen"])) == ["Hinge"]


def test_category_tree_with_counts(lib):
    """DEP-02, CAT-10."""
    tree = lib.category_tree()
    assert [(c.name, c.count, [(s.name, s.count) for s in c.children]) for c in tree.categories] == [
        ("Home", 3, [("Kitchen", 1), ("Study", 2)]),
        ("Replacements", 2, [("Kitchen", 1)]),
    ]
    assert tree.uncategorized == 1


def test_keyword_filter_does_not_match_categories(lib):
    """CAT-12: keyword 'Kitchen' and subcategory 'Kitchen' are different filters."""
    assert titles(lib.search(keywords=["Kitchen"])) == ["Spare Knob"]


def test_filter_uncategorized(shelves):
    """DEP-03 AC-CAT-03."""
    assert titles(shelves.search(direct=True)) == ["C"]


def test_filter_uncategorized_within_a_level(shelves):
    """DEP-03 AC-CAT-03."""
    assert titles(shelves.search(path=["Home"], direct=True)) == ["B"]


def test_category_tree_counts_models_without_subcategory(shelves):
    """DEP-03: count for the "Uncategorized" entry within a level."""
    home = shelves.category_tree().categories[0]
    assert (home.name, home.count, home.direct) == ("Home", 3, 1)


def test_tree_counts_at_every_level(deep):
    """DEP-02: counts at every level; models directly in a level next to deeper levels (DEP-03)."""
    tree = Library(deep).category_tree()
    assert tree.uncategorized == 1
    [home] = tree.categories
    assert (home.name, home.count, home.direct) == ("Home", 3, 1)
    [kitchen] = home.children
    assert (kitchen.name, kitchen.count, kitchen.direct, kitchen.path) == ("Kitchen", 2, 1, ("Home", "Kitchen"))
    [drawers] = kitchen.children
    assert (drawers.name, drawers.count, drawers.direct, drawers.children) == ("Drawers", 1, 1, [])


def test_level_includes_everything_below(http):
    """AC-CAT-03 (DEP-02): Home / Kitchen shows both; Drawers only Handle."""
    page = http.get("/?" + "cat=" + quote("Home/Kitchen")).text
    assert sorted(card_titles(page)) == ["Handle", "Lid rack"]
    page = http.get("/?" + "cat=" + quote("Home/Kitchen/Drawers")).text
    assert card_titles(page) == ["Handle"]


def test_uncategorized_within_a_level(http):
    """AC-CAT-03 (DEP-03, Q-286): only the models directly in Home / Kitchen."""
    page = http.get("/?" + "cat=" + quote("Home/Kitchen") + "&direct=1").text
    assert card_titles(page) == ["Lid rack"]
    assert trail(page) == [("/?cat=Home", "Home", "Home"), ("/?cat=Home%2FKitchen", "Kitchen", "Kitchen")]


def test_uncategorized_at_the_root(http):
    """DEP-03, Q-286: the entry and its heading are called "Uncategorized"."""
    page = http.get("/?direct=1").text
    assert card_titles(page) == ["Loose cube"]
    assert "Without category" not in page
    assert re.search(r'<a class="without" href="/\?direct=1"[^>]*>Uncategorized <span class="count">1</span>', page)


def test_level_is_compared_ignoring_case(http):
    """CAT-09 at every level."""
    assert card_titles(http.get("/?cat=" + quote(" home / KITCHEN /drawers")).text) == ["Handle"]


def test_navigation_shows_two_levels_and_collapses_the_rest(http):
    """DEP-02 (Q-287): levels below the second are shown when their parent is selected."""
    tree = nav(http.get("/").text)
    assert ">Home <span" in tree and ">Kitchen <span" in tree
    assert "Drawers" not in tree
    tree = nav(http.get("/?cat=" + quote("Home/Kitchen")).text)
    assert ">Drawers <span" in tree
    assert 'href="/?cat=Home%2FKitchen%2FDrawers"' in tree
    tree = nav(http.get("/?cat=" + quote("Home/Kitchen/Drawers")).text)
    assert ">Drawers <span" in tree  # still open while a level inside is selected


def test_navigation_uncategorized_entries(http):
    """DEP-03: an entry within every level that has models of its own next to deeper levels."""
    tree = nav(http.get("/?cat=" + quote("Home/Kitchen")).text)
    assert 'href="/?cat=Home&amp;direct=1"' in tree
    assert 'href="/?cat=Home%2FKitchen&amp;direct=1"' in tree
    assert tree.count(">Uncategorized <span") == 3  # root, Home, Home / Kitchen
    assert "Without subcategory" not in tree


def test_selected_level_is_marked(http):
    """DEP-02: the selected level is marked as the current one."""
    tree = nav(http.get("/?cat=" + quote("Home/Kitchen/Drawers")).text)
    assert re.search(r'href="/\?cat=Home%2FKitchen%2FDrawers" aria-current="page">Drawers', tree)
    assert len(re.findall("aria-current", tree)) == 1


def test_category_navigation(configured):
    """DEP-02."""
    page = configured.get("/")
    assert "/?cat=Home" in page.text
    assert "cat=Home%2FKitchen" in page.text  # DEP-02
    filtered = configured.get("/", params={"cat": "Home/Kitchen"})
    assert filtered.text.count('class="model-card"') == 1
    assert "Lid rack" in filtered.text


def test_side_bar_leads_to_uncategorized(client):
    """DEP-03 AC-CAT-03."""
    page = client.get("/")
    assert 'href="/?direct=1"' in page.text  # DEP-03
    filtered = client.get("/", params={"direct": "1"})
    assert cards(filtered) == 1 and "C" in filtered.text


def test_side_bar_leads_to_uncategorized_within_a_level(client):
    """DEP-03 AC-CAT-03."""
    page = client.get("/")
    assert "cat=Home&amp;direct=1" in page.text  # DEP-03
    filtered = client.get("/", params={"cat": "Home", "direct": "1"})
    assert cards(filtered) == 1


# --- search, cards and pages (DEP-05, TRL-01, TRL-02) -------------------------------------------------------

def test_search_finds_every_level(http):
    """AC-CAT-04 (DEP-05): the text search includes every level of the path."""
    assert card_titles(http.get("/?q=drawers").text) == ["Handle"]


def test_card_shows_the_whole_path(http):
    """DEP-05: cards and list rows show the whole path."""
    page = http.get("/?q=handle").text
    assert re.search(r'<div class="location card-category"[^>]*>Home / Kitchen / Drawers</div>', page)
    page = http.get("/?q=handle&view=list").text
    assert re.search(r'<td class="location card-category"[^>]*>Home / Kitchen / Drawers</td>', page)


def test_details_page_links_every_level(http):
    """AC-CAT-05 (TRL-01): a link per level."""
    page = http.get(f"/models/{HANDLE}").text
    section = page[page.index('<nav class="trail"'):page.index("</nav>", page.index('<nav class="trail"'))]  # TRL-01
    assert re.findall(r'<a href="(/\?cat=[^"]+)" title="[^"]*">([^<]+)</a>', section) == [
        ("/?cat=Home", "Home"), ("/?cat=Home%2FKitchen", "Kitchen"),
        ("/?cat=Home%2FKitchen%2FDrawers", "Drawers")]


def test_details_page_without_category(http, deep):
    """DEP-03, Q-286: "Uncategorized" on the details page as well."""
    model = next(m for m in Library(deep).models if m.title == "Loose cube")
    page = http.get(f"/models/{model.id}").text
    assert '<a href="/?direct=1" title="Uncategorized">Uncategorized</a>' in page


def test_group_page_links_every_level(config_dir, library):
    """DEP-05: the group page shows the group's path as links."""
    make_group(library, "Home/Kitchen/Drawers/Knob set", GROUP)
    make_model(library, "Home/Kitchen/Drawers/Knob set/Round knob")
    page = client_for(config_dir, library).get(f"/groups/{GROUP}").text
    assert '<a href="/?cat=Home%2FKitchen%2FDrawers" title="Drawers">Drawers</a>' in page


@pytest.mark.parametrize("text", ["home / kitchen", "Kitchen / Drawers", "kitchen", "Home"])
def test_search_for_a_path(quiet_web, library, text):
    """AC-CAT-04."""
    make_model(library, "Home/Kitchen/Drawers/Handle")
    make_model(library, "Garden/Clip")
    assert found_titles(quiet_web.get("/", params={"q": text}).text) == ["Handle"]


def test_the_trail(trail_web):
    """TRL-01, TRL-02, AC-CAT-05, AC-EDT-01."""
    assert trail(trail_web.get(f"/models/{HOOK}").text) == LEVELS
    assert trail(trail_web.get(f"/groups/{SHELF}").text) == LEVELS
    assert trail(trail_web.get(f"/models/{CLOUD}").text) == [*LEVELS, (f"/groups/{SHELF}", "Shelf", "Shelf")]
    assert trail(trail_web.get(f"/models/{LOOSE}").text) == [("/?direct=1", "Uncategorized", "Uncategorized")]


@pytest.mark.parametrize(("query", "links", "current"), [
    ("", [], None),
    ("?cat=Home/Slatwall", [("/?cat=Home", "Home", "Home")], "Slatwall"),
    ("?cat=Home/Slatwall&sort=added", [("/?cat=Home&amp;sort=added", "Home", "Home")], "Slatwall"),
    ("?cat=Home&direct=1", [("/?cat=Home", "Home", "Home")], "Uncategorized"),
    ("?direct=1", [], "Uncategorized"),
])
def test_the_category_in_the_top_bar_of_the_overview(trail_web, query, links, current):
    """AC-3 of SPEC-070 (OVR-35, OVR-36): the last level is the present page and no link."""
    page = trail_web.get(f"/{query}").text
    nav = re.search(r'<nav class="trail".*?</nav>', page, re.DOTALL).group(0)
    assert trail(page) == links
    assert re.findall(r'<span aria-current="page" title="([^"]*)">([^<]*)</span>', nav) == ([(current, current)] if current else [])
    assert (" hidden" in nav[:nav.index(">")]) == (current is None)
    assert ('href="/" aria-current="page">Overview' in page) == (current is None)


@pytest.mark.parametrize("path", [f"/models/{HOOK}/edit", f"/models/{HOOK}/split", f"/groups/{SHELF}/edit", "/keywords"])
def test_no_trail_elsewhere(trail_web, path):
    """TRL-01 (Q-374), OVR-34: only on the overview and the pages of models and groups."""
    page = trail_web.get(path)
    assert page.status_code == 200 and trail(page.text) is None


@pytest.mark.parametrize(("address", "title"), [(f"/models/{HOOK}", "Hook"), (f"/groups/{SHELF}", "Shelf")])
def test_the_category_in_front_of_the_keywords(trail_web, address, title):
    """TRL-05, TRL-07, AC-DET-28."""
    page = trail_web.get(address).text
    block = re.search(r'<div class="category-path"([^>]*)>(.*?)</div>', page, re.DOTALL)
    assert f'data-edit-category="{address}/category"' in block.group(1) and f'data-title="{title}"' in block.group(1)
    assert 'data-path="Home / Slatwall"' in block.group(1)
    assert block.group(2).strip() == "Home / Slatwall"
    assert "category-pen" not in page and '<section class="location"' not in page and "Member of" not in page
