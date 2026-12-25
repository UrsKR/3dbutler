"""Step 1d: importing a single folder from anywhere on the disk (SPEC-004 ADD-40 to ADD-47)."""

import json

import pytest
from conftest import NEEDS_SPACED_NAMES, STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import importer
from threedbutler import library as library_module
from threedbutler.folder_import import check_source, import_folder, preview_folder
from threedbutler.importer import ImportRejected
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"


@pytest.fixture
def source(tmp_path):
    """`<Downloads>/Home/Kitchen/Lid rack/` outside the library (AC-9); Downloads ends the proposal (SPEC-048 DEP-12)."""
    folder = tmp_path / "Downloads" / "Home" / "Kitchen" / "Lid rack"
    folder.mkdir(parents=True)
    (folder / "lid.stl").write_bytes(STL_BYTES)
    (folder / "lid.FCStd").write_bytes(b"PK fcstd")
    (folder / "photo.jpg").write_bytes(b"jpeg")
    return folder


def sidecar(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))


# --- preview (ADD-41, ADD-42, ADD-43) -----------------------------------------------------

def test_preview_proposes_title_and_categories_from_path(library, source):
    """ADD-42, AC-9."""
    preview = preview_folder(library, source)
    assert preview.title == "Lid rack"
    assert (preview.category, preview.subcategory) == ("Home", "Kitchen")
    assert [f.name for f in preview.files] == ["lid.FCStd", "lid.stl", "photo.jpg"]
    assert preview.target == library / "Home" / "Kitchen" / "Lid rack"


@NEEDS_SPACED_NAMES
def test_preview_title_is_trimmed(library, tmp_path):
    folder = tmp_path / "Downloads" / " Hook "
    folder.mkdir(parents=True)
    (folder / "hook.stl").write_bytes(STL_BYTES)
    assert preview_folder(library, folder).title == "Hook"


def test_preview_marks_new_categories(library, source):
    """ADD-41, Q-076: hint for categories that do not exist yet."""
    preview = preview_folder(library, source)
    assert preview.category_is_new and preview.subcategory_is_new
    make_model(library, "home/Kitchen/Other")
    preview = preview_folder(library, source)
    assert not preview.category_is_new and not preview.subcategory_is_new


def test_preview_with_user_values(library, source):
    """ADD-41: title, category and subcategory can be changed."""
    preview = preview_folder(library, source, title="Pot lid", category="Kitchenware", subcategory="")
    assert (preview.title, preview.category, preview.subcategory) == ("Pot lid", "Kitchenware", None)
    assert preview.target == library / "Kitchenware" / "Pot lid"


def test_preview_lists_skipped_subdirectories(library, source):
    """SPEC-059 SUB-08 (revises ADD-43): only models of their own are left out; hidden entries are not shown."""
    (source / "Images").mkdir()
    (source / "Images" / "photo2.jpg").write_bytes(b"jpeg")
    (source / "Bins").mkdir()
    (source / "Bins" / "bin.stl").write_bytes(STL_BYTES)
    make_model(source, "Shade")
    (source / ".git").mkdir()
    (source / ".DS_Store").write_bytes(b"x")
    preview = preview_folder(library, source)
    assert preview.skipped_directories == ["Shade"]
    assert [f.name for f in preview.files][-2:] == ["Bins/bin.stl", "Images/photo2.jpg"]
    assert ".DS_Store" not in [f.name for f in preview.files]


def test_preview_shows_collision_suffix(library, source):
    """AC-14: existing category reused, new directory gets a suffix."""
    make_model(library, "home/Kitchen/Lid rack")
    preview = preview_folder(library, source)
    assert preview.target == library / "home" / "Kitchen" / "Lid rack (2)"


def test_proposal_ends_at_a_stop_folder(library, tmp_path):
    """SPEC-048 DEP-12 (replaces Q-076's two parents): directly in a stop folder, nothing is proposed."""
    folder = tmp_path / "Downloads" / "Hook"
    folder.mkdir(parents=True)
    (folder / "hook.stl").write_bytes(STL_BYTES)
    assert preview_folder(library, folder).path == ()


# --- refusals (ADD-46, AC-13) -------------------------------------------------------------

def test_refuses_missing_path(library, tmp_path):
    with pytest.raises(ImportRejected, match="does not exist"):
        check_source(library, tmp_path / "nope")


def test_refuses_file(library, tmp_path):
    (tmp_path / "a.stl").write_bytes(STL_BYTES)
    with pytest.raises(ImportRejected, match="not a folder"):
        check_source(library, tmp_path / "a.stl")


