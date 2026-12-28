"""Renaming, moving, inserting and merging levels (specs/areas/categories.md, DEP-08, DEP-09, DEP-14, DEP-20, DEP-22)."""

import html
import json
import re
from pathlib import Path
from urllib.parse import urlencode

import pytest
from conftest import client_for, make_group, make_model, snapshot, tree

from threedbutler import categories
from threedbutler.categories import (
    RenameRefused,
    relocate_level,
    relocation_status,
)
from threedbutler.ignoring import ignore_files, ignored_files
from threedbutler.library import Library, scan_library
from threedbutler.web import app as app_module

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
HANDLE = "9a1e0c6e-0000-4000-8000-000000001831"
DRAWERS = ("Home", "Kitchen", "Drawers")
INNER = ("Home", "Kitchen", "Drawers", "Inner")
OLD = "9a1e0c6e-0000-4000-8000-0000000018a2"
GROUP = "9a1e0c6e-0000-4000-8000-000000001842"


@pytest.fixture
def shelf(library):
    """Home/Kitchen with a model, Replacements/Kitchen, Garden, a model without category."""
    make_model(library, "Home/Kitchen/Lid rack", id=ID, keywords=["Kitchen"])
    make_model(library, "Home/Desk organizer")
    make_model(library, "Replacements/Kitchen/Knob")
    make_model(library, "Garden/Hose clip")
    make_model(library, "Loose")
    return library


@pytest.fixture
def deep(library):
    """AC-CAT-17: "Handle" and two more in Home / Kitchen / Drawers; "Lid rack" in Home / Kitchen."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Drawers/Small/Pull")
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Kitchen/Drawers/Old handle")
    return library


def move_refused(root, old, new, text):
    before = snapshot(root)
    with pytest.raises(RenameRefused) as caught:
        relocate_level(root, old, new)
    assert text in str(caught.value)
    assert snapshot(root) == before


@pytest.fixture
def one_kitchen(library):
    """AC-CAT-19: Home / Kitchen / Drawers with "Handle", "Knob" and the level Small with "Pull"; "Lid rack" next to it."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Drawers/Small/Pull")
    make_model(library, "Home/Kitchen/Lid rack")
    return library


def drawers(root):
    return root / "Home" / "Kitchen" / "Drawers"


@pytest.fixture
def inner(library):
    """AC-CAT-20: Home / Kitchen / Drawers holds only the level Inner with "Handle" and "Knob"."""
    make_model(library, "Home/Kitchen/Drawers/Inner/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Inner/Knob")
    make_model(library, "Home/Kitchen/Lid rack")
    return library


@pytest.fixture
def two(library):
    """AC-CAT-21: Kitchen / Drawers with "Old handle"; Home / Kitchen / Drawers with "Handle"."""
    make_model(library, "Kitchen/Drawers/Old handle", id=OLD)
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    return library


@pytest.fixture
def client(config_dir, shelf):
    return client_for(config_dir, shelf)


