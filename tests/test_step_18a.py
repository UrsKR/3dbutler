"""Step 18a: category paths of any depth, recognised and shown (SPEC-048 DEP-01 to DEP-05, Q-291).
The tree in the browser is tested in tests/ui/test_ui_18a.py."""

import json
import re
from urllib.parse import quote

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler.keywords import keyword_list
from threedbutler.library import Library, ProblemKind
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
HANDLE = "9a1e0c6e-0000-4000-8000-000000001801"
RACK = "9a1e0c6e-0000-4000-8000-000000001802"
GROUP = "9a1e0c6e-0000-4000-8000-000000001803"


def group_record(folder, group_id, title):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": group_id, "title": title, "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")


@pytest.fixture
def deep(library):
    """AC-2: "Handle" in Home / Kitchen / Drawers, "Lid rack" in Home / Kitchen, and more around them."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE, keywords=["grip"])
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Battery stand")
    make_model(library, "Loose cube")
    return library


@pytest.fixture
def http(config_dir, deep):
    save_settings(config_dir, Settings(deep))
    return TestClient(create_app(config_dir), base_url=BASE)


def titles(html: str) -> list[str]:
    return re.findall(r'<span class="card-title"><span class="title">([^<]+)</span>', html)


# --- recognising (DEP-01, DEP-04) ------------------------------------------------------------

def test_candidate_at_fourth_level_is_adopted(library):
    """AC-1 (DEP-01, DEP-04): adopted with the whole path; nothing needs sorting; no group guessed (Q-291)."""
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
    """DEP-01 (Q-240): no maximum depth."""
    make_model(library, "A/B/C/D/E/Deep part")
    lib = Library(library)
    assert [m.path for m in lib.models] == [("A", "B", "C", "D", "E")]
    assert not lib.problems


def test_third_level_folder_with_model_folders_is_a_level(library):
    """DEP-04, Q-291 (GRP-11 withdrawn): a third-level folder with model sub-folders is no group any more."""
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


def test_group_record_at_fourth_level(library):
    """DEP-04, GRP-08: a group record makes a group at any depth; members take its path."""
    group_record(library / "Home" / "Kitchen" / "Drawers" / "Knob set", GROUP, "Knob set")
    make_model(library, "Home/Kitchen/Drawers/Knob set/Round knob")
    lib = Library(library)
    assert not lib.problems
    [group] = lib.groups
    assert group.path == ("Home", "Kitchen", "Drawers")
    assert [m.title for m in group.member_models] == ["Round knob"]
    assert group.member_models[0].path == ("Home", "Kitchen", "Drawers")
    assert [c.title for c in lib.cards] == ["Knob set"]


def test_group_record_directly_in_root(library):
    """DEP-04: a group at the first level has no category path."""
    group_record(library / "Starter set", GROUP, "Starter set")
    make_model(library, "Starter set/Base")
    lib = Library(library)
    assert not lib.problems
    assert lib.groups[0].path == ()


def test_group_inside_a_group_is_still_reported(library):
    """DEP-04, GRP-10 (Q-115): no nesting of groups."""
    group_record(library / "Toys" / "Set", GROUP, "Set")
    make_model(library, "Toys/Set/Member")
    group_record(library / "Toys" / "Set" / "Inner", "9a1e0c6e-0000-4000-8000-000000001804", "Inner")
    make_model(library, "Toys/Set/Inner/Part")
    lib = Library(library)
    assert [p.kind for p in lib.problems if p.path.name == "Inner"] == [ProblemKind.NESTED_GROUP]


def test_own_files_and_model_subfolders_are_reported_nested(library):
    """Q-291: a folder with own model files and model sub-folders is no group any more; it is asked about
    (SPEC-050 CLN-01)."""
    folder = library / "Toys" / "Figures" / "Robot"
    (folder / "Arm").mkdir(parents=True)
    (folder / "robot.3mf").write_bytes(b"3mf")
    (folder / "Arm" / "arm.stl").write_bytes(STL_BYTES)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert not report.adopted and not lib.groups
    assert not lib.problems and [q.path.name for q in lib.questions] == ["Robot"]


# --- the tree and the filters (DEP-02, DEP-03) ------------------------------------------------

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
    """AC-2 (DEP-02): Home / Kitchen shows both; Drawers only Handle."""
    page = http.get("/?" + "cat=" + quote("Home/Kitchen")).text
    assert sorted(titles(page)) == ["Handle", "Lid rack"]
    page = http.get("/?" + "cat=" + quote("Home/Kitchen/Drawers")).text
    assert titles(page) == ["Handle"]


def test_uncategorized_within_a_level(http):
    """AC-3 (DEP-03, Q-286): only the models directly in Home / Kitchen, with the path in the heading."""
    page = http.get("/?" + "cat=" + quote("Home/Kitchen") + "&direct=1").text
    assert titles(page) == ["Lid rack"]
    assert "Home / Kitchen · Uncategorized" in page


def test_uncategorized_at_the_root(http):
    """DEP-03, Q-286: "Uncategorized" replaces "Without category"."""
    page = http.get("/?direct=1").text
    assert titles(page) == ["Loose cube"]
    assert "Without category" not in page
    assert re.search(r'<a class="without" href="/\?direct=1"[^>]*>Uncategorized <span class="count">1</span>', page)


def test_old_addresses_keep_working(http):
    """SPEC-048 Considerations: bookmarks with cat, sub, nosub and nocat."""
    assert sorted(titles(http.get("/?cat=Home&sub=Kitchen").text)) == ["Handle", "Lid rack"]
    assert titles(http.get("/?cat=Home&nosub=1").text) == ["Battery stand"]
    assert titles(http.get("/?nocat=1").text) == ["Loose cube"]


def test_level_is_compared_ignoring_case(http):
    """CAT-09 at every level."""
    assert titles(http.get("/?cat=" + quote(" home / KITCHEN /drawers")).text) == ["Handle"]


def nav(page: str) -> str:
    return page[page.index('<nav class="categories"'):page.index("</nav>", page.index('<nav class="categories"'))]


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


# --- search, keywords, cards and pages (DEP-05) -----------------------------------------------

def test_search_finds_every_level(http):
    """AC-4 (DEP-05): the text search includes every level of the path."""
    assert titles(http.get("/?q=drawers").text) == ["Handle"]


def test_card_shows_the_whole_path(http):
    """DEP-05: cards and list rows show the whole path."""
    page = http.get("/?q=handle").text
    assert re.search(r'<div class="location card-category"[^>]*>Home / Kitchen / Drawers</div>', page)
    page = http.get("/?q=handle&view=list").text
    assert re.search(r'<td class="location card-category"[^>]*>Home / Kitchen / Drawers</td>', page)


def test_details_page_links_every_level(http):
    """AC-4 (DEP-05): a link per level."""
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
    group_record(library / "Home" / "Kitchen" / "Drawers" / "Knob set", GROUP, "Knob set")
    make_model(library, "Home/Kitchen/Drawers/Knob set/Round knob")
    save_settings(config_dir, Settings(library))
    page = TestClient(create_app(config_dir), base_url=BASE).get(f"/groups/{GROUP}").text
    assert '<a href="/?cat=Home%2FKitchen%2FDrawers" title="Drawers">Drawers</a>' in page


def test_model_keywords_mark_every_level(deep):
    """DEP-05, CAT-11: the details page's keyword list has every level, marked."""
    lib = Library(deep)
    marked = lib.model_keywords(lib.get(HANDLE))
    assert marked == [("Home", "category"), ("Kitchen", "subcategory"), ("Drawers", "subcategory"),
                      ("grip", "keyword")]


def test_keywords_page_lists_every_level(deep):
    """DEP-05, KEY-05: every level is a filter, with its whole path."""
    entries = {e.name: e for e in keyword_list(Library(deep)) if e.kind != "keyword"}
    assert set(entries) == {"Home", "Home / Kitchen", "Home / Kitchen / Drawers"}
    assert entries["Home / Kitchen / Drawers"].query == {"cat": "Home/Kitchen/Drawers"}
    assert entries["Home / Kitchen / Drawers"].count == 1
    assert entries["Home"].kind == "category" and entries["Home / Kitchen"].kind == "subcategory"


def test_keywords_page_links_open_the_level(config_dir, deep):
    """DEP-05: the link of a level on the Keywords page shows that level."""
    save_settings(config_dir, Settings(deep))
    http = TestClient(create_app(config_dir), base_url=BASE)
    page = http.get("/keywords").text
    assert 'href="/?cat=Home%2FKitchen%2FDrawers"' in page