def test_refuses_folder_inside_library(library):
    inside = library / "Home" / "New"
    inside.mkdir(parents=True)
    (inside / "a.stl").write_bytes(STL_BYTES)
    with pytest.raises(ImportRejected, match="inside the library"):
        check_source(library, inside)
    with pytest.raises(ImportRejected, match="inside the library"):
        check_source(library, library)


def test_refuses_folder_without_model_file(library, tmp_path):
    folder = tmp_path / "docs"
    folder.mkdir()
    (folder / "readme.pdf").write_bytes(b"pdf")
    (folder / "sub").mkdir()
    (folder / "sub" / "a.stl").write_bytes(STL_BYTES)  # only directly contained files count
    with pytest.raises(ImportRejected, match="model file"):
        check_source(library, folder)


def test_refuses_unreadable_folder(library, tmp_path):
    folder = tmp_path / "locked"
    folder.mkdir()
    (folder / "a.stl").write_bytes(STL_BYTES)
    folder.chmod(0o000)
    try:
        if _readable(folder):
            pytest.skip("running with permissions that ignore chmod")
        with pytest.raises(ImportRejected, match="cannot be read"):
            check_source(library, folder)
    finally:
        folder.chmod(0o755)


def _readable(folder):
    try:
        list(folder.iterdir())
        return True
    except OSError:
        return False


def test_refusal_writes_nothing(library, tmp_path):
    before = snapshot(library)
    with pytest.raises(ImportRejected):
        import_folder(library, tmp_path / "nope")
    assert snapshot(library) == before


# --- import (ADD-42 to ADD-45) ------------------------------------------------------------

def test_import_copies_files_and_creates_sidecar(library, source):
    """ADD-45, AC-9."""
    before = snapshot(source)
    model_dir = import_folder(library, source)
    assert model_dir == library / "Home" / "Kitchen" / "Lid rack"
    assert sorted(p.name for p in model_dir.iterdir()) == ["3dbutler.json", "lid.FCStd", "lid.stl", "photo.jpg"]
    assert (model_dir / "lid.stl").read_bytes() == STL_BYTES
    assert sidecar(model_dir)["title"] == "Lid rack"
    assert snapshot(source) == before  # the source is only read


def test_import_with_changed_values(library, source):
    """AC-10."""
    model_dir = import_folder(library, source, category="Kitchenware", subcategory="")
    assert model_dir == library / "Kitchenware" / "Lid rack"


def test_import_copies_sub_folders(library, source):
    """SPEC-059 SUB-08 (revises ADD-43, AC-11)."""
    (source / "Bins").mkdir()
    (source / "Bins" / "bin.stl").write_bytes(STL_BYTES)
    (source / ".DS_Store").write_bytes(b"x")
    model_dir = import_folder(library, source)
    assert (model_dir / "Bins" / "bin.stl").read_bytes() == STL_BYTES
    assert not (model_dir / ".DS_Store").exists()


def test_import_reads_link_files(library, source):
    """ADD-44, AC-12."""
    (source / "Printables.url").write_text("[InternetShortcut]\nURL=https://www.printables.com/model/1\n")
    model_dir = import_folder(library, source)
    assert sidecar(model_dir)["source_urls"] == ["https://www.printables.com/model/1"]
    assert (model_dir / "Printables.url").exists()


def test_import_reuses_existing_category(library, source):
    """ADD-42, AC-14."""
    make_model(library, "home/Kitchen/Lid rack")
    model_dir = import_folder(library, source)
    assert model_dir == library / "home" / "Kitchen" / "Lid rack (2)"
    assert not (library / "Home").exists() or (library / "Home").samefile(library / "home")