@pytest.fixture
def deep_with_group(library):
    """AC-CAT-17: "Handle" and two more in Home / Kitchen / Drawers; "Lid rack" in Home / Kitchen; a group "Set" in
    Home, a file notes.txt in Home."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Drawers/Small/Pull")
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Kitchen/Drawers/Old handle")
    make_group(library, "Home/Set", GROUP)
    make_model(library, "Home/Set/Part")
    (library / "Home" / "notes.txt").write_text("a file", encoding="utf-8")
    return library


@pytest.fixture
def http(config_dir, deep_with_group):
    return client_for(config_dir, deep_with_group)


@pytest.fixture
def insert_http(config_dir, one_kitchen):
    make_group(one_kitchen, "Home/Kitchen/Drawers/Knob set", GROUP)
    make_model(one_kitchen, "Home/Kitchen/Drawers/Knob set/Round")
    return client_for(config_dir, one_kitchen)


# --- renaming (DEP-08, CAT-10) ------------------------------------------------------------------------------

def test_rename_subcategory(shelf):
    """AC-CAT-17, CAT-10."""
    before = (shelf / "Home" / "Kitchen" / "Lid rack" / "3dbutler.json").read_bytes()
    assert relocate_level(shelf, ("Home", "Kitchen"), ("Home", "Cooking")) == shelf / "Home" / "Cooking"
    assert (shelf / "Home" / "Cooking" / "Lid rack" / "3dbutler.json").read_bytes() == before
    assert not (shelf / "Home" / "Kitchen").exists()
    assert (shelf / "Replacements" / "Kitchen" / "Knob").is_dir()


def test_rename_category(shelf):
    assert relocate_level(shelf, ("home",), ("House",)) == shelf / "House"
    assert (shelf / "House" / "Kitchen" / "Lid rack").is_dir() and not (shelf / "Home").exists()


def test_naming_rule(shelf):
    """LIB-05."""
    assert relocate_level(shelf, ("Garden",), (" Garden: Tools ",)) == shelf / "Garden- Tools"


def test_change_of_case(shelf):
    """AC-CAT-17."""
    assert relocate_level(shelf, ("Garden",), ("GARDEN",)) == shelf / "GARDEN"
    assert sorted(p.name for p in shelf.iterdir()) == ["GARDEN", "Home", "Loose", "Replacements"]


def test_unchanged_name(shelf):
    before = snapshot(shelf)
    assert relocate_level(shelf, ("Garden",), ("Garden",)) == shelf / "Garden"
    assert snapshot(shelf) == before


def test_merging_unless_names_clash(shelf):
    """AC-CAT-20, AC-CAT-21, DEP-22: an existing level is merged with, unless names clash."""
    (shelf / "Garden" / "Kitchen").mkdir()
    move_refused(shelf, ("Home",), ("garden",), "Kitchen exist in both")
    (shelf / "Home" / "Storage").mkdir()
    assert relocate_level(shelf, ("Home", "Kitchen"), ("Home", "storage")) == shelf / "Home" / "Storage"
    assert (shelf / "Home" / "Storage" / "Lid rack").is_dir() and not (shelf / "Home" / "Kitchen").exists()


def test_name_of_model_folder_or_file(shelf):
    """CAT-13, DEP-22: anything else at that level."""
    move_refused(shelf, ("Home",), ("loose",), "already exists")
    (shelf / "notes.txt").write_text("x")
    move_refused(shelf, ("Home",), ("Notes.txt",), "already exists")
    move_refused(shelf, ("Home", "Kitchen"), ("Home", "desk organizer"), "already exists")


def test_unusable_new_name_of_a_level(shelf):
    move_refused(shelf, ("Home",), ("...",), "usable")
    move_refused(shelf, ("Home",), ("  ",), "usable")


def test_missing_or_not_a_category(shelf):
    """CAT-13, DEP-22: gone, or a model folder rather than a category."""
    move_refused(shelf, ("Attic",), ("Loft",), "no longer exists")
    move_refused(shelf, ("Home", "Pantry"), ("Home", "Larder"), "no longer exists")
    move_refused(shelf, ("Loose",), ("Tight",), "no longer exists")
    move_refused(shelf, ("Home", "Desk organizer"), ("Home", "Desk"), "no longer exists")


def test_failed_rename_changes_nothing(shelf, monkeypatch):
    """LIB-16."""
    def fail(source, target):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(categories, "_rename", fail)
    move_refused(shelf, ("Home",), ("House",), "Permission denied")


# --- moving (DEP-08, DEP-09, CAT-05) ------------------------------------------------------------------------

def test_rename_a_third_level(deep):
    """AC-CAT-17 (DEP-08): the folder is renamed; everything in it keeps its place below."""
    target = relocate_level(deep, DRAWERS, ("Home", "Kitchen", "Drawer Parts"))
    assert target == deep / "Home" / "Kitchen" / "Drawer Parts"
    assert (target / "Handle" / "3dbutler.json").is_file() and (target / "Small" / "Pull").is_dir()
    assert not (deep / "Home" / "Kitchen" / "Drawers").exists()


def test_move_a_level_with_everything_in_it(deep):
    """AC-CAT-18 (DEP-09): Kitchen / Drawers to Home / Kitchen / Old drawers; the empty Kitchen is deleted (CAT-05, LIB-19)."""
    target = relocate_level(deep, ("Kitchen", "Drawers"), ("home", "kitchen", "Old drawers"))
    assert target == deep / "Home" / "Kitchen" / "Old drawers"
    assert (target / "Old handle" / "3dbutler.json").is_file()
    assert not (deep / "Kitchen").exists()


def test_move_creates_missing_levels(deep):
    """DEP-09 with DEP-06: the levels of the new path that do not exist yet are created."""
    target = relocate_level(deep, ("Kitchen", "Drawers"), ("Archive", "2026", "Drawers"))
    assert target == deep / "Archive" / "2026" / "Drawers"
    assert (target / "Old handle").is_dir()


def test_move_up_to_the_first_level(deep):
    """DEP-09: a level can become a first-level category."""
    target = relocate_level(deep, DRAWERS, ("Drawers",))
    assert target == deep / "Drawers" and (target / "Handle").is_dir()


def test_target_that_exists_is_refused(deep):
    """AC-CAT-21 (DEP-22): an existing level is merged with, unless names clash."""
    make_model(deep, "Kitchen/Drawers/Handle")
    move_refused(deep, ("Kitchen", "Drawers"), DRAWERS, "exist in both")
    move_refused(deep, DRAWERS, ("Home", "Kitchen", "lid rack"), "already exists")  # a model folder there (CAT-13)


def test_empty_path_is_refused(deep):
    """DEP-09: a level cannot become the root."""
    move_refused(deep, DRAWERS, (), "cannot be empty")


def test_target_level_that_is_a_model_folder_is_refused(deep):
    """DEP-13 (server side): a level of the new path that is a model folder."""
    move_refused(deep, ("Kitchen", "Drawers"), ("Home", "Kitchen", "Lid rack", "Drawers"), "is a model folder")


def test_missing_level_is_refused(deep):
    move_refused(deep, ("Home", "Garage"), ("Home", "Shed"), "no longer exists")
    move_refused(deep, ("Home", "Kitchen", "Lid rack"), ("Home", "Kitchen", "Lids"), "no longer exists")  # a model


def test_unchanged_path_changes_nothing(deep):
    before = snapshot(deep)
    assert relocate_level(deep, DRAWERS, ("home", "kitchen", "Drawers")) == deep / "Home" / "Kitchen" / "Drawers"
    assert snapshot(deep) == before


def test_change_of_case_of_a_deep_level(deep):
    """DEP-08, DEP-09 AC-CAT-17 at any depth."""
    assert relocate_level(deep, DRAWERS, ("Home", "Kitchen", "DRAWERS")) == deep / "Home" / "Kitchen" / "DRAWERS"


# --- inserting levels (DEP-20) ------------------------------------------------------------------------------

def test_insert_one_level(one_kitchen):
    """AC-CAT-19: everything moves into the new level; the old level keeps its place and holds only the new one."""
    before = snapshot(drawers(one_kitchen))
    target = relocate_level(one_kitchen, DRAWERS, (*DRAWERS, "Inner"))
    assert target == drawers(one_kitchen) / "Inner"
    assert [p.name for p in drawers(one_kitchen).iterdir()] == ["Inner"]
    assert snapshot(target) == before
    assert (one_kitchen / "Home" / "Kitchen" / "Lid rack").is_dir()
    assert Library(one_kitchen).get(HANDLE).path == (*DRAWERS, "Inner")


def test_insert_several_levels_in_any_spelling(one_kitchen):
    """The old level is found regardless of case and keeps its name; the new levels are named as typed (LIB-05)."""
    target = relocate_level(one_kitchen, DRAWERS, ("home", "KITCHEN", "drawers", "Old", "Parts"))
    assert target == drawers(one_kitchen) / "Old" / "Parts"
    assert [p.name for p in drawers(one_kitchen).iterdir()] == ["Old"]
    assert (target / "Handle").is_dir() and (target / "Small" / "Pull").is_dir()


def test_inserted_level_may_repeat_a_name_inside(one_kitchen):
    """DEP-20: a subfolder whose name matches an added level moves along; the added level is new."""
    target = relocate_level(one_kitchen, DRAWERS, (*DRAWERS, "Small", "Inner"))
    assert target == drawers(one_kitchen) / "Small" / "Inner"
    assert (target / "Small" / "Pull").is_dir() and (target / "Handle").is_dir()
    assert [p.name for p in drawers(one_kitchen).iterdir()] == ["Small"]
    assert [p.name for p in (drawers(one_kitchen) / "Small").iterdir()] == ["Inner"]


def test_insert_below_the_first_level(one_kitchen):
    target = relocate_level(one_kitchen, ("Home",), ("Home", "Rooms"))
    assert (target / "Kitchen" / "Drawers" / "Handle").is_dir()
    assert sorted(p.name for p in one_kitchen.iterdir()) == ["Home"]


def test_inserting_is_described_as_a_move(one_kitchen):
    """DEP-20, DEP-15: "Move"."""
    assert relocation_status(one_kitchen, DRAWERS, "Home / Kitchen / Drawers / Inner") == ("Move", None)
    assert relocation_status(one_kitchen, DRAWERS, "Home / Kitchen / Drawers / Small / Inner") == ("Move", None)
    assert relocation_status(one_kitchen, DRAWERS, "Home / Kitchen / Drawers / Handle / Inner") == ("Move", None)
    assert relocation_status(one_kitchen, DRAWERS, "Home / Kitchen / Drawers / ...") == ("", "Unusable name")
    assert relocation_status(one_kitchen, DRAWERS, "Home / Kitchen / Drawers // Inner") == ("", "Empty level")


@pytest.mark.parametrize("failing_call", [1, 2])
def test_failed_insert_changes_nothing(one_kitchen, monkeypatch, failing_call):
    """AC-CAT-19, LIB-16: if the folder cannot be renamed or moved in, the steps before are undone."""
    before = tree(one_kitchen)
    real = categories._rename
    calls = []

    def rename(source, target):
        calls.append((source, target))
        if len(calls) == failing_call:
            raise PermissionError(13, "Permission denied")
        real(source, target)

    monkeypatch.setattr(categories, "_rename", rename)
    with pytest.raises(RenameRefused, match="Permission denied"):
        relocate_level(one_kitchen, DRAWERS, (*DRAWERS, "Old", "Inner"))
    assert tree(one_kitchen) == before
    assert sorted(p.name for p in (one_kitchen / "Home" / "Kitchen").iterdir()) == ["Drawers", "Lid rack"]


def test_failure_when_creating_a_level_changes_nothing(one_kitchen, monkeypatch):
    before = tree(one_kitchen)
    real_mkdir = type(one_kitchen).mkdir

    def mkdir(self, *args, **kwargs):
        if self.name == "Old":
            raise PermissionError(13, "Permission denied")
        return real_mkdir(self, *args, **kwargs)

    monkeypatch.setattr(type(one_kitchen), "mkdir", mkdir)
    with pytest.raises(RenameRefused, match="Permission denied"):
        relocate_level(one_kitchen, DRAWERS, (*DRAWERS, "Old", "Inner"))
    monkeypatch.undo()
    assert tree(one_kitchen) == before


# --- merging levels (DEP-22) --------------------------------------------------------------------------------

def test_merge_removes_a_level(inner):
    """AC-CAT-20: the reverse of inserting a level (DEP-20)."""
    assert relocation_status(inner, INNER, "Home / Kitchen / Drawers") == ("Merge", None)
    target = relocate_level(inner, INNER, DRAWERS)
    assert target == drawers(inner)
    assert sorted(p.name for p in drawers(inner).iterdir()) == ["Handle", "Knob"]
    assert Library(inner).get(HANDLE).path == DRAWERS


def test_merge_two_levels(two):
    """AC-CAT-21 without the clash; the levels left empty are removed (CAT-05, LIB-19)."""
    assert relocation_status(two, ("Kitchen", "Drawers"), "home / kitchen / drawers") == ("Merge", None)
    target = relocate_level(two, ("Kitchen", "Drawers"), ("home", "kitchen", "drawers"))
    assert target == drawers(two)  # the existing spelling
    assert sorted(p.name for p in drawers(two).iterdir()) == ["Handle", "Old handle"]
    assert not (two / "Kitchen").exists()


def test_merge_into_a_level_higher_up(inner):
    make_model(inner, "Home/Kitchen/Drawers/Inner/Deep/Pull")
    target = relocate_level(inner, (*INNER, "Deep"), ("Home", "Kitchen"))
    assert target == inner / "Home" / "Kitchen"
    assert (target / "Pull").is_dir() and not (drawers(inner) / "Inner" / "Deep").exists()


def test_a_child_with_the_level_s_own_name(inner):
    """The level's own folder is no clash: Drawers / Inner / Inner merged into Drawers."""
    make_model(inner, "Home/Kitchen/Drawers/Inner/Inner/Pull")
    relocate_level(inner, INNER, DRAWERS)
    assert sorted(p.name for p in drawers(inner).iterdir()) == ["Handle", "Inner", "Knob"]
    assert (drawers(inner) / "Inner" / "Pull").is_dir()


