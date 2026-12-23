"""Step 18c: renaming and moving any level (SPEC-048 DEP-08, DEP-09, DEP-10; AC-7, AC-8). Since step 18d this is
done in a panel: tests/test_step_18d.py and tests/ui/test_ui_18d.py."""

import pytest
from conftest import make_model, snapshot

from threedbutler.categories import RenameRefused, relocate_level

HANDLE = "9a1e0c6e-0000-4000-8000-000000001831"


@pytest.fixture
def deep(library):
    """AC-7: "Handle" and two more in Home / Kitchen / Drawers; "Lid rack" in Home / Kitchen."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Drawers/Small/Pull")
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Kitchen/Drawers/Old handle")
    return library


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


# The description, the pages and saving through the panel: tests/test_step_18d.py (DEP-14, DEP-15).
