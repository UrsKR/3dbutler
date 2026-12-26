"""Adding and importing (specs/areas/adding.md): the corrections of version 1.4.3 (Q-424 to Q-432)
and of 1.4.5 (Q-440)."""

import html
import json
import os
import re
import shutil
import time

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler import group_import, importer, placing
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

PAGE = "/models/import-folder"
LINK = b"[InternetShortcut]\nURL=https://example.org/set\n"


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library_root=library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url="http://127.0.0.1:8765",
                      follow_redirects=False)


@pytest.fixture
def source(tmp_path):
    return tmp_path / "Downloads"


def put(root, *names, content=STL_BYTES):
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(content)


def record(folder):
    return json.loads((folder / "3dbutler.json").read_text(encoding="utf-8"))


def everything(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def import_list(web, path, names, **data):
    return web.post("/models/bulk-import", data={"path": str(path), "selected": names, **data})


def result(web):
    """The page after the import, as plain text."""
    for _ in range(200):
        page = web.get("/models/bulk-import/progress").text
        if "Importing:" not in page:
            return html.unescape(page)
        time.sleep(0.02)
    pytest.fail("the import does not end")


def alert(response):
    return html.unescape(re.search(r'role="alert">(.*?)</p>', response.text, re.DOTALL)[1])


def add_model(web, *files, title="Clip", category="Home"):
    return web.post("/models", data={"title": title, "category": category, "description": "typed before"},
                    files=[("files", (name, STL_BYTES)) for name in files])


# --- completely or not at all (Q-424, Q-425) --------------------------------------------------------------------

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
    assert len({record(p.parent)["id"] for p in library.rglob("3dbutler.json")}) == 2
    assert not [name for name in everything(library) if name.startswith(".")]


def leftover(library):
    folder = library / f"{placing.PREFIX}abc" / "Hook"
    put(folder, "hook.stl")
    return folder.parent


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


def test_quit_asks_differently_during_an_import(web, library, source, monkeypatch):
    """AC-ADD-30."""
    def question():
        return web.get("/quit/question").json()["question"]

    put(source, "Hook/hook.stl", "Pot/pot.stl")
    asked = []
    while_copying(monkeypatch, lambda: asked.append(question()))
    assert question() == "Quit 3D Butler?"
    import_list(web, source, ["Hook"])
    result(web)
    assert asked == ["An import is running. Quit anyway?"]
    assert question() == "Quit 3D Butler?"


# --- an import always ends (Q-426) ------------------------------------------------------------------------------

def test_the_import_ends_if_the_library_disappears(web, library, source, monkeypatch, tmp_path):
    """AC-ADD-31."""
    put(source, "Hook/hook.stl", "Pot/pot.stl", "Rack/rack.stl")
    away = tmp_path / "away"
    original = importer.UploadedFile.copy_to

    def disconnect(upload, target):  # after the file is closed: Windows deletes no open files
        original(upload, target)
        monkeypatch.setattr(importer.UploadedFile, "copy_to", original)
        shutil.copytree(library, away)  # a disk is taken out: nothing of the path is left
        shutil.rmtree(library)
        raise OSError(5, "Input/output error")

    monkeypatch.setattr(importer.UploadedFile, "copy_to", disconnect)
    import_list(web, source, ["Hook", "Pot", "Rack"])
    page = result(web)
    assert "Import stopped" in page and "cannot be reached" in page and "3 folders were not imported" in page
    assert not library.exists()

    away.rename(library)
    page = web.get(PAGE, params={"path": str(source)}).text
    assert all(name in page for name in ("Hook", "Pot", "Rack"))
    import_list(web, source, ["Hook", "Pot", "Rack"])
    assert "3 models were imported" in result(web)


def test_an_unexpected_error_ends_only_its_folder(web, library, source, monkeypatch):
    """ADD-24."""
    put(source, "Hook/hook.stl", "Pot/pot.stl")

    def fail():
        raise RuntimeError("something odd")

    while_copying(monkeypatch, fail)
    import_list(web, source, ["Hook", "Pot"])
    page = result(web)
    assert "something odd" in page and "1 model was imported" in page
    assert "Pot" in everything(library) and "Hook" not in everything(library)


# --- 3D Butler's own files (Q-427) ------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["3dbutler.json", "3dbutler-group.json", "3dbutler-ignore.json", "3DButler.JSON"])
def test_add_model_refuses_files_of_3d_butler(web, library, name):
    """AC-ADD-32."""
    answer = add_model(web, "clip.stl", name)
    assert answer.status_code == 400
    assert name in alert(answer) and "Add folder" in alert(answer)
    assert "typed before" in answer.text
    assert everything(library) == []


def test_add_files_leaves_out_files_of_3d_butler(web, library):
    """AC-TYP-15, FIL-05a."""
    folder = make_model(library, "Clip", files=("clip.stl",))
    before = (folder / "3dbutler.json").read_bytes()
    address = f"/models/{record(folder)['id']}"
    answer = web.post(f"{address}/files", files=[("files", (name, STL_BYTES)) for name in (
        "new.stl", "3dbutler.json", "3dbutler-group.json", "3dbutler-ignore.json")])
    assert answer.status_code == 303
    page = html.unescape(web.get(answer.headers["location"]).text)
    assert "Not added, because they are files of 3D Butler itself: " \
           "3dbutler.json, 3dbutler-group.json, 3dbutler-ignore.json" in page
    assert everything(folder) == ["3dbutler.json", "clip.stl", "new.stl"]
    assert (folder / "3dbutler.json").read_bytes() == before


# --- reasons (Q-428, Q-429) -------------------------------------------------------------------------------------

def test_add_model_says_why_it_failed(web, library, monkeypatch):
    """AC-ADD-33."""
    monkeypatch.setattr(importer.shutil, "copyfileobj",
                        lambda *a, **k: (_ for _ in ()).throw(OSError(28, "No space left on device")))
    answer = add_model(web, "clip.stl")
    assert answer.status_code == 400
    assert alert(answer) == "The model could not be added: No space left on device"
    assert "typed before" in answer.text and everything(library) == []


@pytest.mark.parametrize("values", [{"title": "x" * 300}, {"category": "Home / " + "y" * 300}])
def test_a_name_that_is_too_long_is_refused(web, library, values):
    """AC-ADD-33; the reason comes from the system."""
    answer = add_model(web, "clip.stl", **values)
    assert answer.status_code == 400 and alert(answer)
    assert "typed before" in answer.text and everything(library) == []


def test_a_folder_that_cannot_be_read_is_named(web, source, locked_folder):
    """AC-ADD-34."""
    put(source, "Hook/hook.stl", "Pot/pot.stl", "Secret/secret.stl")
    locked_folder(source / "Secret")
    page = html.unescape(web.get(PAGE, params={"path": str(source)}).text)
    assert re.search(r"Secret</code>: it could not be read: Permission denied", page)
    import_list(web, source, ["Hook", "Pot"])
    assert re.search(r"Secret</code>: it could not be read: Permission denied", result(web))


# --- what is taken over (Q-430, Q-431) --------------------------------------------------------------------------

def test_several_models_get_the_source_links(web, library, source):
    """AC-ADD-35."""
    put(source, "Set/a.stl", "Set/b.stl", "Set/Base/base.stl")
    put(source, "Set/page.url", content=LINK)
    web.post(PAGE, data={"path": str(source / "Set"), "previewed": str(source / "Set"), "title": "Set",
                         "category": "", "answer": "several"})
    result(web)
    links = {name: record(library / "Set" / name).get("source_urls", []) for name in ("a", "b", "Base")}
    assert links == {"a": ["https://example.org/set"], "b": ["https://example.org/set"], "Base": []}


def test_sub_folders_get_the_details_of_the_record_too(web, library, source):
    """AC-FLD-07, CLN-15 (Q-436)."""
    make_model(source, "All/Set", files=("a.stl", "b.stl"), creator_name="Jo Example", preview_file="Base/base.stl",
               file_info={"Base/base.stl": {"part_name": "foot"}})
    put(source, "All/Set/Base/base.stl", "All/Set/Box/box.stl", "All/Set/Box/Lid/lid.stl", "All/Pot/pot.stl")
    import_list(web, source / "All", ["Set"], **{"answer:Set": "several"})
    page = result(web)
    assert "Set/Box" in page  # unclear: asked about afterwards, as in CLN-15
    base = record(library / "Set" / "Base")
    assert base["creator_name"] == "Jo Example" and base["title"] == "Base" and base["preview_file"] == "base.stl"
    assert base["file_info"]["base.stl"]["part_name"] == "foot" and "auto-adopted" not in base["keywords"]


def test_a_record_decides_about_the_source_links(web, library, source):
    """CLN-17: also when the folder becomes several models."""
    make_model(source, "All/Set", files=("a.stl", "b.stl"), source_urls=["https://example.org/record"])
    put(source, "All/Set/page.url", content=LINK)
    put(source, "All/Pot/pot.stl")
    import_list(web, source / "All", ["Set"], **{"answer:Set": "several"})
    result(web)
    assert record(library / "Set" / "a")["source_urls"] == ["https://example.org/record"]


OLD = 1_000_000_000  # 2001-09-09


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


# --- a pasted path (Q-432) --------------------------------------------------------------------------------------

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


# --- libraries that exist already are not affected by Q-427 -----------------------------------------------------

def former_library(root):
    """A library with everything 3D Butler writes: models, a group with a member, an ignored file and folder."""
    make_model(root, "Home/Hook", title="Wall hook", files=("hook.stl", "old.stl"), keywords=["gift"])
    (root / "Home/Hook/3dbutler-ignore.json").write_text(
        json.dumps({"schema_version": 1, "files": ["old.stl"]}), encoding="utf-8")
    make_model(root, "Home/Shelf/Board", title="Long board", creator_name="Jo Example")
    (root / "Home/Shelf/3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": "9a1e0c6e-0000-4000-8000-000000000c01", "title": "Shelf system",
        "created_at": "2026-01-01T00:00:00+00:00", "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    put(root, "Junk/junk.stl")
    (root / "Junk/3dbutler-ignore.json").write_text(json.dumps({"schema_version": 1, "folder": True}), encoding="utf-8")


def contents(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_an_existing_library_is_taken_over_unchanged(web, library):
    """Chosen as the library folder: all records count, and neither opening nor a rescan changes a file."""
    former_library(library)
    before = contents(library)
    for _ in range(2):
        page = html.unescape(web.get("/").text)
        assert "Wall hook" in page and "Shelf system" in page and "junk" not in page.lower().split("<main")[1]
        web.post("/rescan")
    assert contents(library) == before


def test_a_former_library_is_imported_with_its_details(web, library, source):
    """CLN-17: with "Add folder", the records of the source are read and taken over."""
    former_library(source)
    before = contents(source)
    page = web.get(PAGE, params={"path": str(source)}).text
    import_list(web, source, re.findall(r'name="selected" value="([^"]+)"', page))
    result(web)
    hook = next(p.parent for p in library.rglob("3dbutler.json") if record(p.parent)["title"] == "Wall hook")
    board = next(p.parent for p in library.rglob("3dbutler.json") if record(p.parent)["title"] == "Long board")
    assert record(hook)["keywords"] == ["gift"] and record(board)["creator_name"] == "Jo Example"
    assert json.loads((board.parent / "3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Shelf system"
    assert "old.stl" not in everything(hook) and not list(library.rglob("junk.stl"))
    assert contents(source) == before


# --- a model in a model whose own record cannot be read (Q-440) ----------------------------------------------------

@pytest.fixture
def broken(source):
    """Box/ with a record that cannot be read, and the model Lid in it."""
    make_model(source, "Box", files=("box.stl",))
    make_model(source, "Box/Lid", files=("lid.stl",), creator_name="Jo Example",
               file_info={"lid.stl": {"part_name": "cap"}})
    (source / "Box/3dbutler.json").write_text("{x", encoding="utf-8")
    return source / "Box"


NOT_READ = "all details, since the record cannot be read"


def test_the_list_asks_about_it(web, source, broken):
    """AC-FLD-11."""
    put(source, "Pot/pot.stl")
    page = html.unescape(web.get(PAGE, params={"path": str(source)}).text)
    assert "What is this folder?" in page and "A model with other models in it" in page
    assert f"Not taken over: {NOT_READ}" in page and "it could not be read" not in page


@pytest.mark.parametrize(("answer", "models"), [("one", ["Box"]), ("several", ["Box/Lid", "Box/box"]),
                                                ("group", ["Box/Lid"])])
def test_it_is_imported_as_answered(web, library, source, broken, answer, models):
    """AC-FLD-11: Lid keeps what the answer lets it keep."""
    put(source, "Pot/pot.stl")
    before = everything(source)
    import_list(web, source, ["Box"], **{"answer:Box": answer})
    assert NOT_READ in result(web)
    assert sorted(p.parent.relative_to(library).as_posix() for p in library.rglob("3dbutler.json")) == models
    if answer == "one":
        assert record(library / "Box")["file_info"]["Lid/lid.stl"]["part_name"] == "cap"
    else:
        assert record(library / "Box/Lid")["creator_name"] == "Jo Example"
    assert everything(source) == before


def test_the_chosen_folder_is_asked_about(web, library, broken):
    """AC-FLD-11: chosen by itself, too."""
    page = html.unescape(web.get(PAGE, params={"path": str(broken)}).text)
    assert "It is a model and contains other models: Lid." in page and NOT_READ in page
    assert "Its 3D Butler details are taken over" not in page
    web.post(PAGE, data={"path": str(broken), "previewed": str(broken), "title": "Box", "category": "", "answer": "one"})
    assert record(library / "Box")["title"] == "Box"


def test_in_the_library_it_stays_a_problem(web, library):
    """AC-FLD-11: nothing is asked, and the record can be repaired."""
    make_model(library, "Box")
    make_model(library, "Box/Lid")
    (library / "Box/3dbutler.json").write_text("{x", encoding="utf-8")
    web.post("/rescan")
    page = html.unescape(web.get("/").text)
    assert "Details cannot be read" in page and "not sure about" not in page
    assert (library / "Box/3dbutler.json").read_text(encoding="utf-8") == "{x"


# --- several spaces in a row (Q-456) ----------------------------------------------------------------------------

def test_a_new_model_has_no_double_spaces(web, library):
    """AC-ADD-38: neither in its title nor in its folder; the hint agrees with it."""
    assert add_model(web, "clip.stl", title=" Lid   rack ").status_code == 303
    assert record(library / "Home/Lid rack")["title"] == "Lid rack"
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
        assert record(library / title)["title"] == title
    assert record(library / "Pot rack")["creator_name"] == "Maker Max"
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
    assert {p.name: record(p)["title"] for p in group.iterdir() if p.is_dir()} == {"Lid rack": "Lid rack", "Pot rack": "Pot rack"}


def test_an_adopted_folder_is_called_as_it_is(web, library):
    """ADD-03: nothing is renamed, and files named after the folder are still recognized."""
    put(library, "Lid  rack/Lid  rack - left.stl")
    web.post("/rescan")
    assert record(library / "Lid  rack")["title"] == "Lid  rack"
