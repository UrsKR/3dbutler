"""Step 2h: change category and subcategory (SPEC-017 CAT-04, CAT-05; SPEC-001 LIB-15, LIB-16, LIB-19;
SPEC-006 DET-14; decisions D-1 to D-5 in SPEC-017)."""

import json

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import moving
from threedbutler.moving import MoveRefused, move_model, remove_empty_directories
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def lid(library):
    return make_model(library, "Home/Kitchen/Lid rack", id=ID, files=("lid.stl", "lid.FCStd"))


# --- moving (LIB-15, CAT-04, D-2) ---------------------------------------------------------------

def test_move_to_new_subcategory(library, lid):
    """SPEC-001 AC-7, SPEC-017 AC-3: the files move along, the emptied directory is deleted."""
    target = move_model(library, lid, "Home", "Storage")
    assert target == library / "Home" / "Storage" / "Lid rack"
    assert sorted(p.name for p in target.iterdir()) == ["3dbutler.json", "lid.FCStd", "lid.stl"]
    assert not (library / "Home" / "Kitchen").exists()
    assert (library / "Home").is_dir()


def test_existing_spelling_is_reused(library, lid):
    """AC-6, D-2, CAT-09."""
    (library / "Garden").mkdir()
    target = move_model(library, lid, " garden ", None)
    assert target == library / "Garden" / "Lid rack"
    assert not (library / "Home").exists()


def test_new_names_follow_naming_rule(library, lid):
    """D-2, LIB-05; "/" separates levels (SPEC-048 DEP-06)."""
    assert move_model(library, lid, "Tools: Hand", "a/b") == library / "Tools- Hand" / "a" / "b" / "Lid rack"


def test_without_category(library, lid):
    """D-1: both empty means "Without category"."""
    assert move_model(library, lid, "", "") == library / "Lid rack"


def test_unchanged_location_does_nothing(library, lid):
    """D-1."""
    before = snapshot(library)
    assert move_model(library, lid, "home", "KITCHEN") == lid
    assert snapshot(library) == before


def test_sidecar_is_unchanged(library, lid):
    """CAT-03: the location is not stored in the sidecar."""
    before = (lid / "3dbutler.json").read_bytes()
    target = move_model(library, lid, "Garden", None)
    assert (target / "3dbutler.json").read_bytes() == before


# --- refusals (LIB-16, D-3) -----------------------------------------------------------------------

def refused(library, directory, category, subcategory, text):
    before = snapshot(library)
    with pytest.raises(MoveRefused) as caught:
        move_model(library, directory, category, subcategory)
    assert text in str(caught.value)
    assert snapshot(library) == before


def test_target_exists(library, lid):
    """SPEC-001 AC-8."""
    make_model(library, "Home/Storage/lid RACK")
    refused(library, lid, "Home", "Storage", "already exists")


def test_target_exists_as_file(library, lid):
    (library / "Garden").mkdir()
    (library / "Garden" / "Lid rack").write_text("x")
    refused(library, lid, "Garden", None, "already exists")


def test_into_a_model_directory(library, lid):
    """AC-7, LIB-13."""
    make_model(library, "Garden Clip")
    refused(library, lid, "Garden Clip", None, "is a model folder, not a category")
    make_model(library, "Home/Hook")
    refused(library, lid, "Home", "hook", "Home / Hook is a model folder, not a category")


def test_subcategory_needs_category(library, lid):
    """CAT-02."""
    refused(library, lid, "", "Kitchen", "needs a category")


def test_unusable_name(library, lid):
    refused(library, lid, "...", None, "usable")


def test_model_directory_gone(library, lid):
    gone = library / "Home" / "Gone"
    refused(library, gone, "Garden", None, "no longer exists")


def test_failed_rename_restores(library, lid, monkeypatch):
    """AC-8, D-4: created directories are removed again."""
    def fail(source, target):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(moving, "_rename", fail)
    before = snapshot(library)
    with pytest.raises(MoveRefused) as caught:
        move_model(library, lid, "Garden", "Tools")
    assert "Permission denied" in str(caught.value)
    assert snapshot(library) == before


