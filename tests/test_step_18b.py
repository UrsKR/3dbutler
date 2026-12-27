"""Step 18b: adding with category paths of any depth (DEP-06, DEP-11, DEP-12)."""

import re
import time
from pathlib import Path

import pytest
from conftest import client_for, make_model, put

from threedbutler.bulk_import import preview_bulk
from threedbutler.category_paths import propose_path
from threedbutler.folder_import import preview_folder

RACK = "9a1e0c6e-0000-4000-8000-000000001811"


@pytest.fixture
def kitchen(library):
    """AC-CAT-08: "Lid rack" and "Pot stand" in Home / Kitchen."""
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Kitchen/Pot stand")
    return library


@pytest.fixture
def http(config_dir, kitchen):
    return client_for(config_dir, kitchen)


# --- the proposal of one imported folder (DEP-12) ------------------------------------------------

@pytest.mark.parametrize(("rel", "proposed"), [
    ("Downloads/Printables/Home/Kitchen/Lid rack", ("Printables", "Home", "Kitchen")),
    ("Documents/3D Models/Home/Kitchen/Lid rack", ("Home", "Kitchen")),
    ("Downloads/Lid rack", ()),
    ("Desktop/Kitchen/Lid rack", ("Kitchen",)),
    ("STUFF/stl/Kitchen/Lid rack", ("Kitchen",)),
    ("Lid rack", ()),
])
def test_proposal_ends_below_a_stop_folder(tmp_path, rel, proposed):
    """AC-ADD-12 (DEP-12, Q-294): stop folders by name, ignoring case, and the home folder."""
    home = tmp_path / "home"
    assert propose_path(home / rel, home=home) == proposed


def test_proposal_without_stop_folder_goes_to_the_top(tmp_path):
    """AC-ADD-12 (DEP-12): /data/archive/Lid rack proposes data / archive."""
    assert propose_path(Path("/data/archive/Lid rack"), home=tmp_path) == ("data", "archive")


def test_proposal_is_at_least_two_levels(tmp_path):
    """DEP-12, Q-294: the two folders above, when no stop folder is among them."""
    home = tmp_path / "home"
    assert propose_path(home / "Projects" / "Home" / "Kitchen" / "Lid rack", home=home)[-2:] == ("Home", "Kitchen")


def test_preview_of_one_folder_uses_the_proposal(kitchen, tmp_path, monkeypatch):
    """DEP-12: the import preview shows the proposed path; existing levels are marked."""
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))
    source = put(tmp_path / "home/Downloads/Printables/Home/Kitchen/Lid rack 2", "lid.stl")
    preview = preview_folder(kitchen, source)
    assert preview.path == ("Printables", "Home", "Kitchen")
    preview = preview_folder(kitchen, source, category="home / kitchen / Lids")
    assert preview.path == ("home", "kitchen", "Lids")
    assert preview.target == kitchen / "Home" / "Kitchen" / "Lids" / "Lid rack 2"


def test_import_folder_page_has_one_path_field(http, kitchen, tmp_path, monkeypatch):
    """DEP-06: the preview shows the path in one field, with the description below it (DEP-13)."""
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))
    source = put(tmp_path / "home/Documents/Home/Kitchen/Lid rack 2", "lid.stl")
    page = http.get("/models/import-folder", params={"path": str(source)}).text
    assert 'name="subcategory"' not in page
    assert re.search(r'<input id="category" name="category" value="Home / Kitchen"', page)
    assert "Existing: Home / Kitchen." in page
    response = http.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Lid rack 2", "category": "Home / Kitchen / Lids"},
        follow_redirects=False)
    assert response.status_code == 303
    assert (kitchen / "Home" / "Kitchen" / "Lids" / "Lid rack 2" / "lid.stl").is_file()


# --- the list of Add folder (DEP-11) -----------------------------------------------------------

def test_list_has_whole_paths_and_no_group_rows(kitchen, tmp_path):
    """AC-ADD-20 (DEP-11, Q-292, Q-293)."""
    source = tmp_path / "source"
    put(source / "Home/Slatwall/Shelf/Hook", "hook.stl")
    put(source / "Home/Slatwall/Shelf/Bracket", "bracket.stl")
    put(source / "A/B/C/D/Deep", "deep.stl")
    preview = preview_bulk(kitchen, source)
    assert [(c.relative, c.path) for c in preview.candidates] == [
        ("A/B/C/D/Deep", ("A", "B", "C", "D")),
        ("Home/Slatwall/Shelf/Bracket", ("Home", "Slatwall", "Shelf")),
        ("Home/Slatwall/Shelf/Hook", ("Home", "Slatwall", "Shelf"))]
    assert preview.skipped == []


def test_list_category_for_all_takes_a_path(kitchen, tmp_path):
    """DEP-06: "Category for all" is one path field."""
    source = tmp_path / "source"
    put(source / "a", "a.stl")
    put(source / "x/y/z/b", "b.stl")
    preview = preview_bulk(kitchen, source, category="Imports / 2026 / December")
    assert {c.path for c in preview.candidates} == {("Imports", "2026", "December")}


def test_list_import_creates_deep_paths(http, kitchen, tmp_path):
    """DEP-11: the import creates the whole path."""
    source = tmp_path / "source"
    put(source / "A/B/C/D/Deep", "deep.stl")
    http.post("/models/bulk-import", data={"path": str(source), "selected": "A/B/C/D/Deep"})
    for _ in range(200):
        if "Import finished" in http.get("/models/bulk-import/progress").text:
            break
        time.sleep(0.05)
    assert (kitchen / "A" / "B" / "C" / "D" / "Deep" / "deep.stl").is_file()


def test_list_page_has_one_path_column(http, tmp_path):
    """DEP-06, DEP-11: one column "Category" with the path; one field for all."""
    source = tmp_path / "source"
    put(source / "Home/Slatwall/Shelf/Hook", "hook.stl")
    put(source / "Other", "o.stl")
    page = http.get("/models/import-folder", params={"path": str(source)}).text
    assert 'name="subcategory"' not in page
    assert "<td>Home / Slatwall / Shelf</td>" in page
