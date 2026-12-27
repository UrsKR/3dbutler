""""Add folder" with one model (specs/areas/adding.md, ADD-40, ADD-46, DLG-31, DEP-12, SUB-08, DLG-23)."""

import html
import os
import re
from html import unescape
from pathlib import Path

import pytest
from conftest import (
    NEEDS_SPACED_NAMES,
    STL_BYTES,
    client_for,
    import_page,
    make_group,
    make_model,
    put,
    sidecar,
    snapshot,
)

from threedbutler import importer
from threedbutler import library as library_module
from threedbutler.category_paths import propose_path
from threedbutler.folder_import import check_source, import_folder, preview_folder
from threedbutler.importer import ImportRejected
from threedbutler.library import model_files
from threedbutler.sidecar import read_sidecar

RACK = "9a1e0c6e-0000-4000-8000-000000001811"
PAGE = "/models/import-folder"
OLD = 1_000_000_000  # 2001-09-09
COPIED = ["lamp.stl", "images/photo.jpg", "images/raw/photo.jpg"]
PARTS = {"images/photo.jpg": "images", "images/raw/photo.jpg": "images / raw"}
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e44"
DIALOG = {"X-Dialog": "1"}
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"
HOOKS = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e74"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e75"
LID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e76"


@pytest.fixture
def rack(tmp_path):
    """`<Downloads>/Home/Kitchen/Lid rack/` outside the library (AC-ADD-10); Downloads ends the proposal (DEP-12)."""
    folder = tmp_path / "Downloads" / "Home" / "Kitchen" / "Lid rack"
    folder.mkdir(parents=True)
    (folder / "lid.stl").write_bytes(STL_BYTES)
    (folder / "lid.FCStd").write_bytes(b"PK fcstd")
    (folder / "photo.jpg").write_bytes(b"jpeg")
    return folder


@pytest.fixture
def kitchen(library):
    """AC-CAT-08: "Lid rack" and "Pot stand" in Home / Kitchen."""
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Kitchen/Pot stand")
    return library


def _readable(folder):
    try:
        list(folder.iterdir())
        return True
    except OSError:
        return False


@pytest.fixture
def source(tmp_path):
    return tmp_path / "Downloads"


def import_list(web, path, names, **data):
    return web.post("/models/bulk-import", data={"path": str(path), "selected": names, **data})


def result(web):
    """The page after the import, as plain text."""
    return html.unescape(import_page(web, end="<h2>Import "))  # finished or stopped


def parts_of(directory):
    return {name: info.get("part_name") for name, info in read_sidecar(directory).file_info.items()}


def names_of(files):
    return [f.name for f in files]


@pytest.fixture
def lamp(tmp_path):
    folder = tmp_path / "source" / "Lamp"
    put(folder, "lamp.stl", "images/photo.jpg", "images/raw/photo.jpg", ".git/config", "docs/.DS_Store")
    return folder


@pytest.fixture
def http(config_dir, kitchen):
    return client_for(config_dir, kitchen)


@pytest.fixture
def shelf_web(config_dir, library):
    make_group(library, "Home/Shelf", SHELF)
    make_model(library, "Home/Shelf/Hook")
    return client_for(config_dir, library, follow_redirects=False)


@pytest.fixture
def kitchen_downloads(tmp_path):
    root = tmp_path / "Downloads"
    for rel in ("Kitchen/Lid rack/lid.stl", "Kitchen/Lid rack/notes.txt", "Kitchen/Pot/pot.stl",
                "Box/box.stl", "Box/Lid/lid.stl"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(STL_BYTES)
    return root


@pytest.fixture
def outside(tmp_path):
    """The user's old collection, outside the library."""
    base = tmp_path / "3D Models"
    base.mkdir()
    return base


@pytest.fixture
def collection(library):
    dummy = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY)
    (dummy / "droid7.3mf").write_bytes(b"3mf")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", id=CORE, files=("frame.stl",))
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Gear Set", files=("gear.stl",))
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=("cloud.stl",))
    make_model(library, "Home/Slatwall/Shelf/Hooks", id=HOOKS, files=("hooks.stl",))
    make_model(library, "Home/Slatwall/Hook", id=HOOK, files=("hook.stl",))
    make_model(library, "Home/Kitchen/Lid rack", id=LID, files=("lid.3mf", "notes.txt"), creator_name="Maker",
               keywords=["kitchen"])
    return library