# --- empty directories (CAT-05, LIB-19, D-5) -------------------------------------------------------

def test_metadata_files_count_as_empty(library, lid):
    """AC-9."""
    (library / "Home" / "Kitchen" / ".DS_Store").write_bytes(b"x")
    (library / "Home" / "Thumbs.db").write_bytes(b"x")
    move_model(library, lid, "Garden", None)
    assert not (library / "Home").exists()


def test_other_files_keep_the_directory(library, lid):
    """AC-9: a hidden file other than metadata keeps the directory."""
    (library / "Home" / "Kitchen" / ".notes").write_text("x")
    move_model(library, lid, "Garden", None)
    assert (library / "Home" / "Kitchen" / ".notes").exists()


def test_sibling_model_keeps_the_directory(library, lid):
    make_model(library, "Home/Hook")
    move_model(library, lid, "Garden", None)
    assert not (library / "Home" / "Kitchen").exists()
    assert (library / "Home" / "Hook").is_dir()


def test_root_is_never_removed(library):
    directory = make_model(library, "Clip")
    (library / "Clip" / "3dbutler.json").unlink()
    for p in directory.iterdir():
        p.unlink()
    directory.rmdir()
    assert remove_empty_directories(library, library) == []
    assert library.is_dir()


def test_failed_cleanup_keeps_the_move(library, lid, monkeypatch):
    """D-5: the move counts as done."""
    def fail(path):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(moving, "_rmdir", fail)
    target = move_model(library, lid, "Garden", None)
    assert target.is_dir() and (library / "Home" / "Kitchen").is_dir()


# --- pages (D-1, DET-14) -------------------------------------------------------------------------

@pytest.fixture
def client(config_dir, library, lid):
    make_model(library, "Garden/Hose clip")
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url=BASE)


def test_details_offer_move(client):
    """DET-14."""
    page = client.get(f"/models/{ID}").text
    assert f'href="/models/{ID}/move"' in page


def test_move_page(client):
    """D-1: prefilled, with suggestions."""
    page = client.get(f"/models/{ID}/move").text
    assert 'id="category" name="category" value="Home / Kitchen"' in page  # SPEC-048 DEP-06
    assert 'name="subcategory"' not in page
    assert '<option value="Garden">' in page and '<option value="Home / Kitchen">' in page


def test_move_via_page(client, library):
    """AC-6: same address afterwards, overview counts updated."""
    response = client.post(f"/models/{ID}/move", data={"category": "garden", "subcategory": ""}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    assert (library / "Garden" / "Lid rack").is_dir() and not (library / "Home").exists()
    page = client.get(f"/models/{ID}").text
    assert '<a href="/?cat=Garden">Garden</a>' in page
    overview = client.get("/").text
    assert "Home" not in overview.split('class="categories"')[1].split("</nav>")[0]


def test_refusal_via_page(client, library):
    make_model(library, "Garden/Lid rack")
    response = client.post(f"/models/{ID}/move", data={"category": "Garden", "subcategory": ""})
    assert response.status_code == 400
    assert 'role="alert"' in response.text and "already exists" in response.text
    assert 'value="Garden"' in response.text  # typed input is kept
    assert (library / "Home" / "Kitchen" / "Lid rack").is_dir()


def test_unknown_model(client):
    assert client.get("/models/unknown/move").status_code == 404
    assert client.post("/models/unknown/move", data={"category": "x"}).status_code == 404


def test_sidecar_untouched_via_page(client, library):
    before = json.loads((library / "Home" / "Kitchen" / "Lid rack" / "3dbutler.json").read_text(encoding="utf-8"))
    client.post(f"/models/{ID}/move", data={"category": "Garden", "subcategory": "Tools"})
    after = json.loads((library / "Garden" / "Tools" / "Lid rack" / "3dbutler.json").read_text(encoding="utf-8"))
    assert after == before
