"""Step 18b: adding with category paths of any depth (SPEC-048 DEP-06, DEP-07, DEP-10 to DEP-13; AC-5, AC-6,
AC-9, AC-10). The live description in the browser is tested in tests/ui/test_ui_18b.py."""

import io
import json
import re
import time
from pathlib import Path

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler.bulk_import import preview_bulk
from threedbutler.category_paths import PathRefused, describe_path, parse_levels, propose_path
from threedbutler.folder_import import preview_folder
from threedbutler.importer import UploadedFile, import_model
from threedbutler.library import Library
from threedbutler.moving import MoveRefused, move_model
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
RACK = "9a1e0c6e-0000-4000-8000-000000001811"
GROUP = "9a1e0c6e-0000-4000-8000-000000001812"


@pytest.fixture
def kitchen(library):
    """AC-5: "Lid rack" and "Pot stand" in Home / Kitchen."""
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Kitchen/Pot stand")
    return library


@pytest.fixture
def http(config_dir, kitchen):
    save_settings(config_dir, Settings(kitchen))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def folder(base: Path, rel: str, *files: str) -> Path:
    directory = base / rel
    directory.mkdir(parents=True, exist_ok=True)
    for name in files:
        (directory / name).write_bytes(STL_BYTES)
    return directory


# --- the path text (DEP-06, DEP-07) ------------------------------------------------------------

def test_parse_levels():
    """DEP-06: levels separated by "/", spaces around them ignored; empty means the root."""
    assert parse_levels(" Home /Kitchen/ Lids ") == ("Home", "Kitchen", "Lids")
    assert parse_levels("") == () and parse_levels("   ") == ()


@pytest.mark.parametrize("text", ["Home //Kitchen", "/Home", "Home/", "Home / / Kitchen"])
def test_empty_level_is_refused(text):
    """DEP-07: an empty level is refused with a message."""
    with pytest.raises(PathRefused, match="empty level"):
        parse_levels(text)


# --- moving and creating (DEP-06, DEP-07, DEP-10) -----------------------------------------------

def test_move_into_a_new_deeper_level(http, kitchen):
    """AC-5 (DEP-06): the level Lids is created; Home / Kitchen keeps its other model."""
    response = http.post(f"/models/{RACK}/move", data={"target": "category", "category": "Home / Kitchen / Lids"},
                         follow_redirects=False)
    assert response.status_code == 303
    assert (kitchen / "Home" / "Kitchen" / "Lids" / "Lid rack" / "3dbutler.json").is_file()
    assert (kitchen / "Home" / "Kitchen" / "Pot stand").is_dir()
    assert Library(kitchen).get(RACK).path == ("Home", "Kitchen", "Lids")


def test_existing_levels_keep_their_spelling(http, kitchen):
    """AC-6 (DEP-07, CAT-09): `home / kitchen / Lids` uses the folders Home and Kitchen."""
    http.post(f"/models/{RACK}/move", data={"target": "category", "category": "home / kitchen / Lids"})
    assert sorted(p.name for p in kitchen.iterdir()) == ["Home"]
    assert (kitchen / "Home" / "Kitchen" / "Lids" / "Lid rack").is_dir()


def test_move_refuses_an_empty_level(http, kitchen):
    """DEP-07: nothing moves; the message names the problem."""
    response = http.post(f"/models/{RACK}/move", data={"target": "category", "category": "Home //Lids"})
    assert response.status_code == 400 and "empty level" in response.text
    assert (kitchen / "Home" / "Kitchen" / "Lid rack").is_dir()


def test_move_refuses_a_model_folder_as_level(kitchen):
    """DEP-13 (server side): a level that is a model folder is refused (LIB-13)."""
    with pytest.raises(MoveRefused, match="model folder"):
        move_model(kitchen, kitchen / "Home" / "Kitchen" / "Lid rack", "Home / Kitchen / Pot stand")


def test_empty_levels_are_deleted_at_any_depth(kitchen):
    """DEP-10 (CAT-05): the levels left empty by a move are deleted, however deep."""
    deep = make_model(kitchen, "A/B/C/D/Deep part")
    move_model(kitchen, deep, "Home")
    assert not (kitchen / "A").exists()