@pytest.fixture
def collection_client(config_dir, collection):
    return client_for(config_dir, collection)


def text(response):
    return html.unescape(response.text)


@pytest.fixture
def wall_bin(tmp_path):
    folder = tmp_path / "downloads" / "Bins" / "Wall bin"
    folder.mkdir(parents=True)
    (folder / "bin.stl").write_bytes(b"solid")
    return folder


# --- the proposal (DEP-12, DLG-31) --------------------------------------------------------------------------

def test_preview_proposes_title_and_categories_from_path(library, rack):
    """DEP-12, AC-ADD-10."""
    preview = preview_folder(library, rack)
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


def test_preview_marks_new_categories(library, rack):
    """DEP-13: hint for categories that do not exist yet."""
    preview = preview_folder(library, rack)
    assert preview.category_is_new and preview.subcategory_is_new
    make_model(library, "home/Kitchen/Other")
    preview = preview_folder(library, rack)
    assert not preview.category_is_new and not preview.subcategory_is_new


def test_preview_with_user_values(library, rack):
    """DEP-12: title, category and subcategory can be changed."""
    preview = preview_folder(library, rack, title="Pot lid", category="Kitchenware", subcategory="")
    assert (preview.title, preview.category, preview.subcategory) == ("Pot lid", "Kitchenware", None)
    assert preview.target == library / "Kitchenware" / "Pot lid"


def test_preview_lists_skipped_subdirectories(library, rack):
    """SUB-08: only models of their own are left out; hidden entries are not shown."""
    (rack / "Images").mkdir()
    (rack / "Images" / "photo2.jpg").write_bytes(b"jpeg")
    (rack / "Bins").mkdir()
    (rack / "Bins" / "bin.stl").write_bytes(STL_BYTES)
    make_model(rack, "Shade")
    (rack / ".git").mkdir()
    (rack / ".DS_Store").write_bytes(b"x")
    preview = preview_folder(library, rack)
    assert preview.skipped_directories == ["Shade"]
    assert [f.name for f in preview.files][-2:] == ["Bins/bin.stl", "Images/photo2.jpg"]
    assert ".DS_Store" not in [f.name for f in preview.files]


def test_preview_shows_collision_suffix(library, rack):
    """AC-ADD-11, LIB-05: existing category reused, new directory gets a suffix."""
    make_model(library, "home/Kitchen/Lid rack")
    preview = preview_folder(library, rack)
    assert preview.target == library / "home" / "Kitchen" / "Lid rack (2)"


def test_proposal_ends_at_a_stop_folder(library, tmp_path):
    """AC-ADD-12 (DEP-12): directly in a stop folder, nothing is proposed."""
    folder = tmp_path / "Downloads" / "Hook"
    folder.mkdir(parents=True)
    (folder / "hook.stl").write_bytes(STL_BYTES)
    assert preview_folder(library, folder).path == ()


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


# --- what is refused (ADD-46) -------------------------------------------------------------------------------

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


def test_refusal_writes_nothing(library, tmp_path):
    before = snapshot(library)
    with pytest.raises(ImportRejected):
        import_folder(library, tmp_path / "nope")
    assert snapshot(library) == before


# --- copying (ADD-06, ADD-11, ADD-45, ADD-49) ---------------------------------------------------------------

def test_add_folder_copies_files_and_creates_sidecar(library, rack):
    """ADD-45, AC-ADD-10."""
    before = snapshot(rack)
    model_dir = import_folder(library, rack)
    assert model_dir == library / "Home" / "Kitchen" / "Lid rack"
    assert sorted(p.name for p in model_dir.iterdir()) == ["3dbutler.json", "lid.FCStd", "lid.stl", "photo.jpg"]
    assert (model_dir / "lid.stl").read_bytes() == STL_BYTES
    assert sidecar(model_dir)["title"] == "Lid rack"
    assert snapshot(rack) == before  # the source is only read


def test_import_with_changed_values(library, rack):
    """ADD-11, DEP-12."""
    model_dir = import_folder(library, rack, category="Kitchenware", subcategory="")
    assert model_dir == library / "Kitchenware" / "Lid rack"


