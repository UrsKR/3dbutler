"""Step 18c: renaming and moving any level (SPEC-048 DEP-08, DEP-09, DEP-10, DEP-13; AC-7, AC-8, AC-11).
The page in the browser is tested in tests/ui/test_ui_18c.py."""

import json
import re

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.categories import RenameRefused, describe_relocation, relocate_level
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
HANDLE = "9a1e0c6e-0000-4000-8000-000000001831"
GROUP = "9a1e0c6e-0000-4000-8000-000000001832"


@pytest.fixture
def deep(library):
    """AC-7: "Handle" and two more in Home / Kitchen / Drawers; "Lid rack" in Home / Kitchen."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Drawers/Small/Pull")
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Kitchen/Drawers/Old handle")
    return library


@pytest.fixture
def http(config_dir, deep):
    save_settings(config_dir, Settings(deep))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


DRAWERS = ("Home", "Kitchen", "Drawers")


# --- renaming and moving (DEP-08, DEP-09, DEP-10) ---------------------------------------------------

def test_rename_a_third_level(deep):
    """AC-7 (DEP-08): the folder is renamed; everything in it keeps its place below."""
    target = relocate_level(deep, DRAWERS, ("Home", "Kitchen", "Drawer Parts"))
    assert target == deep / "Home" / "Kitchen" / "Drawer Parts"
    assert (target / "Handle" / "3dbutler.json").is_file() and (target / "Small" / "Pull").is_dir()
    assert not (deep / "Home" / "Kitchen" / "Drawers").exists()


def test_move_a_level_with_everything_in_it(deep):
    """AC-8 (DEP-09): Kitchen / Drawers to Home / Kitchen / Old drawers; the empty Kitchen is deleted (DEP-10)."""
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


def refused(root, old, new, text):
    before = snapshot(root)
    with pytest.raises(RenameRefused) as caught:
        relocate_level(root, old, new)
    assert text in str(caught.value)
    assert snapshot(root) == before


def test_target_that_exists_is_refused(deep):
    """AC-8 (DEP-09, Q-288): levels are never merged."""
    refused(deep, ("Kitchen", "Drawers"), DRAWERS, "already exists")
    refused(deep, DRAWERS, ("Home", "Kitchen", "lid rack"), "already exists")  # a model folder there (D-7)


def test_target_inside_itself_is_refused(deep):
    """DEP-09: a level cannot go into itself."""
    refused(deep, ("Home", "Kitchen"), ("Home", "Kitchen", "Drawers", "Kitchen"), "into itself")
    refused(deep, ("Home",), ("home", "Inner"), "into itself")


def test_empty_path_is_refused(deep):
    """DEP-09: a level cannot become the root."""
    refused(deep, DRAWERS, (), "cannot be empty")


def test_target_level_that_is_a_model_folder_is_refused(deep):
    """DEP-13 (server side): a level of the new path that is a model folder."""
    refused(deep, ("Kitchen", "Drawers"), ("Home", "Kitchen", "Lid rack", "Drawers"), "is a model folder")


def test_missing_level_is_refused(deep):
    refused(deep, ("Home", "Garage"), ("Home", "Shed"), "no longer exists")
    refused(deep, ("Home", "Kitchen", "Lid rack"), ("Home", "Kitchen", "Lids"), "no longer exists")  # a model


def test_unchanged_path_changes_nothing(deep):
    before = snapshot(deep)
    assert relocate_level(deep, DRAWERS, ("home", "kitchen", "Drawers")) == deep / "Home" / "Kitchen" / "Drawers"
    assert snapshot(deep) == before


def test_change_of_case_of_a_deep_level(deep):
    """CAT-06 AC-12 at any depth."""
    assert relocate_level(deep, DRAWERS, ("Home", "Kitchen", "DRAWERS")) == deep / "Home" / "Kitchen" / "DRAWERS"


# --- the description (DEP-13, AC-11) -----------------------------------------------------------------

def test_describe_rename_and_move(deep):
    """AC-11 (DEP-13)."""
    assert describe_relocation(deep, DRAWERS, "Home / Kitchen / Drawer parts", 3) == (
        "Renames Drawers to Drawer parts.", None)
    assert describe_relocation(deep, ("Kitchen", "Drawers"), "home / kitchen / Old drawers", 1) == (
        "Moves Drawers with 1 model into Home / Kitchen, as Old drawers.", None)
    assert describe_relocation(deep, ("Kitchen", "Drawers"), "Archive / Drawers", 1) == (
        "Moves Drawers with 1 model into Archive. New: Archive.", None)
    assert describe_relocation(deep, DRAWERS, "Drawers", 3) == (
        "Moves Drawers with 3 models to the first level.", None)
    assert describe_relocation(deep, DRAWERS, "Home / Kitchen / Drawers", 3) == ("No change.", None)


def test_describe_refusals(deep):
    """AC-11 (DEP-13): the reason, before saving."""
    text, error = describe_relocation(deep, DRAWERS, "Home / Kitchen / Drawers / Inner", 3)
    assert text == "" and "into itself" in error
    assert "already exists" in describe_relocation(deep, ("Kitchen", "Drawers"), "Home / Kitchen / Drawers", 1)[1]
    assert "cannot be empty" in describe_relocation(deep, DRAWERS, "", 3)[1]
    assert "empty level" in describe_relocation(deep, DRAWERS, "Home // Drawers", 3)[1]


# --- pages (DEP-08, DEP-13) --------------------------------------------------------------------------

def test_pen_icon_for_every_level(http):
    """DEP-08: offered for every selected level, not for "Uncategorized"."""
    page = http.get("/?cat=Home%2FKitchen%2FDrawers").text
    assert re.search(r'<a class="rename-category" href="/categories/rename\?cat=Home%2FKitchen%2FDrawers" '
                     r'aria-label="Rename or move Home / Kitchen / Drawers"', page)
    assert "/categories/rename" not in http.get("/?cat=Home%2FKitchen&direct=1").text


def test_page_has_the_whole_path(http):
    """DEP-08: one field with the level's whole path, suggestions and the description."""
    page = http.get("/categories/rename?cat=home%2Fkitchen%2Fdrawers").text
    assert "<h1>Rename or move Home / Kitchen / Drawers</h1>" in page
    assert re.search(r'<input id="new_path" name="new_path" value="Home / Kitchen / Drawers"[^>]* '
                     r'list="category-paths"', page)
    assert 'data-describe-level="Home/Kitchen/Drawers"' in page
    assert '<option value="Home / Kitchen">' in page
    assert http.get("/categories/rename?cat=Home%2FGarage").status_code == 404


