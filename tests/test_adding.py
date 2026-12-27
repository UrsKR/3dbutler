"""Adding with "Add model" and "Add folder": what holds for both (specs/areas/adding.md)."""

import html
import json
import plistlib
import re
import shutil

import pytest
from conftest import (
    STL_BYTES,
    client_for,
    import_page,
    make_group,
    make_model,
    put,
    sidecar,
    snapshot,
)

from threedbutler import group_import, importer, placing
from threedbutler import library as library_module
from threedbutler.folder_import import import_folder
from threedbutler.importer import UploadedFile, import_model
from threedbutler.library import Library
from threedbutler.linkfiles import is_link_file, read_link_file

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e44"
PAGE = "/models/import-folder"
URL = "https://www.printables.com/model/123456-example-stand"


@pytest.fixture
def source(tmp_path):
    return tmp_path / "Downloads"


def everything(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def import_list(web, path, names, **data):
    return web.post("/models/bulk-import", data={"path": str(path), "selected": names, **data})


def result(web):
    """The page after the import, as plain text."""
    return html.unescape(import_page(web, end="<h2>Import "))  # finished or stopped


def while_copying(monkeypatch, act):
    """Calls act() once, when the first file is half-way."""
    original, calls = shutil.copyfileobj, []

    def copy(stream, out, *args, **kwargs):
        original(stream, out, *args, **kwargs)
        if not calls:
            calls.append(1)
            act()

    monkeypatch.setattr(importer.shutil, "copyfileobj", copy)
    return calls


def leftover(library):
    folder = library / f"{placing.PREFIX}abc" / "Hook"
    put(folder, "hook.stl")
    return folder.parent


def add_model(web, *files, title="Clip", category="Home"):
    return web.post("/models", data={"title": title, "category": category, "description": "typed before"},
                    files=[("files", (name, STL_BYTES)) for name in files])


def alert(response):
    return html.unescape(re.search(r'role="alert">(.*?)</p>', response.text, re.DOTALL)[1])


def interrupt_on_second_copy(monkeypatch):
    real_copy = importer.shutil.copyfileobj
    calls = []

    def copy(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise KeyboardInterrupt
        return real_copy(*args, **kwargs)

    monkeypatch.setattr(importer.shutil, "copyfileobj", copy)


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
def shelf_web(config_dir, library):
    make_group(library, "Home/Shelf", SHELF)
    make_model(library, "Home/Shelf/Hook")
    return client_for(config_dir, library, follow_redirects=False)


def hint(shelf_web, **params):
    return shelf_web.get("/models/folder-name", params=params).json()["hint"]


@pytest.fixture
def kitchen_downloads(tmp_path):
    root = tmp_path / "Downloads"
    for rel in ("Kitchen/Lid rack/lid.stl", "Kitchen/Lid rack/notes.txt", "Kitchen/Pot/pot.stl",
                "Box/box.stl", "Box/Lid/lid.stl"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(STL_BYTES)
    return root


# --- completely or not at all (ADD-45) ----------------------------------------------------------------------

@pytest.mark.parametrize("extra", [{}, {"as_group": "1", "title": "Set", "category": ""}])
def test_a_rescan_during_an_import_sees_complete_models_only(web, library, source, monkeypatch, extra):
    """AC-ADD-28."""
    put(source, "Set/Hook/hook.stl", "Set/Hook/second.stl", "Set/Pot/pot.stl")
    if extra:
        extra = {**extra, "grouped": str(source / "Set")}
    web.get("/")
    seen = []

    def rescan():
        web.post("/rescan")
        seen.append(html.unescape(web.get("/").text))

    calls = while_copying(monkeypatch, rescan)
    import_list(web, source / "Set", ["Hook", "Pot"], **extra)
    result(web)
    assert calls and "Hook" not in seen[0]
    page = web.get("/").text
    assert len(re.findall(r'<article class="model-card', page)) == (1 if extra else 2)
    assert len({sidecar(p.parent)["id"] for p in library.rglob("3dbutler.json")}) == 2
    assert not [name for name in everything(library) if name.startswith(".")]


def test_what_an_interrupted_import_left_is_removed_by_a_rescan(web, library):
    """AC-ADD-29."""
    rest = leftover(library)
    web.get("/")
    assert rest.is_dir()  # nothing is deleted just by looking
    web.post("/rescan")
    assert everything(library) == []


def test_what_an_interrupted_import_left_is_removed_by_the_next_one(web, library):
    """AC-ADD-29."""
    leftover(library)
    assert add_model(web, "clip.stl").status_code == 303
    assert everything(library) == ["Home", "Home/Clip", "Home/Clip/3dbutler.json", "Home/Clip/clip.stl"]


def test_only_folders_of_an_import_are_removed(web, library, tmp_path):
    put(tmp_path / "elsewhere", "keep.stl")
    put(library, ".hidden/keep.stl", f"{placing.PREFIX}file")
    try:
        (library / f"{placing.PREFIX}link").symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    except OSError:
        pass  # Windows without the right to create links
    web.post("/rescan")
    assert (library / ".hidden" / "keep.stl").is_file() and (library / f"{placing.PREFIX}file").is_file()
    assert (tmp_path / "elsewhere" / "keep.stl").is_file()


def test_a_folder_that_appears_during_the_import_is_kept(web, library, source, monkeypatch):
    """The name is looked up again when the copy is complete (LIB-05)."""
    put(source, "Hook/hook.stl", "Pot/pot.stl")
    while_copying(monkeypatch, lambda: put(library, "Hook/other.stl"))
    import_list(web, source, ["Hook"])
    result(web)
    assert everything(library / "Hook") == ["other.stl"]
    assert everything(library / "Hook (2)") == ["3dbutler.json", "hook.stl"]


def test_a_new_level_of_a_category_does_not_stay_if_placing_fails(web, library, monkeypatch):
    """ADD-45."""
    monkeypatch.setattr(placing.os, "rename", lambda *a: (_ for _ in ()).throw(PermissionError(13, "Permission denied")))
    answer = add_model(web, "clip.stl", category="Home / New")
    assert answer.status_code == 400 and "Permission denied" in alert(answer)
    assert everything(library) == []


def test_interrupted_import_dialog_leaves_nothing(library, monkeypatch, tmp_path):
    """AC-ADD-15 for the import dialog, including a new category directory."""
    first, second = tmp_path / "a.stl", tmp_path / "b.stl"
    first.write_bytes(STL_BYTES)
    second.write_bytes(STL_BYTES)
    before = snapshot(library)
    interrupt_on_second_copy(monkeypatch)
    with first.open("rb") as a, second.open("rb") as b, pytest.raises(KeyboardInterrupt):
        import_model(library, "Clip", [UploadedFile("a.stl", a), UploadedFile("b.stl", b)],
                     category="Home", subcategory="Desk")
    assert snapshot(library) == before


def test_interrupted_folder_import_leaves_nothing(library, monkeypatch, tmp_path):
    """AC-ADD-15 for folder import; the source stays unchanged."""
    source = tmp_path / "src" / "Home" / "Kitchen" / "Lid rack"
    source.mkdir(parents=True)
    (source / "a.stl").write_bytes(STL_BYTES)
    (source / "b.stl").write_bytes(STL_BYTES)
    before, source_before = snapshot(library), snapshot(source)
    interrupt_on_second_copy(monkeypatch)
    with pytest.raises(KeyboardInterrupt):
        import_folder(library, source)
    assert snapshot(library) == before
    assert snapshot(source) == source_before


# --- the index (ADD-47) -------------------------------------------------------------------------------------

def test_library_add_without_rescan(library, rack, monkeypatch):
    """ADD-47: the new model is added to the index without scanning the library."""
    make_model(library, "Other")
    index = Library(library)
    model_dir = import_folder(library, rack)
    monkeypatch.setattr(library_module, "scan_library", lambda root: pytest.fail("full rescan"))
    entry = index.add(model_dir)
    assert index.get(entry.record.id) is entry
    assert (entry.category, entry.subcategory) == ("Home", "Kitchen")
    assert [m.record.title for m in index.models] == ["Lid rack", "Other"]
    assert [f.name for f in entry.files] == ["lid.FCStd", "lid.stl", "photo.jpg"]


# --- the hint about the name of the folder (DLG-33) ---------------------------------------------------------

def test_the_hint_about_the_folder_name(shelf_web, library):
    """DLG-33, AC-ADD-11: only if it differs from the title."""
    make_model(library, "Home/Lid rack")
    taken = "The folder will be called “Lid rack (2)”, because “Lid rack” already exists."
    assert hint(shelf_web, title="Lid rack", category="Home") == taken
    assert hint(shelf_web, title=" Lid rack ", category="home", answer="one") == taken
    assert hint(shelf_web, title="lid rack", category="Home") == (
        "The folder will be called “lid rack (2)”, because “lid rack” already exists.")
    assert hint(shelf_web, title="Lid rack", category="Home", answer="group") == taken
    assert hint(shelf_web, title="Lid rack", category="Home / Kitchen") == hint(shelf_web, title="Lid holder", category="Home") == ""
    assert hint(shelf_web, title="A/B", category="Home") == (
        "The folder will be called “A-B”, because the title is not possible as a folder name.")
    assert "“Hook (2)”" in hint(shelf_web, title="Hook", group=SHELF)
    assert not (library / "Home/Kitchen").exists()


@pytest.mark.parametrize("params", [
    {"title": " "}, {"title": "..."}, {"title": "Pot", "group": "gone"}, {"title": "Hook", "category": "Home / Shelf"},
    {"title": "Home", "answer": "several"}])
def test_no_hint_about_the_folder_name(shelf_web, params):
    """Refusals are explained elsewhere; with "Several unrelated models" the title becomes a category."""
    assert hint(shelf_web, **params) == ""


def test_the_hint_is_there_from_the_start(shelf_web, library, kitchen_downloads):
    make_model(library, "Kitchen/Pot")
    page = shelf_web.get(PAGE, params={"path": str(kitchen_downloads / "Kitchen" / "Pot")}).text
    assert "The folder will be called “Pot (2)”" in page and "Will be created" not in page
    response = shelf_web.post("/models", data={"title": "Pot", "category": "Kitchen"}, files={"files": ("a.txt", b"x")})
    assert response.status_code == 400 and "The folder will be called “Pot (2)”" in response.text


# --- several spaces in a row (MOD-02, ADD-03) ---------------------------------------------------------------

def test_a_new_model_has_no_double_spaces(web, library):
    """AC-ADD-38: neither in its title nor in its folder; the hint agrees with it."""
    assert add_model(web, "clip.stl", title=" Lid   rack ").status_code == 303
    assert sidecar(library / "Home/Lid rack")["title"] == "Lid rack"
    assert web.get("/models/folder-name", params={"title": "Pot   rack", "category": "Home"}).json()["hint"] == ""
    assert "“Lid rack (2)”" in web.get("/models/folder-name", params={"title": "Lid  rack", "category": "Home"}).json()["hint"]


def test_an_imported_folder_has_no_double_spaces(web, library, source):
    """AC-ADD-38: proposed from the folder or from its record, and typed by the user; the source stays."""
    put(source, "Lid  rack/a.stl")
    make_model(source, "Set", title="Pot   rack", creator_name="Maker   Max")
    before = everything(source)
    for name, title in (("Lid  rack", "Lid rack"), ("Set", "Pot rack")):
        folder = str(source / name)
        assert f'value="{title}"' in web.get(PAGE, params={"path": folder}).text
        web.post(PAGE, data={"path": folder, "previewed": folder, "title": title.replace(" ", "   "), "category": ""})
        assert sidecar(library / title)["title"] == title
    assert sidecar(library / "Pot rack")["creator_name"] == "Maker Max"
    assert everything(source) == before


def test_imported_lists_and_groups_have_no_double_spaces(web, library, source):
    """AC-ADD-38: folders of a list, and members and title of a group."""
    put(source, "Big  set/Lid  rack/a.stl", "Big  set/Pot  rack/b.stl")
    folder = source / "Big  set"
    import_list(web, folder, ["Lid  rack"], category="")
    result(web)
    assert [p.parent.name for p in library.rglob("3dbutler.json")] == ["Lid rack"]
    members = group_import.find_members(folder)[0]
    group = group_import.import_group(library, folder, "Big   set", "", None, label="x", members=members)
    assert group.name == "Big set" and json.loads((group / "3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Big set"
    assert {p.name: sidecar(p)["title"] for p in group.iterdir() if p.is_dir()} == {"Lid rack": "Lid rack", "Pot rack": "Pot rack"}


# --- reading link files (ADD-06) ----------------------------------------------------------------------------

def test_webloc_xml(tmp_path):
    path = tmp_path / "Stand - Printables.com.webloc"
    path.write_bytes(plistlib.dumps({"URL": URL}, fmt=plistlib.FMT_XML))
    assert read_link_file(path) == URL


def test_webloc_binary(tmp_path):
    path = tmp_path / "a.webloc"
    path.write_bytes(plistlib.dumps({"URL": URL}, fmt=plistlib.FMT_BINARY))
    assert read_link_file(path) == URL


def test_windows_url_file(tmp_path):
    path = tmp_path / "a.url"
    path.write_text(f"[InternetShortcut]\r\nURL={URL}\r\n", encoding="utf-8")
    assert read_link_file(path) == URL


def test_linux_desktop_link(tmp_path):
    path = tmp_path / "a.desktop"
    path.write_text(f"[Desktop Entry]\nType=Link\nName=Stand\nURL={URL}\n", encoding="utf-8")
    assert read_link_file(path) == URL


def test_desktop_application_entry_is_not_a_link(tmp_path):
    path = tmp_path / "a.desktop"
    path.write_text("[Desktop Entry]\nType=Application\nExec=foo\n", encoding="utf-8")
    assert read_link_file(path) is None


@pytest.mark.parametrize("url", ["file:///etc/passwd", "javascript:alert(1)", "not a url"])
def test_only_http_links_are_accepted(tmp_path, url):
    path = tmp_path / "a.url"
    path.write_text(f"[InternetShortcut]\nURL={url}\n", encoding="utf-8")
    assert read_link_file(path) is None


def test_broken_file_returns_none(tmp_path):
    path = tmp_path / "a.webloc"
    path.write_bytes(b"\x00\x01garbage")
    assert read_link_file(path) is None


@pytest.mark.parametrize(("name", "expected"), [("a.webloc", True), ("a.URL", True), ("a.desktop", True), ("a.stl", False)])
def test_is_link_file(name, expected):
    assert is_link_file(name) is expected