def test_import_copies_sub_folders(library, rack):
    """AC-ADD-13 (SUB-08)."""
    (rack / "Bins").mkdir()
    (rack / "Bins" / "bin.stl").write_bytes(STL_BYTES)
    (rack / ".DS_Store").write_bytes(b"x")
    model_dir = import_folder(library, rack)
    assert (model_dir / "Bins" / "bin.stl").read_bytes() == STL_BYTES
    assert not (model_dir / ".DS_Store").exists()


def test_import_reads_link_files(library, rack):
    """AC-ADD-03 (ADD-06)."""
    (rack / "Printables.url").write_text("[InternetShortcut]\nURL=https://www.printables.com/model/1\n")
    model_dir = import_folder(library, rack)
    assert sidecar(model_dir)["source_urls"] == ["https://www.printables.com/model/1"]
    assert (model_dir / "Printables.url").exists()


def test_import_reuses_existing_category(library, rack):
    """ADD-11, CAT-09."""
    make_model(library, "home/Kitchen/Lid rack")
    model_dir = import_folder(library, rack)
    assert model_dir == library / "home" / "Kitchen" / "Lid rack (2)"
    assert not (library / "Home").exists() or (library / "Home").samefile(library / "home")


def test_failed_copy_leaves_nothing(library, rack, monkeypatch):
    """ADD-45, AC-ADD-15."""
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
        import_folder(library, rack)
    assert snapshot(library) == before


@pytest.mark.parametrize("how", ["one model", "list", "group"])
def test_copies_keep_the_date_of_the_file(web, library, source, how):
    """AC-ADD-36."""
    put(source, "Set/Hook/hook.stl", "Set/Hook/images/photo.jpg", "Set/Pot/pot.stl", "Set/own.txt")
    for path in source.rglob("*.*"):
        os.utime(path, (OLD, OLD))
    if how == "one model":
        folder = str(source / "Set" / "Hook")
        web.post(PAGE, data={"path": folder, "previewed": folder, "title": "Hook", "category": ""})
    else:
        grouped = {"as_group": "1", "grouped": str(source / "Set"), "title": "Set", "category": ""}
        import_list(web, source / "Set", ["Hook", "Pot"], **(grouped if how == "group" else {}))
        result(web)
    copies = [p for p in library.rglob("*.*") if p.suffix in (".stl", ".txt", ".jpg")]
    assert len(copies) == {"one model": 2, "list": 3, "group": 4}[how]
    assert {int(p.stat().st_mtime) for p in copies} == {OLD}


# --- files in sub-folders (SUB-08) --------------------------------------------------------------------------

def test_import_of_one_folder(library, lamp):
    """AC-ADD-13."""
    preview = preview_folder(library, lamp, category="Home")
    assert names_of(preview.files) == COPIED and preview.skipped_directories == []
    target = import_folder(library, lamp, category="Home")
    assert names_of(model_files(target)) == COPIED and parts_of(target) == PARTS
    assert not (target / ".git").exists() and not (target / "docs").exists()


def test_sub_folders_that_are_models_are_not_imported(library, lamp):
    make_model(lamp, "Shade")
    assert preview_folder(library, lamp).skipped_directories == ["Shade"]
    assert names_of(model_files(import_folder(library, lamp))) == COPIED


def test_many_files_do_not_exhaust_the_open_files(library, tmp_path):
    """The files are opened one after another."""
    resource = pytest.importorskip("resource")
    lamp = tmp_path / "Many"
    put(lamp, "a.stl", *(f"sub/{i}.stl" for i in range(120)))
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (len(os.listdir("/dev/fd")) + 60, hard))
    try:
        target = import_folder(library, lamp)
    finally:
        resource.setrlimit(resource.RLIMIT_NOFILE, (soft, hard))
    assert len(model_files(target)) == 121


def test_a_failed_import_leaves_nothing(library, lamp, unreadable):
    unreadable(lamp / "images" / "raw" / "photo.jpg")
    with pytest.raises(OSError):
        import_folder(library, lamp, category="Home")
    assert list(library.iterdir()) == []


# --- the dialog (ADD-40, ADD-48, DLG-31, DLG-24) ------------------------------------------------------------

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