def test_move_page_has_one_path_field(http):
    """DEP-06: one field "Category" with the whole path; suggestions of every existing level."""
    page = http.get(f"/models/{RACK}/move").text
    assert 'name="subcategory"' not in page
    assert re.search(r'<input id="category" name="category" value="Home / Kitchen"[^>]* list="category-paths"', page)
    assert '<option value="Home / Kitchen">' in page and '<option value="Home">' in page


def test_move_a_group_into_a_deeper_level(http, kitchen):
    """DEP-06 (GRP-17): the group moves with its members."""
    group = kitchen / "Toys" / "Set"
    group.mkdir(parents=True)
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Set", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    make_model(kitchen, "Toys/Set/Member")
    http.post("/rescan", data={"next": "/"})
    response = http.post(f"/groups/{GROUP}/move", data={"target": "category", "category": "Toys / Figures / Sets"},
                         follow_redirects=False)
    assert response.status_code == 303
    assert (kitchen / "Toys" / "Figures" / "Sets" / "Set" / "Member" / "3dbutler.json").is_file()


def test_new_model_in_a_deeper_level(http, kitchen):
    """DEP-06: New model with one path field."""
    response = http.post("/models", data={"title": "Lid", "category": "Home / Kitchen / Lids"},
                         files={"files": ("lid.stl", STL_BYTES)}, follow_redirects=False)
    assert response.status_code == 303
    assert (kitchen / "Home" / "Kitchen" / "Lids" / "Lid" / "lid.stl").is_file()
    page = http.get("/models/new").text
    assert 'name="subcategory"' not in page and 'list="category-paths"' in page


def test_import_model_refuses_a_model_folder_as_level(kitchen):
    """DEP-13 (server side): nothing is created inside a model folder."""
    with pytest.raises(ValueError, match="model folder"):
        import_model(kitchen, "Lid", [UploadedFile("lid.stl", io.BytesIO(STL_BYTES))],
                     category="Home / Kitchen / Lid rack")
    assert sorted(p.name for p in (kitchen / "Home" / "Kitchen" / "Lid rack").iterdir()) == ["3dbutler.json",
                                                                                             "model.stl"]


# --- the description below the field (DEP-13) --------------------------------------------------

def test_describe_existing_and_new_levels(kitchen):
    """DEP-13: existing levels in their spelling, the rest as new."""
    assert describe_path(kitchen, "home / kitchen / Lids") == ("Existing: Home / Kitchen. New: Lids.", None)
    assert describe_path(kitchen, "Home / Kitchen") == ("Existing: Home / Kitchen.", None)
    assert describe_path(kitchen, "Garden / Tools") == ("New: Garden / Tools.", None)
    assert describe_path(kitchen, "") == ("Uncategorized: directly in the library folder.", None)


def test_describe_refusals(kitchen):
    """DEP-13: a path that would be refused is named with the reason."""
    text, error = describe_path(kitchen, "Home / Kitchen / Lid rack")
    assert text == "" and error == "Home / Kitchen / Lid rack is a model folder, not a category."
    assert "empty level" in describe_path(kitchen, "Home // Kitchen")[1]


def test_describe_endpoint(http):
    """DEP-13: the page asks while the user types."""
    data = http.get("/categories/describe", params={"path": "home / Kitchen / Lids"}).json()
    assert data == {"text": "Existing: Home / Kitchen. New: Lids.", "error": None}
    data = http.get("/categories/describe", params={"path": "Home / Kitchen / Pot stand"}).json()
    assert data["error"] == "Home / Kitchen / Pot stand is a model folder, not a category."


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
    """AC-10 (DEP-12, Q-294): stop folders by name, ignoring case, and the home folder."""
    home = tmp_path / "home"
    assert propose_path(home / rel, home=home) == proposed


def test_proposal_without_stop_folder_goes_to_the_top(tmp_path):
    """AC-10 (DEP-12): /data/archive/Lid rack proposes data / archive."""
    assert propose_path(Path("/data/archive/Lid rack"), home=tmp_path) == ("data", "archive")