def test_name_clash_is_refused(two):
    """AC-CAT-21: the line names the clash; nothing changes."""
    make_model(two, "Kitchen/Drawers/handle")
    before = tree(two)
    assert relocation_status(two, ("Kitchen", "Drawers"), "Home / Kitchen / Drawers") == ("", "Name clash: handle")
    with pytest.raises(RenameRefused, match="handle"):
        relocate_level(two, ("Kitchen", "Drawers"), DRAWERS)
    assert tree(two) == before


def test_several_clashes(two):
    make_model(two, "Kitchen/Drawers/Handle")
    (two / "Kitchen" / "Drawers" / "notes.txt").write_text("a")
    (drawers(two) / "Notes.txt").write_text("b")
    (two / "Kitchen" / "Drawers" / "Small").mkdir()
    (drawers(two) / "small").mkdir()  # levels are not merged further down
    assert relocation_status(two, ("Kitchen", "Drawers"), "Home / Kitchen / Drawers") == (
        "", "Name clash: Handle and 2 more")


def test_system_files_are_no_clash(two):
    """LIB-19: the level's own are deleted."""
    (two / "Kitchen" / "Drawers" / ".DS_Store").write_bytes(b"x")
    (drawers(two) / ".DS_Store").write_bytes(b"y")
    relocate_level(two, ("Kitchen", "Drawers"), DRAWERS)
    assert (drawers(two) / ".DS_Store").read_bytes() == b"y"
    assert not (two / "Kitchen").exists()