def test_preview_page(client, rack):
    """DLG-31, AC-ADD-10."""
    page = client.get("/models/import-folder", params={"path": str(rack)})
    assert page.status_code == 200
    for expected in ('value="Lid rack"', 'value="Home / Kitchen"', "lid.FCStd", "photo.jpg",
                     "New: Home / Kitchen."):  # DEP-06, DEP-13
        assert expected in page.text


def test_preview_page_with_changed_values(client, rack, library):
    page = client.get("/models/import-folder", params={"path": str(rack), "previewed": str(rack), "title": "Pot lid",
                                                       "category": "Kitchenware"})
    assert 'value="Pot lid"' in page.text
    assert 'value="Kitchenware"' in page.text and "New: Kitchenware." in page.text


def test_preview_page_refusal(client, library):
    """ADD-46, AC-ADD-14."""
    page = client.get("/models/import-folder", params={"path": str(library)})
    assert page.status_code == 400
    assert "inside the library" in page.text


def test_import_post(client, rack, library):
    """ADD-45, ADD-47, AC-ADD-10."""
    client.get("/")  # build the index
    response = client.post("/models/import-folder", data={"path": str(rack), "previewed": str(rack), "title": "Lid rack",
                                                          "category": "Home / Kitchen"},
                           follow_redirects=False)
    assert response.status_code == 303
    model_dir = library / "Home" / "Kitchen" / "Lid rack"
    assert response.headers["location"] == f"/models/{sidecar(model_dir)['id']}"
    details = client.get(response.headers["location"])
    assert "Lid rack" in details.text
    assert 'id="model-count">1 model<' in client.get("/").text


def test_import_post_does_not_rescan(client, rack, monkeypatch):
    """ADD-47."""
    client.get("/")
    monkeypatch.setattr(library_module, "scan_library", lambda root: pytest.fail("full rescan"))
    response = client.post("/models/import-folder", data={"path": str(rack), "previewed": str(rack), "title": "Lid rack",
                                                          "category": "Home / Kitchen"},
                           follow_redirects=False)
    assert response.status_code == 303


def test_import_post_refusal_writes_nothing(client, library, tmp_path):
    """ADD-46, AC-ADD-14."""
    folder = tmp_path / "docs"
    folder.mkdir()
    (folder / "readme.pdf").write_bytes(b"pdf")
    before = snapshot(library)
    response = client.post("/models/import-folder", data={"path": str(folder), "previewed": str(folder), "title": "Docs"})
    assert response.status_code == 400
    assert "model file" in response.text
    assert snapshot(library) == before


def test_import_post_empty_title(client, rack, library):
    response = client.post("/models/import-folder", data={"path": str(rack), "previewed": str(rack), "title": "  "})
    assert response.status_code == 400
    assert not (library / "Home").exists()