def test_proposal_is_at_least_two_levels(tmp_path):
    """DEP-12, Q-294: the two folders above, when no stop folder is among them."""
    home = tmp_path / "home"
    assert propose_path(home / "Projects" / "Home" / "Kitchen" / "Lid rack", home=home)[-2:] == ("Home", "Kitchen")


def test_preview_of_one_folder_uses_the_proposal(kitchen, tmp_path, monkeypatch):
    """DEP-12 (ADD-42): the import preview shows the proposed path; existing levels are marked."""
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))
    source = folder(tmp_path, "home/Downloads/Printables/Home/Kitchen/Lid rack 2", "lid.stl")
    preview = preview_folder(kitchen, source)
    assert preview.path == ("Printables", "Home", "Kitchen")
    preview = preview_folder(kitchen, source, category="home / kitchen / Lids")
    assert preview.path == ("home", "kitchen", "Lids")
    assert preview.target == kitchen / "Home" / "Kitchen" / "Lids" / "Lid rack 2"


def test_import_folder_page_has_one_path_field(http, kitchen, tmp_path, monkeypatch):
    """DEP-06: the preview shows the path in one field, with the description below it (DEP-13)."""
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))
    source = folder(tmp_path, "home/Documents/Home/Kitchen/Lid rack 2", "lid.stl")
    page = http.get("/models/import-folder", params={"path": str(source)}).text
    assert 'name="subcategory"' not in page
    assert re.search(r'<input id="category" name="category" value="Home / Kitchen"', page)
    assert "Existing: Home / Kitchen." in page
    response = http.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Lid rack 2", "category": "Home / Kitchen / Lids"},
        follow_redirects=False)
    assert response.status_code == 303
    assert (kitchen / "Home" / "Kitchen" / "Lids" / "Lid rack 2" / "lid.stl").is_file()


# --- the list of Import folder (DEP-11) -----------------------------------------------------------

def test_list_has_whole_paths_and_no_group_rows(kitchen, tmp_path):
    """AC-9 (DEP-11, Q-292, Q-293)."""
    source = tmp_path / "source"
    folder(source, "Home/Slatwall/Shelf/Hook", "hook.stl")
    folder(source, "Home/Slatwall/Shelf/Bracket", "bracket.stl")
    folder(source, "A/B/C/D/Deep", "deep.stl")
    preview = preview_bulk(kitchen, source)
    assert [(c.relative, c.path) for c in preview.candidates] == [
        ("A/B/C/D/Deep", ("A", "B", "C", "D")),
        ("Home/Slatwall/Shelf/Bracket", ("Home", "Slatwall", "Shelf")),
        ("Home/Slatwall/Shelf/Hook", ("Home", "Slatwall", "Shelf"))]
    assert preview.groups == [] and preview.skipped == []


def test_list_category_for_all_takes_a_path(kitchen, tmp_path):
    """DEP-06: "Category for all" is one path field."""
    source = tmp_path / "source"
    folder(source, "a", "a.stl")
    folder(source, "x/y/z/b", "b.stl")
    preview = preview_bulk(kitchen, source, category="Imports / 2026 / December")
    assert {c.path for c in preview.candidates} == {("Imports", "2026", "December")}


def test_list_import_creates_deep_paths(http, kitchen, tmp_path):
    """DEP-11: the import creates the whole path."""
    source = tmp_path / "source"
    folder(source, "A/B/C/D/Deep", "deep.stl")
    http.post("/models/bulk-import", data={"path": str(source), "selected": "A/B/C/D/Deep"})
    for _ in range(200):
        if "Import finished" in http.get("/models/bulk-import/progress").text:
            break
        time.sleep(0.05)
    assert (kitchen / "A" / "B" / "C" / "D" / "Deep" / "deep.stl").is_file()


def test_list_page_has_one_path_column(http, tmp_path):
    """DEP-06, DEP-11: one column "Category" with the path; one field for all."""
    source = tmp_path / "source"
    folder(source, "Home/Slatwall/Shelf/Hook", "hook.stl")
    folder(source, "Other", "o.stl")
    page = http.get("/models/import-folder", params={"path": str(source)}).text
    assert 'name="subcategory"' not in page
    assert "<td>Home / Slatwall / Shelf</td>" in page
