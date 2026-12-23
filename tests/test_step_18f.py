"""Step 18f: inserting levels below a level (SPEC-048 DEP-20; AC-20, Q-310). In the browser: tests/ui/test_ui_18d.py."""

import json

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import categories
from threedbutler.categories import RenameRefused, relocate_level, relocation_status
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
HANDLE = "9a1e0c6e-0000-4000-8000-0000000018f6"
GROUP = "9a1e0c6e-0000-4000-8000-0000000018f7"
DRAWERS = ("Home", "Kitchen", "Drawers")


@pytest.fixture
def deep(library):
    """AC-20: Home / Kitchen / Drawers with "Handle", "Knob" and the level Small with "Pull"; "Lid rack" next to it."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Drawers/Small/Pull")
    make_model(library, "Home/Kitchen/Lid rack")
    return library


def tree(root):
    """Folders and files with their contents; folder timestamps change when a step is undone."""
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in sorted(root.rglob("*"))}


def drawers(root):
    return root / "Home" / "Kitchen" / "Drawers"


def test_insert_one_level(deep):
    """AC-20: everything moves into the new level; the old level keeps its place and holds only the new one."""
    before = snapshot(drawers(deep))
    target = relocate_level(deep, DRAWERS, (*DRAWERS, "Inner"))
    assert target == drawers(deep) / "Inner"
    assert [p.name for p in drawers(deep).iterdir()] == ["Inner"]
    assert snapshot(target) == before
    assert (deep / "Home" / "Kitchen" / "Lid rack").is_dir()
    assert Library(deep).get(HANDLE).path == (*DRAWERS, "Inner")


def test_insert_several_levels_in_any_spelling(deep):
    """The old level is found regardless of case and keeps its name; the new levels are named as typed (LIB-05)."""
    target = relocate_level(deep, DRAWERS, ("home", "KITCHEN", "drawers", "Old", "Parts"))
    assert target == drawers(deep) / "Old" / "Parts"
    assert [p.name for p in drawers(deep).iterdir()] == ["Old"]
    assert (target / "Handle").is_dir() and (target / "Small" / "Pull").is_dir()


def test_inserted_level_may_repeat_a_name_inside(deep):
    """DEP-20: a subfolder whose name matches an added level moves along; the added level is new."""
    target = relocate_level(deep, DRAWERS, (*DRAWERS, "Small", "Inner"))
    assert target == drawers(deep) / "Small" / "Inner"
    assert (target / "Small" / "Pull").is_dir() and (target / "Handle").is_dir()
    assert [p.name for p in drawers(deep).iterdir()] == ["Small"]
    assert [p.name for p in (drawers(deep) / "Small").iterdir()] == ["Inner"]


def test_insert_below_the_first_level(deep):
    target = relocate_level(deep, ("Home",), ("Home", "Rooms"))
    assert (target / "Kitchen" / "Drawers" / "Handle").is_dir()
    assert sorted(p.name for p in deep.iterdir()) == ["Home"]


def test_inserting_is_described_as_a_move(deep):
    """DEP-20, DEP-15: "Move"; "Inside itself" is no longer shown."""
    assert relocation_status(deep, DRAWERS, "Home / Kitchen / Drawers / Inner") == ("Move", None)
    assert relocation_status(deep, DRAWERS, "Home / Kitchen / Drawers / Small / Inner") == ("Move", None)
    assert relocation_status(deep, DRAWERS, "Home / Kitchen / Drawers / Handle / Inner") == ("Move", None)
    assert relocation_status(deep, DRAWERS, "Home / Kitchen / Drawers / ...") == ("", "Unusable name")
    assert relocation_status(deep, DRAWERS, "Home / Kitchen / Drawers // Inner") == ("", "Empty level")


@pytest.mark.parametrize("failing_call", [1, 2])
def test_failure_changes_nothing(deep, monkeypatch, failing_call):
    """AC-20, LIB-16: if the folder cannot be renamed or moved in, the steps before are undone."""
    before = tree(deep)
    real = categories._rename
    calls = []

    def rename(source, target):
        calls.append((source, target))
        if len(calls) == failing_call:
            raise PermissionError(13, "Permission denied")
        real(source, target)

    monkeypatch.setattr(categories, "_rename", rename)
    with pytest.raises(RenameRefused, match="Permission denied"):
        relocate_level(deep, DRAWERS, (*DRAWERS, "Old", "Inner"))
    assert tree(deep) == before
    assert sorted(p.name for p in (deep / "Home" / "Kitchen").iterdir()) == ["Drawers", "Lid rack"]


def test_failure_when_creating_a_level_changes_nothing(deep, monkeypatch):
    before = tree(deep)
    real_mkdir = type(deep).mkdir

    def mkdir(self, *args, **kwargs):
        if self.name == "Old":
            raise PermissionError(13, "Permission denied")
        return real_mkdir(self, *args, **kwargs)

    monkeypatch.setattr(type(deep), "mkdir", mkdir)
    with pytest.raises(RenameRefused, match="Permission denied"):
        relocate_level(deep, DRAWERS, (*DRAWERS, "Old", "Inner"))
    monkeypatch.undo()
    assert tree(deep) == before


# --- through the panel (DEP-14) ----------------------------------------------------------------------

@pytest.fixture
def http(config_dir, deep):
    group = drawers(deep) / "Knob set"
    group.mkdir()
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Knob set", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    make_model(deep, "Home/Kitchen/Drawers/Knob set/Round")
    save_settings(config_dir, Settings(deep))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def test_insert_through_the_panel(http, deep):
    """The overview then shows the new level; the index follows without a rescan, groups included."""
    status = http.get("/categories/describe", params={"path": "Home / Kitchen / Drawers / Inner",
                                                      "level": "Home/Kitchen/Drawers"}).json()
    assert status == {"text": "Move", "error": None}
    response = http.post("/categories/rename", data={"cat": "Home/Kitchen/Drawers",
                                                     "new_path": "Home / Kitchen / Drawers / Inner"})
    assert response.json() == {"url": "/?cat=Home%2FKitchen%2FDrawers%2FInner"}
    lib = http.app.state.butler.library()
    assert lib.get(HANDLE).path == (*DRAWERS, "Inner")
    assert lib.get_group(GROUP).path == (*DRAWERS, "Inner") and len(lib.get_group(GROUP).member_models) == 1
    assert len(lib.models) == len(Library(deep).models)