@pytest.mark.parametrize("target, reason", [
    ("Home / Kitchen / Lid rack", "Already exists"),  # a model folder is no level to merge with
    ("", "Empty path"),
])
def test_what_is_not_merged(inner, target, reason):
    assert relocation_status(inner, INNER, target) == ("", reason)


@pytest.mark.parametrize("failing_call", [1, 2, 3])
def test_failed_merge_changes_nothing(inner, monkeypatch, failing_call):
    """DEP-22, LIB-16: the entries moved so far go back."""
    before = tree(inner)
    real = categories._rename
    calls = []

    def rename(source, target):
        calls.append(source)
        if len(calls) == failing_call:
            raise PermissionError(13, "Permission denied")
        real(source, target)

    monkeypatch.setattr(categories, "_rename", rename)
    with pytest.raises(RenameRefused, match="Permission denied"):
        relocate_level(inner, INNER, DRAWERS)
    assert tree(inner) == before


# --- the panel on the overview (DEP-08, DEP-14) -------------------------------------------------------------

def rows(page):
    """The Categories page: (level, path in the button, address and text of the number)."""
    return re.findall(r'<td class="manage-name" style="--level: (\d+)">.*?data-path="([^"]*)".*?<td><a href="([^"]*)">([^<]*)</a>', page, re.DOTALL)