def test_import_post_copy_error_is_shown(client, rack, library, monkeypatch):
    """AC-ADD-15: the error is shown, nothing remains."""
    monkeypatch.setattr(importer.shutil, "copyfileobj", lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    response = client.post("/models/import-folder", data={"path": str(rack), "previewed": str(rack), "title": "Lid rack",
                                                          "category": "Home / Kitchen"})
    assert response.status_code == 400
    assert "disk full" in response.text
    assert not (library / "Home").exists()


def test_changed_path_gives_new_proposal_not_import(client, rack, library, tmp_path):
    """ADD-40: a folder that was not previewed is previewed first, never imported directly."""
    response = client.post("/models/import-folder", data={"path": str(rack), "previewed": str(tmp_path),
                                                          "title": "Old title", "category": ""})
    assert response.status_code == 200
    assert 'value="Lid rack"' in response.text and 'value="Home / Kitchen"' in response.text
    assert not any(library.iterdir())


def test_import_post_refuses_foreign_origin(client, rack, library):
    response = client.post("/models/import-folder", data={"path": str(rack), "previewed": str(rack), "title": "X"},
                           headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert not any(library.iterdir())


@pytest.mark.parametrize("quote", ['"', "'"])
def test_quotes_around_a_path_are_left_out(web, library, source, quote):
    """AC-ADD-37."""
    put(source, "Hook/hook.stl", "Pot/pot.stl")
    typed = f" {quote}{source / 'Hook'}{quote} "
    page = web.get(PAGE, params={"path": typed})
    assert page.status_code == 200 and 'name="title" value="Hook"' in page.text
    assert web.post(PAGE, data={"path": typed, "previewed": typed, "title": "Hook", "category": ""}).status_code == 303
    assert (library / "Hook" / "hook.stl").is_file()
    assert web.get(PAGE, params={"path": f"{quote}{source}{quote}"}).status_code == 200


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


def test_first_only_the_folder(shelf_web):
    """ADD-40."""
    page = shelf_web.get(PAGE).text
    assert 'name="path"' in page and ">Continue</button>" in page
    assert not re.search(r'name="(title|category|group)"', page)


def test_the_dialog_for_one_model(shelf_web, kitchen_downloads):
    """DLG-31, AC-ADD-10."""
    page = shelf_web.get(PAGE, params={"path": str(kitchen_downloads / "Kitchen" / "Lid rack")}).text
    assert 'name="title" value="Lid rack"' in page and 'name="category" value="Kitchen"' in page
    assert re.search(r"<details[^>]*>\s*<summary>2 files</summary>", page) and "<details open" not in page
    assert "Update preview" not in page and 'name="group"' not in page
    assert re.search(r'<button type="submit" class="primary">Add folder</button>', page)


def test_a_list_leaves_the_dialog(shelf_web, kitchen_downloads):
    """ADD-48: only an answer to the dialog, and only if there is a list."""
    params = {"path": str(kitchen_downloads)}
    response = shelf_web.get(PAGE, params=params, headers=DIALOG)
    assert response.status_code == 204
    page = shelf_web.get(response.headers["x-location"])
    assert page.status_code == 200 and "folders found" in page.text
    assert "folders found" in shelf_web.get(PAGE, params=params).text
    (kitchen_downloads / "Empty").mkdir()
    refused = shelf_web.get(PAGE, params={"path": str(kitchen_downloads / "Empty")}, headers=DIALOG)
    assert refused.status_code == 400 and "contains no model file" in refused.text
    refused = shelf_web.get(PAGE, params={"path": str(kitchen_downloads), "group": SHELF}, headers=DIALOG)
    assert refused.status_code == 400 and f'name="group" value="{SHELF}"' in refused.text


def test_a_refused_path_stays_in_the_field(shelf_web, tmp_path):
    """AC-ADD-14."""
    missing = str(tmp_path / "missing")
    response = shelf_web.get(PAGE, params={"path": missing}, headers=DIALOG)
    assert response.status_code == 400 and 'role="alert"' in response.text
    assert f'value="{missing}"' in unescape(response.text)


def test_add_folder_opens_as_a_dialog(shelf_web):
    """ADD-40, DLG-37."""
    assert '<a href="/models/import-folder" data-dialog>Add folder</a>' in shelf_web.get("/").text
    assert f'href="/models/import-folder?group={SHELF}" data-dialog' in shelf_web.get(f"/models/new?group={SHELF}").text
    assert '<a href="/models/import-folder" data-dialog>Add folder</a>' in shelf_web.get("/models/new").text


@pytest.mark.parametrize("wrong", [{"title": " "}, {"category": "Home //Lids"}, {"category": "Home / Shelf"}])
def test_a_refusal_keeps_everything(shelf_web, kitchen_downloads, library, wrong):
    """DLG-24: also the question and its answer, for an unclear folder."""
    values = {"title": "Crate", "category": "Home", **wrong}
    folder = str(kitchen_downloads / "Box")
    response = shelf_web.post(PAGE, headers=DIALOG, data={"path": folder, "previewed": folder, "answer": "group", **values})
    page = unescape(response.text)
    assert response.status_code == 400 and 'role="alert"' in page
    assert 'name="answer" value="group" checked' in page
    assert f'name="category" value="{values["category"]}"' in page
    assert f'name="title" value="{values["title"]}"' in page.replace('value=""', 'value=" "')
    assert not (library / "Home/Crate").exists()


def test_folder_with_model_files_gives_single_preview(client, tmp_path):
    """ADD-48, DLG-31: one model, editable title."""
    clip = put(tmp_path / "src" / "Clip", "clip.stl")
    put(clip / "Variant", "v.stl")  # belongs to it (SUB-08)
    page = client.get("/models/import-folder", params={"path": str(clip)}).text
    assert 'id="title"' in page and 'value="Clip"' in page
    assert 'name="selected"' not in page


def test_folder_without_any_model_file_is_refused(client, tmp_path):
    """AC-ADD-14 (ADD-46)."""
    empty = tmp_path / "Docs"
    (empty / "sub").mkdir(parents=True)
    (empty / "readme.txt").write_text("x")
    page = client.get("/models/import-folder", params={"path": str(empty)})
    assert page.status_code == 400
    assert "no model file" in page.text


def test_single_model_import_unchanged(client, library, outside):
    """ADD-47, ADD-48: a folder without model folders becomes one model, shown at once."""
    source = put(outside / "Clip", "clip.stl")
    response = client.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Clip", "category": ""},
        follow_redirects=False)
    assert response.headers["location"].startswith("/models/")


# --- into a group (DLG-23) ----------------------------------------------------------------------------------

def test_add_folder_from_a_group(shelf_web, kitchen_downloads, library):
    """AC-ADD-16."""
    page = shelf_web.get(PAGE, params={"path": str(kitchen_downloads / "Kitchen" / "Pot"), "group": SHELF}).text
    assert "Shelf (Home)" in page and f'<input type="hidden" name="group" value="{SHELF}">' in page
    assert 'name="category"' not in page and "<select" not in page
    assert f'href="/groups/{SHELF}" data-cancel' in page
    response = shelf_web.post(PAGE, headers=DIALOG, data={
        "path": str(kitchen_downloads / "Kitchen" / "Pot"), "previewed": str(kitchen_downloads / "Kitchen" / "Pot"), "title": "Pot",
        "group": SHELF})
    assert response.status_code == 204 and re.fullmatch("/models/[0-9a-f-]+", response.headers["x-location"])
    assert (library / "Home/Shelf/Pot/pot.stl").is_file()


def test_add_folder_for_a_group_that_is_gone(shelf_web, kitchen_downloads):
    folder = str(kitchen_downloads / "Kitchen" / "Pot")
    response = shelf_web.post(PAGE, data={"path": folder, "previewed": folder, "title": "Pot", "group": "gone"})
    assert response.status_code == 400 and "The chosen group no longer exists." in response.text
    assert 'name="category"' in response.text and 'name="group"' not in response.text


def test_import_folder_into_group(collection_client, collection, wall_bin):
    """DLG-23: the preview shows the target in the group; the import creates the member."""
    page = text(collection_client.get("/models/import-folder", params={"path": str(wall_bin), "group": G_SHELF}))
    assert "The folder will be called" not in page  # DLG-33: only if the name differs
    assert f'name="group" value="{G_SHELF}"' in page and "<select" not in page  # DLG-23: fixed
    assert 'name="category"' not in page
    response = collection_client.post("/models/import-folder", data={
        "path": str(wall_bin), "previewed": str(wall_bin), "title": "Wall bin", "category": "",
        "group": G_SHELF}, follow_redirects=False)
    assert response.status_code == 303
    assert (collection / "Home/Slatwall/Shelf/Wall bin/bin.stl").is_file()
    assert "Group · 3 members" in collection_client.get(f"/groups/{G_SHELF}").text


def test_proposed_categories_return_when_the_group_is_cleared(collection_client, wall_bin):
    """DLG-23: with a group, the disabled category fields are not sent; without it, the proposal is back."""
    page = text(collection_client.get("/models/import-folder", params={
        "path": str(wall_bin), "previewed": str(wall_bin), "title": "Wall bin", "group": ""}))
    assert 'id="category" name="category" value="Bins"' in page  # from the folder's path (DEP-12)


def test_import_page_carries_the_group_before_a_folder_is_chosen(collection_client):
    page = collection_client.get(f"/models/import-folder?group={G_SHELF}").text
    assert f'name="group" value="{G_SHELF}"' in page


def test_list_folder_cannot_be_imported_into_a_group(collection_client, tmp_path):
    folder = tmp_path / "downloads"
    (folder / "A").mkdir(parents=True)
    (folder / "A" / "a.stl").write_bytes(b"solid")
    response = collection_client.get("/models/import-folder", params={"path": str(folder), "group": G_SHELF})
    assert response.status_code == 400 and "cannot be imported into a group" in text(response)
