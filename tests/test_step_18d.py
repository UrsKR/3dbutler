"""Step 18d: renaming and moving a level in a panel below the result heading (SPEC-048 DEP-14, DEP-15; AC-12,
AC-13). The panel in the browser is tested in tests/ui/test_ui_18d.py."""

import json
import re
from pathlib import Path

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.categories import relocation_status
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web import app as app_module
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
HANDLE = "9a1e0c6e-0000-4000-8000-000000001841"
GROUP = "9a1e0c6e-0000-4000-8000-000000001842"
DRAWERS = ("Home", "Kitchen", "Drawers")


def group_record(folder, id_, title):
    folder.mkdir(parents=True)
    (folder / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": id_, "title": title, "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")


@pytest.fixture
def deep(library):
    """AC-12: "Handle" and two more in Home / Kitchen / Drawers; "Lid rack" in Home / Kitchen; a group "Set" in
    Home, a file notes.txt in Home."""
    make_model(library, "Home/Kitchen/Drawers/Handle", id=HANDLE)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Drawers/Small/Pull")
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Kitchen/Drawers/Old handle")
    group_record(library / "Home" / "Set", GROUP, "Set")
    make_model(library, "Home/Set/Part")
    (library / "Home" / "notes.txt").write_text("a file", encoding="utf-8")
    return library


@pytest.fixture
def http(config_dir, deep):
    save_settings(config_dir, Settings(deep))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


# --- the short line (DEP-15, AC-13) -----------------------------------------------------------------

def test_operation_only(deep):
    """AC-13: only what saving will do."""
    assert relocation_status(deep, DRAWERS, "Home / Kitchen / Drawers") == ("No change", None)
    assert relocation_status(deep, DRAWERS, "Home / Kitchen / Drawer parts") == ("Rename", None)
    assert relocation_status(deep, DRAWERS, "home / kitchen / drawers") == ("Rename", None)  # change of case
    assert relocation_status(deep, DRAWERS, "Home / Drawers") == ("Move", None)
    assert relocation_status(deep, DRAWERS, "Archive / Drawer parts") == ("Move", None)
    assert relocation_status(deep, DRAWERS, "Drawers") == ("Move", None)


@pytest.mark.parametrize("path, reason", [
    ("Home / Kitchen / Lid rack", "Already exists"),  # a model folder (since step 18g a level is merged with)
    ("", "Empty path"),
    ("  ", "Empty path"),
    ("Home // Drawers", "Empty level"),
    ("Home / Kitchen / Lid rack / Drawers", "Model folder in path"),
    ("Home / Set / Drawers", "Group folder in path"),
    ("Home / notes.txt / Drawers", "File in path"),
    ("Home / ...", "Unusable name"),
    ("... / Drawers", "Unusable name"),
])
def test_short_reasons(deep, path, reason):
    """AC-13, DEP-15: a short reason instead of the long one of the forms."""
    assert relocation_status(deep, DRAWERS, path) == ("", reason)


def test_level_removed_meanwhile(deep):
    """DEP-15: "No longer exists"."""
    assert relocation_status(deep, ("Home", "Garage"), "Home / Car") == ("", "No longer exists")


def test_describe_endpoint_for_a_level(http):
    """DEP-15: the panel asks with the level it renames or moves."""
    get = lambda path: http.get("/categories/describe", params={"path": path, "level": "Home/Kitchen/Drawers"}).json()
    assert get("Home / Drawers") == {"text": "Move", "error": None}
    assert get("Home / Kitchen / Drawers / Inner") == {"text": "Move", "error": None}  # DEP-20: inserts
    assert get("Kitchen / Drawers") == {"text": "Merge", "error": None}  # DEP-22
    assert http.get("/categories/describe", params={"path": "Home / Car", "level": "Home/Garage"}).json() == {
        "text": "", "error": "No longer exists"}


def test_forms_keep_the_long_line(http):
    """Q-299: without a level, the line of the other forms stays as it was."""
    assert http.get("/categories/describe", params={"path": "Home / Attic"}).json() == {
        "text": "Existing: Home. New: Attic.", "error": None}


# --- the pen icon and the panel's data (DEP-14) ------------------------------------------------------

def test_pen_icon_is_a_button(http):
    """DEP-14: a button that opens the panel, for every selected level, not for "Uncategorized"."""
    page = http.get("/?cat=Home%2FKitchen%2FDrawers").text
    button = re.search(r'<button type="button" class="rename-category"[^>]*>', page).group(0)
    assert 'data-level="Home/Kitchen/Drawers"' in button
    assert 'data-path="Home / Kitchen / Drawers"' in button
    assert 'aria-label="Rename or move Home / Kitchen / Drawers"' in button
    assert 'aria-haspopup="dialog"' in button and 'aria-expanded="false"' in button
    assert 'class="rename-category"' not in http.get("/?cat=Home%2FKitchen&direct=1").text
    assert 'class="rename-category"' not in http.get("/").text


def test_overview_offers_the_suggestions_and_the_script(http):
    """DEP-14 with DEP-06: the existing paths as suggestions; the panel's script."""
    page = http.get("/?cat=Home").text
    assert '<datalist id="category-paths">' in page and '<option value="Home / Kitchen / Drawers">' in page
    assert "category-panel.js" in page


def test_the_page_is_removed(http):
    """DEP-14, Q-297: no page "Rename or move" any more."""
    assert http.get("/categories/rename?cat=Home%2FKitchen%2FDrawers").status_code == 405
    assert not (Path(app_module.__file__).parent / "templates" / "rename_category.html").exists()


# --- saving (DEP-14 with DEP-08 to DEP-10) -----------------------------------------------------------

def test_save_renames_and_names_the_new_place(http, deep):
    """AC-12: the answer names the overview of the level at its new place; the index follows without a rescan."""
    response = http.post("/categories/rename", data={"cat": "Home/Kitchen/Drawers",
                                                     "new_path": "Home / Kitchen / Drawer parts"})
    assert response.status_code == 200
    assert response.json() == {"url": "/?cat=Home%2FKitchen%2FDrawer+parts"}
    lib = http.app.state.butler.library()
    assert lib.get(HANDLE).path == ("Home", "Kitchen", "Drawer parts")
    assert (deep / "Home" / "Kitchen" / "Drawer parts" / "Handle").is_dir()


def test_save_moves_with_groups(http, deep):
    """DEP-09: a group in the level moves along and stays in the index."""
    response = http.post("/categories/rename", data={"cat": "Home", "new_path": "Archive / Home"})
    assert response.json() == {"url": "/?cat=Archive%2FHome"}
    lib = http.app.state.butler.library()
    assert lib.get_group(GROUP).path == ("Archive", "Home")
    assert len(lib.get_group(GROUP).member_models) == 1
    assert Library(deep).get_group(GROUP).path == ("Archive", "Home")


def test_unchanged_path_saves_nothing(http, deep):
    response = http.post("/categories/rename", data={"cat": "Home/Kitchen/Drawers",
                                                     "new_path": "Home / Kitchen / Drawers"})
    assert response.json() == {"url": "/?cat=Home%2FKitchen%2FDrawers"}
    assert (deep / "Home" / "Kitchen" / "Drawers" / "Handle").is_dir()


def test_refusal_when_saving(http, deep):
    """DEP-14: the server checks again; the reason is shown in the panel, nothing changes."""
    make_model(deep, "Kitchen/Drawers/Handle")  # DEP-22: a name clash
    response = http.post("/categories/rename", data={"cat": "Kitchen/Drawers", "new_path": "Home / Kitchen / Drawers"})
    assert response.status_code == 400 and "exist in both" in response.json()["error"]
    assert (deep / "Kitchen" / "Drawers").is_dir()


def test_level_missing_when_saving(http):
    response = http.post("/categories/rename", data={"cat": "Home/Garage", "new_path": "Home / Car"})
    assert response.status_code == 404 and "no longer exists" in response.json()["error"]