def test_the_categories_page(config_dir, library):
    """AC-CAT-23 (DEP-23, DEP-24): every level, in the order and with the numbers of the side bar."""
    make_model(library, "Home/Kitchen/Drawers/Handle")
    make_model(library, "Home/Kitchen/Lid rack")
    make_group(library, "Garden/Shelf", GROUP)
    make_model(library, "Garden/Shelf/Pot")
    make_model(library, "Garden/Hose clip")
    make_model(library, "Loose")
    page = client_for(config_dir, library).get("/categories").text
    assert rows(page) == [("0", "Garden", "/?cat=Garden", "1 model and 1 group"), ("0", "Home", "/?cat=Home", "2 models"),
                          ("1", "Home / Kitchen", "/?cat=Home%2FKitchen", "2 models"),
                          ("2", "Home / Kitchen / Drawers", "/?cat=Home%2FKitchen%2FDrawers", "1 model")]
    assert "Uncategorized" not in page and "<h1>Categories</h1>" in page


def test_the_categories_page_of_an_empty_library(config_dir, library):
    """DEP-23."""
    page = client_for(config_dir, library).get("/categories")
    assert page.status_code == 200 and "No categories yet." in page.text


def test_the_side_bar_leads_to_the_pages_for_managing(config_dir, library):
    """AC-OVR-34 (OVR-40): only what is there can be managed."""
    make_model(library, "Loose")
    client = client_for(config_dir, library)
    links = lambda query="": re.findall(r'<a class="icon-link manage" href="([^"]*)" aria-label="([^"]*)" title="([^"]*)">', client.get(f"/{query}").text)
    assert links() == []
    make_model(library, "Home/Hook")
    client.post("/rescan")
    for query in ("", "?kw=gone"):  # OVR-23: a selected keyword that nothing has any more
        assert links(query) == [("/categories", "Manage categories", "Manage categories")]
    make_model(library, "Home/Peg", keywords=["wall"])
    client.post("/rescan")
    both = [("/categories", "Manage categories", "Manage categories"), ("/keywords", "Manage keywords", "Manage keywords")]
    for query in ("", "?cat=Home", "?cat=Home&kw=wall"):
        page = client.get(f"/{query}").text
        assert links(query) == both
        assert "All keywords" not in page and "Rename or move" not in page


