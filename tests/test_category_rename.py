"""Step 2j: renaming a category or subcategory (SPEC-017 CAT-06, CAT-10; SPEC-001 LIB-16;
decisions D-6 to D-9 of SPEC-017)."""

import json

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import categories
from threedbutler.categories import RenameRefused, rename_category
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def shelf(library):
    """Home/Kitchen with a model, Replacements/Kitchen, Garden, a model without category."""
    make_model(library, "Home/Kitchen/Lid rack", id=ID, keywords=["Kitchen"])
    make_model(library, "Home/Desk organizer")
    make_model(library, "Replacements/Kitchen/Knob")
    make_model(library, "Garden/Hose clip")
    make_model(library, "Loose")
    return library


# --- renaming (CAT-06, D-7 to D-9) ----------------------------------------------------------------

def test_rename_subcategory(shelf):
    """AC-10, CAT-10."""
    before = (shelf / "Home" / "Kitchen" / "Lid rack" / "3dbutler.json").read_bytes()
    assert rename_category(shelf, "Home", "Kitchen", "Cooking") == shelf / "Home" / "Cooking"
    assert (shelf / "Home" / "Cooking" / "Lid rack" / "3dbutler.json").read_bytes() == before
    assert not (shelf / "Home" / "Kitchen").exists()
    assert (shelf / "Replacements" / "Kitchen" / "Knob").is_dir()


def test_rename_category(shelf):
    assert rename_category(shelf, "home", None, "House") == shelf / "House"
    assert (shelf / "House" / "Kitchen" / "Lid rack").is_dir() and not (shelf / "Home").exists()


def test_naming_rule(shelf):
    """LIB-05."""
    assert rename_category(shelf, "Garden", None, " Garden: Tools ") == shelf / "Garden- Tools"


def test_change_of_case(shelf):
    """AC-12."""
    assert rename_category(shelf, "Garden", None, "GARDEN") == shelf / "GARDEN"
    assert sorted(p.name for p in shelf.iterdir()) == ["GARDEN", "Home", "Loose", "Replacements"]


def test_unchanged_name(shelf):
    before = snapshot(shelf)
    assert rename_category(shelf, "Garden", None, "Garden") == shelf / "Garden"
    assert snapshot(shelf) == before


def refused(root, category, subcategory, new_name, text):
    before = snapshot(root)
    with pytest.raises(RenameRefused) as caught:
        rename_category(root, category, subcategory, new_name)
    assert text in str(caught.value)
    assert snapshot(root) == before


def test_merging_unless_names_clash(shelf):
    """AC-11, D-7; since SPEC-048 step 18g an existing level is merged with, unless names clash (DEP-22)."""
    (shelf / "Garden" / "Kitchen").mkdir()
    refused(shelf, "Home", None, "garden", "Kitchen exist in both")
    (shelf / "Home" / "Storage").mkdir()
    assert rename_category(shelf, "Home", "Kitchen", "storage") == shelf / "Home" / "Storage"
    assert (shelf / "Home" / "Storage" / "Lid rack").is_dir() and not (shelf / "Home" / "Kitchen").exists()


def test_name_of_model_folder_or_file(shelf):
    """D-7: anything else at that level."""
    refused(shelf, "Home", None, "loose", "already exists")
    (shelf / "notes.txt").write_text("x")
    refused(shelf, "Home", None, "Notes.txt", "already exists")
    refused(shelf, "Home", "Kitchen", "desk organizer", "already exists")


def test_unusable_name(shelf):
    refused(shelf, "Home", None, "...", "usable")
    refused(shelf, "Home", None, "  ", "usable")


def test_missing_or_not_a_category(shelf):
    """D-7: gone, or a model folder rather than a category."""
    refused(shelf, "Attic", None, "Loft", "no longer exists")
    refused(shelf, "Home", "Pantry", "Larder", "no longer exists")
    refused(shelf, "Loose", None, "Tight", "no longer exists")
    refused(shelf, "Home", "Desk organizer", "Desk", "no longer exists")


def test_failure_changes_nothing(shelf, monkeypatch):
    """D-8."""
    def fail(source, target):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(categories, "_rename", fail)
    refused(shelf, "Home", None, "House", "Permission denied")


# --- pages (D-6, D-9) --------------------------------------------------------------------------------

@pytest.fixture
def client(config_dir, shelf):
    save_settings(config_dir, Settings(shelf))
    return TestClient(create_app(config_dir), base_url=BASE)


def test_overview_offers_rename(client):
    """D-6; SPEC-048 DEP-08, DEP-14: a pen icon for every level, which opens the panel."""
    assert 'data-level="Home"' in client.get("/?cat=Home").text
    page = client.get("/?cat=Home&sub=Kitchen").text
    assert 'data-level="Home/Kitchen"' in page
    # D-6: a pen icon, named for screen readers and as tooltip, no visible text
    assert 'aria-label="Rename or move Home / Kitchen" title="Rename or move Home / Kitchen"' in page and "<svg" in page
    assert ">Rename or move Home / Kitchen<" not in page
    assert 'class="rename-category"' not in client.get("/").text
    assert 'class="rename-category"' not in client.get("/?nocat=1").text
    assert 'class="rename-category"' not in client.get("/?cat=Home&nosub=1").text


def test_rename_via_panel(client, shelf):
    """AC-10, D-9: same model addresses, index updated without a rescan; old addresses with cat and sub."""
    response = client.post("/categories/rename", data={"cat": "Home", "sub": "Kitchen", "new_path": "Home / Cooking"})
    assert response.json() == {"url": "/?cat=Home%2FCooking"}  # SPEC-048 DEP-02, DEP-14
    overview = client.get("/?cat=Home&sub=Cooking").text
    assert "Lid rack" in overview
    sidebar = client.get("/").text.split('class="categories"')[1].split("</nav>")[0]
    assert "cat=Home%2FCooking" in sidebar and sidebar.count("%2FKitchen\"") == 1  # only Replacements / Kitchen
    details = client.get(f"/models/{ID}").text
    assert str(shelf / "Home" / "Cooking" / "Lid rack") in details
    keywords = json.loads((shelf / "Home" / "Cooking" / "Lid rack" / "3dbutler.json").read_text())["keywords"]
    assert keywords == ["Kitchen"]  # CAT-12


def test_refusal_via_panel(client, shelf):
    (shelf / "Garden" / "Kitchen").mkdir()  # SPEC-048 DEP-22: a name clash
    response = client.post("/categories/rename", data={"cat": "Home", "new_path": "Garden"})
    assert response.status_code == 400 and "exist in both" in response.json()["error"]
    assert (shelf / "Home").is_dir()
