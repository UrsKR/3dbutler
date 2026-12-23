"""Step 18g: merging levels (SPEC-048 DEP-22; AC-22, AC-23, Q-312, Q-313). In the browser: tests/ui/test_ui_18d.py."""

import json

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler import categories
from threedbutler.categories import RenameRefused, relocate_level, relocation_status
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
HANDLE = "9a1e0c6e-0000-4000-8000-0000000018a1"
OLD = "9a1e0c6e-0000-4000-8000-0000000018a2"
GROUP = "9a1e0c6e-0000-4000-8000-0000000018a3"
INNER = ("Home", "Kitchen", "Drawers", "Inner")
DRAWERS = ("Home", "Kitchen", "Drawers")


def tree(root):
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in sorted(root.rglob("*"))}


@pytest.fixture
def inner(library):
    """AC-22: Home / Kitchen / Drawers holds only the level Inner with "Handle" and "Knob"."""
    make_model(library, "Home/Kitchen/Drawers/Inner/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Inner/Knob")
    make_model(library, "Home/Kitchen/Lid rack")
    return library


@pytest.fixture
def two(library):
    """AC-23: Kitchen / Drawers with "Old handle"; Home / Kitchen / Drawers with "Handle"."""
    make_model(library, "Kitchen/Drawers/Old handle", id=OLD)
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    return library


def drawers(root):
    return root / "Home" / "Kitchen" / "Drawers"


def test_merge_removes_a_level(inner):
    """AC-22: the reverse of inserting a level (DEP-20)."""
    assert relocation_status(inner, INNER, "Home / Kitchen / Drawers") == ("Merge", None)
    target = relocate_level(inner, INNER, DRAWERS)
    assert target == drawers(inner)
    assert sorted(p.name for p in drawers(inner).iterdir()) == ["Handle", "Knob"]
    assert Library(inner).get(HANDLE).path == DRAWERS


def test_merge_two_levels(two):
    """AC-23 without the clash; the levels left empty are removed (DEP-10)."""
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
    """AC-23: the line names the clash; nothing changes."""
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
    """D-5 files: the level's own are deleted."""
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
def test_failure_changes_nothing(inner, monkeypatch, failing_call):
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


# --- through the panel (DEP-14) ----------------------------------------------------------------------

def test_merge_through_the_panel(config_dir, two):
    """The overview then shows the merged level; the index follows without a rescan, groups included."""
    group = two / "Kitchen" / "Drawers" / "Knob set"
    group.mkdir()
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Knob set", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    make_model(two, "Kitchen/Drawers/Knob set/Round")
    save_settings(config_dir, Settings(two))
    http = TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)
    status = http.get("/categories/describe", params={"path": "Home / Kitchen / Drawers", "level": "Kitchen/Drawers"})
    assert status.json() == {"text": "Merge", "error": None}
    response = http.post("/categories/rename", data={"cat": "Kitchen/Drawers", "new_path": "Home / Kitchen / Drawers"})
    assert response.json() == {"url": "/?cat=Home%2FKitchen%2FDrawers"}
    lib = http.app.state.butler.library()
    assert lib.get(OLD).path == DRAWERS and lib.get(HANDLE).path == DRAWERS
    assert lib.get_group(GROUP).path == DRAWERS and len(lib.get_group(GROUP).member_models) == 1
    assert len(lib.models) == len(Library(two).models)
    assert "cat=Kitchen" not in http.get("/").text.split('class="categories"')[1].split("</nav>")[0]