def place(old, new):
    """DEP-26: the page that the panel shows after saving."""
    return {"url": "/categories?" + urlencode({"was": old, "now": new})}


def test_rename_a_level_via_panel(client, shelf):
    """AC-CAT-17, AC-CAT-24, DEP-08, DEP-26, CAT-12: same model addresses, index updated without a rescan."""
    response = client.post("/categories/rename", data={"cat": "Home/Kitchen", "new_path": "Home / Cooking"})
    assert response.json() == place("Home/Kitchen", "Home/Cooking")
    page = html.unescape(client.get(response.json()["url"]).text)
    assert "“Home / Kitchen” is now “Home / Cooking”." in page
    assert ("1", "Home / Cooking") in [row[:2] for row in rows(page)] and "Home / Kitchen" not in [row[1] for row in rows(page)]
    overview = client.get("/?cat=Home/Cooking").text
    assert "Lid rack" in overview
    sidebar = client.get("/").text.split('class="categories"')[1].split("</nav>")[0]
    assert "cat=Home%2FCooking" in sidebar and sidebar.count("%2FKitchen\"") == 1  # only Replacements / Kitchen
    details = client.get(f"/models/{ID}").text
    assert str(shelf / "Home" / "Cooking" / "Lid rack") in details
    keywords = json.loads((shelf / "Home" / "Cooking" / "Lid rack" / "3dbutler.json").read_text())["keywords"]
    assert keywords == ["Kitchen"]  # CAT-12


def test_refusal_when_renaming_a_level_via_panel(client, shelf):
    (shelf / "Garden" / "Kitchen").mkdir()  # DEP-22: a name clash
    response = client.post("/categories/rename", data={"cat": "Home", "new_path": "Garden"})
    assert response.status_code == 400 and "exist in both" in response.json()["error"]
    assert (shelf / "Home").is_dir()


def test_a_category_is_a_button(http):
    """DEP-14, DEP-25: it opens the panel; the row shows the name, the button names the whole path."""
    page = http.get("/categories").text
    button, text = re.search(r'<button type="button" class="rename-category" data-level="Home/Kitchen/Drawers"([^>]*)>([^<]*)<svg data-icon="pencil"', page).groups()
    assert text == "Drawers" and 'data-path="Home / Kitchen / Drawers"' in button
    assert 'aria-label="Rename or move Home / Kitchen / Drawers" title="Rename or move Home / Kitchen / Drawers"' in button
    assert 'aria-haspopup="dialog"' in button and 'aria-expanded="false"' in button


@pytest.mark.parametrize("address", ["/?cat=Home", "/categories"])
def test_the_suggestions_and_the_script(http, address):
    """DEP-14 with DEP-06: the existing paths as suggestions; the panel's script."""
    page = http.get(address).text
    assert '<datalist id="category-paths">' in page and '<option value="Home / Kitchen / Drawers">' in page
    assert "category-panel.js" in page


def test_no_page_for_renaming_a_level(http):
    """DEP-14, Q-297: there is no page "Rename or move"."""
    assert http.get("/categories/rename?cat=Home%2FKitchen%2FDrawers").status_code == 405
    assert not (Path(app_module.__file__).parent / "templates" / "rename_category.html").exists()


def test_save_renames_and_names_the_new_place(http, deep_with_group):
    """AC-CAT-17: the answer names the page with both paths; the index follows without a rescan."""
    response = http.post("/categories/rename", data={"cat": "Home/Kitchen/Drawers",
                                                     "new_path": "Home / Kitchen / Drawer parts"})
    assert response.status_code == 200
    assert response.json() == place("Home/Kitchen/Drawers", "Home/Kitchen/Drawer parts")
    lib = http.app.state.butler.library()
    assert lib.get(HANDLE).path == ("Home", "Kitchen", "Drawer parts")
    assert (deep_with_group / "Home" / "Kitchen" / "Drawer parts" / "Handle").is_dir()