def test_failed_copy_leaves_nothing(library, source, monkeypatch):
    """ADD-45, AC-15."""
    real_copy = importer.shutil.copyfileobj
    calls = []

    def failing_copy(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise OSError("disk full")
        return real_copy(*args, **kwargs)

    monkeypatch.setattr(importer.shutil, "copyfileobj", failing_copy)
    before = snapshot(library)
    with pytest.raises(OSError):
        import_folder(library, source)
    assert snapshot(library) == before


# --- index (ADD-47) -----------------------------------------------------------------------

def test_library_add_without_rescan(library, source, monkeypatch):
    """ADD-47: the new model is added to the index without scanning the library."""
    make_model(library, "Other")
    index = Library(library)
    model_dir = import_folder(library, source)
    monkeypatch.setattr(library_module, "scan_library", lambda root: pytest.fail("full rescan"))
    entry = index.add(model_dir)
    assert index.get(entry.record.id) is entry
    assert (entry.category, entry.subcategory) == ("Home", "Kitchen")
    assert [m.record.title for m in index.models] == ["Lid rack", "Other"]
    assert [f.name for f in entry.files] == ["lid.FCStd", "lid.stl", "photo.jpg"]


# --- web (ADD-40, ADD-41, ADD-46, ADD-47) -------------------------------------------------

@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    return TestClient(create_app(config_dir), base_url=BASE)


def test_entry_points(client):
    """ADD-40: on the overview and in the new model dialog."""
    assert 'href="/models/import-folder"' in client.get("/").text
    assert 'href="/models/import-folder"' in client.get("/models/new").text


def test_page_without_path_offers_picker(client):
    """ADD-40: choose with the path picker or type the path."""
    page = client.get("/models/import-folder")
    assert page.status_code == 200
    assert 'data-pick="directory"' in page.text
    assert '/static/picker.js' in page.text


def test_preview_page(client, source):
    """ADD-41, AC-9."""
    page = client.get("/models/import-folder", params={"path": str(source)})
    assert page.status_code == 200
    for expected in ('value="Lid rack"', 'value="Home / Kitchen"', "lid.FCStd", "photo.jpg",
                     "New: Home / Kitchen."):  # SPEC-048 DEP-06, DEP-13
        assert expected in page.text


def test_preview_page_with_changed_values(client, source, library):
    page = client.get("/models/import-folder", params={"path": str(source), "previewed": str(source), "title": "Pot lid",
                                                       "category": "Kitchenware", "subcategory": ""})
    assert 'value="Pot lid"' in page.text
    assert 'value="Kitchenware"' in page.text and "New: Kitchenware." in page.text


def test_preview_page_refusal(client, library):
    """ADD-46, AC-13."""
    page = client.get("/models/import-folder", params={"path": str(library)})
    assert page.status_code == 400
    assert "inside the library" in page.text


def test_import_post(client, source, library):
    """ADD-45, ADD-47, AC-9."""
    client.get("/")  # build the index
    response = client.post("/models/import-folder", data={"path": str(source), "previewed": str(source), "title": "Lid rack",
                                                          "category": "Home", "subcategory": "Kitchen"},
                           follow_redirects=False)
    assert response.status_code == 303
    model_dir = library / "Home" / "Kitchen" / "Lid rack"
    assert response.headers["location"] == f"/models/{sidecar(model_dir)['id']}"
    details = client.get(response.headers["location"])
    assert "Lid rack" in details.text
    assert 'id="model-count">1 model<' in client.get("/").text


def test_import_post_does_not_rescan(client, source, monkeypatch):
    """ADD-47."""
    client.get("/")
    monkeypatch.setattr(library_module, "scan_library", lambda root: pytest.fail("full rescan"))
    response = client.post("/models/import-folder", data={"path": str(source), "previewed": str(source), "title": "Lid rack",
                                                          "category": "Home", "subcategory": "Kitchen"},
                           follow_redirects=False)
    assert response.status_code == 303


def test_import_post_refusal_writes_nothing(client, library, tmp_path):
    """ADD-46, AC-13."""
    folder = tmp_path / "docs"
    folder.mkdir()
    (folder / "readme.pdf").write_bytes(b"pdf")
    before = snapshot(library)
    response = client.post("/models/import-folder", data={"path": str(folder), "previewed": str(folder), "title": "Docs"})
    assert response.status_code == 400
    assert "model file" in response.text
    assert snapshot(library) == before


def test_import_post_empty_title(client, source, library):
    response = client.post("/models/import-folder", data={"path": str(source), "previewed": str(source), "title": "  "})
    assert response.status_code == 400
    assert not (library / "Home").exists()


def test_import_post_copy_error_is_shown(client, source, library, monkeypatch):
    """AC-15: the error is shown, nothing remains."""
    monkeypatch.setattr(importer.shutil, "copyfileobj", lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    response = client.post("/models/import-folder", data={"path": str(source), "previewed": str(source), "title": "Lid rack",
                                                          "category": "Home", "subcategory": "Kitchen"})
    assert response.status_code == 400
    assert "disk full" in response.text
    assert not (library / "Home").exists()


def test_changed_path_gives_new_proposal_not_import(client, source, library, tmp_path):
    """ADD-41: a folder that was not previewed is previewed first, never imported directly."""
    response = client.post("/models/import-folder", data={"path": str(source), "previewed": str(tmp_path),
                                                          "title": "Old title", "category": "", "subcategory": ""})
    assert response.status_code == 200
    assert 'value="Lid rack"' in response.text and 'value="Home / Kitchen"' in response.text
    assert not any(library.iterdir())


def test_import_post_refuses_foreign_origin(client, source, library):
    response = client.post("/models/import-folder", data={"path": str(source), "previewed": str(source), "title": "X"},
                           headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert not any(library.iterdir())