def test_rename_via_page(http, deep):
    """AC-7 via the page; the overview shows the renamed level without a rescan (D-9)."""
    response = http.post("/categories/rename", data={"cat": "Home/Kitchen/Drawers",
                                                     "new_path": "Home / Kitchen / Drawer Parts"},
                         follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/?cat=Home%2FKitchen%2FDrawer+Parts"
    lib = http.app.state.butler.library()
    assert lib.get(HANDLE).path == ("Home", "Kitchen", "Drawer Parts")
    assert lib.get(HANDLE).directory == deep / "Home" / "Kitchen" / "Drawer Parts" / "Handle"


def test_move_via_page_keeps_groups(http, deep):
    """DEP-09 with groups: a group in the level moves along and stays in the index."""
    group = deep / "Kitchen" / "Drawers" / "Knob set"
    group.mkdir()
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Knob set", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    make_model(deep, "Kitchen/Drawers/Knob set/Round")
    http.post("/rescan", data={"next": "/"})
    http.post("/categories/rename", data={"cat": "Kitchen/Drawers", "new_path": "Home / Kitchen / Old drawers"})
    lib = http.app.state.butler.library()
    assert lib.get_group(GROUP).path == ("Home", "Kitchen", "Old drawers")
    assert len(lib.get_group(GROUP).member_models) == 1
    assert Library(deep).get_group(GROUP).path == ("Home", "Kitchen", "Old drawers")


def test_refusal_via_page(http, deep):
    response = http.post("/categories/rename", data={"cat": "Kitchen/Drawers", "new_path": "Home / Kitchen / Drawers"})
    assert response.status_code == 400 and 'role="alert"' in response.text and "already exists" in response.text
    assert 'value="Home / Kitchen / Drawers"' in response.text
    assert (deep / "Kitchen" / "Drawers").is_dir()


def test_describe_endpoint_for_a_level(http):
    """DEP-13: the page asks with the level it renames or moves; the count comes from the library."""
    data = http.get("/categories/describe", params={"path": "Home / Drawers", "level": "Home/Kitchen/Drawers"}).json()
    assert data == {"text": "Moves Drawers with 3 models into Home.", "error": None}