def test_save_moves_with_groups(http, deep_with_group):
    """DEP-09: a group in the level moves along and stays in the index."""
    response = http.post("/categories/rename", data={"cat": "Home", "new_path": "Archive / Home"})
    assert response.json() == place("Home", "Archive/Home")
    lib = http.app.state.butler.library()
    assert lib.get_group(GROUP).path == ("Archive", "Home")
    assert len(lib.get_group(GROUP).member_models) == 1
    assert Library(deep_with_group).get_group(GROUP).path == ("Archive", "Home")


def test_unchanged_path_saves_nothing(http, deep_with_group):
    response = http.post("/categories/rename", data={"cat": "Home/Kitchen/Drawers",
                                                     "new_path": "Home / Kitchen / Drawers"})
    assert response.json() == {"url": "/categories"}  # DEP-26: nothing to report
    assert (deep_with_group / "Home" / "Kitchen" / "Drawers" / "Handle").is_dir()


def test_refusal_when_saving_a_level(http, deep_with_group):
    """DEP-14: the server checks again; the reason is shown in the panel, nothing changes."""
    make_model(deep_with_group, "Kitchen/Drawers/Handle")  # DEP-22: a name clash
    response = http.post("/categories/rename", data={"cat": "Kitchen/Drawers", "new_path": "Home / Kitchen / Drawers"})
    assert response.status_code == 400 and "exist in both" in response.json()["error"]
    assert (deep_with_group / "Kitchen" / "Drawers").is_dir()


def test_level_missing_when_saving(http):
    response = http.post("/categories/rename", data={"cat": "Home/Garage", "new_path": "Home / Car"})
    assert response.status_code == 404 and "no longer exists" in response.json()["error"]


def test_insert_through_the_panel(insert_http, one_kitchen):
    """The page then names the new level; the index follows without a rescan, groups included."""
    status = insert_http.get("/categories/describe", params={"path": "Home / Kitchen / Drawers / Inner",
                                                      "level": "Home/Kitchen/Drawers"}).json()
    assert status == {"text": "Move", "error": None}
    response = insert_http.post("/categories/rename", data={"cat": "Home/Kitchen/Drawers",
                                                     "new_path": "Home / Kitchen / Drawers / Inner"})
    assert response.json() == place("Home/Kitchen/Drawers", "Home/Kitchen/Drawers/Inner")
    lib = insert_http.app.state.butler.library()
    assert lib.get(HANDLE).path == (*DRAWERS, "Inner")
    assert lib.get_group(GROUP).path == (*DRAWERS, "Inner") and len(lib.get_group(GROUP).member_models) == 1
    assert len(lib.models) == len(Library(one_kitchen).models)


def test_merge_through_the_panel(config_dir, two):
    """The page then names the merged level; the index follows without a rescan, groups included."""
    make_group(two, "Kitchen/Drawers/Knob set", GROUP)
    make_model(two, "Kitchen/Drawers/Knob set/Round")
    http = client_for(config_dir, two)
    status = http.get("/categories/describe", params={"path": "Home / Kitchen / Drawers", "level": "Kitchen/Drawers"})
    assert status.json() == {"text": "Merge", "error": None}
    response = http.post("/categories/rename", data={"cat": "Kitchen/Drawers", "new_path": "Home / Kitchen / Drawers"})
    assert response.json() == place("Kitchen/Drawers", "Home/Kitchen/Drawers")
    lib = http.app.state.butler.library()
    assert lib.get(OLD).path == DRAWERS and lib.get(HANDLE).path == DRAWERS
    assert lib.get_group(GROUP).path == DRAWERS and len(lib.get_group(GROUP).member_models) == 1
    assert len(lib.models) == len(Library(two).models)
    assert "cat=Kitchen" not in http.get("/").text.split('class="categories"')[1].split("</nav>")[0]


# --- merging levels (DEP-22) --------------------------------------------------------------------------------

def test_merging_levels_joins_their_notes(library):
    """DEP-22: a note in both levels is no name clash."""
    for level, name in (("One", "a.txt"), ("Two", "b.txt")):
        make_model(library, f"{level}/Model {level}")
        (library / level / name).write_bytes(b"x")
        ignore_files(library / level, [name])
    relocate_level(library, ["One"], ["Two"])
    assert not (library / "One").exists() and ignored_files(library / "Two") == {"a.txt", "b.txt"}
    assert scan_library(library).problems == []
