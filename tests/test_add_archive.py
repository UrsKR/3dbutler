""""Add folder / archive" with a ZIP archive (specs/areas/adding.md)."""

import io
import re
import shutil
import stat
import struct
import time
import zipfile
from html import unescape
from urllib.parse import quote

import pytest
from conftest import (
    SIDECAR,
    STL_BYTES,
    client_for,
    import_page,
    make_group,
    make_model,
    put,
    sidecar,
    tree,
)

from threedbutler import unpacking
from threedbutler.picker import BrowserPicker, PickerKind

PAGE = "/models/import-folder"
OLD = (2001, 9, 9, 1, 46, 40)
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e44"


def pack(archive, *names, date=OLD, content=STL_BYTES):
    """A ZIP archive with these files."""
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        for name in names:
            info = zipfile.ZipInfo("x", date)
            info.filename = name  # as it is, also with "\\" on Windows
            target.writestr(info, content)
    return archive


@pytest.fixture
def cache(tmp_path):
    return tmp_path / "cache"


@pytest.fixture
def web(config_dir, library, cache):
    return client_for(config_dir, library, cache_dir=cache)


@pytest.fixture
def downloads(tmp_path):
    return tmp_path / "Downloads"  # ends the proposal (DEP-12)


def unpacked(cache):
    return [p for p in (cache / "unpacked").rglob("*") if p.is_file()] if (cache / "unpacked").exists() else []


def show(web, archive, **params):
    return web.get(PAGE, params={"path": str(archive), **params})


def field(page, name):
    return unescape(re.search(rf'<input id="{name}"[^>]* value="([^"]*)"', page).group(1))


def add(web, archive, title, category="", **data):
    return web.post(PAGE, data={"path": str(archive), "previewed": str(archive), "title": title, "category": category, **data})


def alert(page):
    return unescape(re.search(r'<p class="error" role="alert">(.*?)</p>', page, re.DOTALL).group(1))


def files(folder):
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and p.name != SIDECAR)


# --- as if it were a folder (ADD-31, ADD-63 to ADD-65) ------------------------------------------------------

def test_a_single_model(web, library, cache, downloads):
    """AC-ADD-51 (ADD-31, ADD-64, ADD-65), AC-ADD-56 (ADD-66)."""
    archive = pack(downloads / "Home" / "Hook.zip", "hook.stl", "photo.jpg")
    before = archive.read_bytes()
    page = show(web, archive)
    assert page.status_code == 200 and field(page.text, "title") == "Hook" and field(page.text, "category") == "Home"
    assert f"<code data-chosen-folder>{archive}</code>" in page.text and str(cache) not in page.text
    assert not files(library)
    assert add(web, archive, "Hook", "Home").status_code == 200
    assert files(library / "Home" / "Hook") == ["hook.stl", "photo.jpg"]
    assert sidecar(library / "Home" / "Hook")["title"] == "Hook"
    assert archive.read_bytes() == before and not unpacked(cache)


def test_one_folder_around_everything(web, library, downloads):
    """AC-ADD-52 (ADD-63); what is ignored does not count (ADD-69)."""
    archive = pack(downloads / "download-123.zip", "Hook/hook.stl", "Hook/images/a.jpg", "__MACOSX/Hook/._hook.stl", ".DS_Store")
    page = show(web, archive).text
    assert field(page, "title") == "Hook" and field(page, "category") == ""
    add(web, archive, "Hook")
    assert files(library / "Hook") == ["hook.stl", "images/a.jpg"]


def test_several_folders_are_listed(web, library, cache, downloads):
    """AC-ADD-53 (ADD-31), AC-ADD-56 (ADD-66): what is left can be imported afterwards, and then nothing unpacked is left."""
    archive = pack(downloads / "Set.zip", "Knight/knight.stl", "Toys/Dragon/dragon.stl")
    page = show(web, archive).text
    assert re.findall(r'name="selected" value="([^"]*)"', page) == ["Knight", "Toys/Dragon"]
    assert f'<input type="hidden" name="path" value="{archive}">' in page and str(cache) not in page
    web.post("/models/bulk-import", data={"path": str(archive), "selected": ["Knight"]})
    page = import_page(web)
    assert re.findall(r'name="selected" value="([^"]*)"', page) == ["Toys/Dragon"]
    assert f'<input type="hidden" name="path" value="{archive}">' in page and str(cache) not in page
    web.post("/models/bulk-import", data={"path": str(archive), "selected": ["Toys/Dragon"]})
    import_page(web)
    assert files(library) == ["Knight/knight.stl", "Toys/Dragon/dragon.stl"]
    deadline = time.monotonic() + 10
    while unpacked(cache) and time.monotonic() < deadline:
        time.sleep(0.02)
    assert not unpacked(cache)


def test_the_list_as_one_group(web, library, downloads):
    """ADD-31, ADD-64 (GRP-28): the title is that of the archive, the category that of the folders above it."""
    archive = pack(downloads / "Home" / "Set.zip", "Knight/knight.stl", "Dragon/dragon.stl")
    page = show(web, archive).text
    page = web.post("/models/bulk-import", data={"path": str(archive), "as_group": "1", "update": "1",
                                                 "selected": ["Knight", "Dragon"]}).text
    assert field(page, "title") == "Set" and field(page, "category") == "Home"


def test_an_unclear_archive_is_asked_about(web, library, downloads):
    """AC-ADD-53 (ADD-31)."""
    archive = pack(downloads / "Home" / "Box.zip", "box.3mf", "Lid/lid.stl")
    page = show(web, archive).text
    assert "What is this folder?" in page and field(page, "category") == "Home"
    add(web, archive, "Box", "Home", answer="group")
    import_page(web)
    assert files(library / "Home" / "Box") == ["3dbutler-group.json", "Lid/lid.stl", "box.3mf"]


def test_the_question_about_known_models(web, library, downloads):
    """AC-ADD-54 (ADD-31, ADD-55)."""
    make_model(library, "Home/Old hook", files=("hook.stl",))
    web.post("/rescan")
    archive = pack(downloads / "Hook.zip", "hook.stl")
    show(web, archive)
    question = web.post(f"{PAGE}/known", data={"path": str(archive), "previewed": str(archive), "title": "Hook", "category": ""})
    assert question.status_code == 200 and "Old hook" in question.text


def test_an_archive_into_a_group(web, library, downloads):
    """ADD-31, DLG-23."""
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Peg")
    web.post("/rescan")
    archive = pack(downloads / "Hook.zip", "hook.stl")
    assert 'data-fixed-group>' in show(web, archive, group=SHELF).text
    add(web, archive, "Hook", group=SHELF)
    assert files(library / "Home" / "Shelf" / "Hook") == ["hook.stl"]


@pytest.mark.parametrize(("place", "category"), [("Home/Kitchen/Hook", "Home / Kitchen"), ("Hook", ""), ("Home/Shelf/Hook", "Home")])
def test_an_archive_in_the_library(web, library, place, category):
    """AC-ADD-60 (ADD-64, ADD-65)."""
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, place)
    archive = pack(library / place / "parts" / "more.zip", "more.stl")
    page = show(web, archive).text
    assert field(page, "title") == "more" and field(page, "category") == category
    add(web, archive, "more", category)
    assert archive.is_file() and files(library.joinpath(*filter(None, category.split(" / "))) / "more") == ["more.stl"]


def test_the_dates_of_the_files(web, library, downloads):
    """AC-ADD-59 (ADD-69)."""
    archive = pack(downloads / "Hook.zip", "hook.stl")
    show(web, archive)
    add(web, archive, "Hook")
    assert time.localtime((library / "Hook" / "hook.stl").stat().st_mtime)[:6] == OLD


# --- names (ADD-68, ADD-69) ---------------------------------------------------------------------------------

def test_nothing_is_written_elsewhere(tmp_path):
    """AC-ADD-58 (ADD-68)."""
    archive = pack(tmp_path / "Bad.zip", "../../evil.stl", "/abs.stl", "a:b.stl", "part.stl", "Part.stl", "C:\\up\\c.stl", " ./x.stl")
    folder = unpacking.unpack(archive, tmp_path / "into")
    assert files(tmp_path) == sorted(["Bad.zip", *(f"into/Bad/{name}" for name in (
        "evil.stl", "abs.stl", "a-b.stl", "part.stl", "Part (2).stl", "C-/up/c.stl", "unnamed/x.stl"))])
    assert folder == tmp_path / "into" / "Bad"


def test_folders_and_files_of_the_same_name(tmp_path):
    """ADD-68: folders that differ only in case are one, and a file does not take the place of a folder."""
    archive = pack(tmp_path / "Same.zip", "Set/a.stl", "set/a.stl", "x", "X/b.stl")
    folder = unpacking.unpack(archive, tmp_path / "into")
    assert files(folder) == ["Set/a (2).stl", "Set/a.stl", "X (2)/b.stl", "x"]


def test_what_is_left_out(tmp_path):
    """ADD-69; links could lead anywhere."""
    archive = pack(tmp_path / "Mac.zip", "a.stl", "b.stl", ".hidden/c.stl", "sub/Thumbs.db", "__MACOSX/._a.stl",
                   "__MACOSX/a.stl")
    with zipfile.ZipFile(archive, "a") as target:
        link = zipfile.ZipInfo("link.stl")
        link.create_system, link.external_attr = 3, (stat.S_IFLNK | 0o777) << 16
        target.writestr(link, "/etc/passwd")
    assert files(unpacking.unpack(archive, tmp_path / "into")) == ["a.stl", "b.stl"]


def test_many_files(tmp_path):
    """ADD-61, ADD-68: checking the names does not take longer and longer."""
    archive = pack(tmp_path / "Many.zip", *(f"{i}.stl" for i in range(5000)))
    started = time.monotonic()
    assert len(files(unpacking.unpack(archive, tmp_path / "into"))) == 5000
    assert time.monotonic() - started < 30


# --- refused (ADD-67) ---------------------------------------------------------------------------------------

def locked(archive):
    """The archive with the mark for a password at each file."""
    data = bytearray(archive.read_bytes())
    for mark, offset in ((b"PK\3\4", 6), (b"PK\1\2", 8)):
        at = data.find(mark)
        while at >= 0:
            struct.pack_into("<H", data, at + offset, 1)
            at = data.find(mark, at + 4)
    archive.write_bytes(data)


def damaged(archive):
    archive.write_bytes(archive.read_bytes()[:40])


def damaged_inside(archive):
    data = bytearray(archive.read_bytes())
    data[45] ^= 0xFF
    archive.write_bytes(data)


def packed_otherwise(archive):
    data = bytearray(archive.read_bytes())
    struct.pack_into("<H", data, data.find(b"PK\1\2") + 10, 9)
    archive.write_bytes(data)


@pytest.mark.parametrize(("spoil", "reason"), [
    (locked, "password"), (damaged, "damaged"), (damaged_inside, "damaged"), (packed_otherwise, "cannot read")])
def test_an_archive_that_cannot_be_used(web, library, cache, downloads, spoil, reason):
    """AC-ADD-57 (ADD-67)."""
    archive = pack(downloads / "Hook.zip", "hook.stl")
    spoil(archive)
    page = show(web, archive)
    assert page.status_code == 400 and reason in alert(page.text) and "Hook.zip" in alert(page.text)
    assert field(page.text, "path") == str(archive)
    assert not unpacked(cache) and not files(library)


def test_too_little_room(web, cache, downloads, monkeypatch):
    """AC-ADD-57 (ADD-67): nothing is unpacked; the message names what is needed and what is free. A large archive
    is refused at once, without the question of ADD-71."""
    monkeypatch.setattr(unpacking, "ASK_ABOVE", 1024 * 1024)
    archive = pack(downloads / "Hook.zip", "hook.stl", content=b"x" * 3 * 1024 * 1024)
    monkeypatch.setattr(shutil, "disk_usage", lambda path: shutil._ntuple_diskusage(10, 8, 2 * 1024 * 1024))
    page = show(web, archive)
    assert page.status_code == 400 and "3.0 MB" in alert(page.text) and "2.0 MB" in alert(page.text)
    assert not unpacked(cache)


def test_a_full_disk_while_unpacking(web, cache, downloads, monkeypatch):
    """AC-ADD-57 (ADD-67)."""
    archive = pack(downloads / "Hook.zip", "hook.stl", "peg.stl")
    written = []

    def fail(stream, out, length=0):
        written.append(out.name)
        if len(written) == 2:
            raise OSError(28, "No space left on device")
        out.write(stream.read())
    monkeypatch.setattr(shutil, "copyfileobj", fail)
    page = show(web, archive)
    assert page.status_code == 400 and "No space left on device" in alert(page.text)
    assert len(written) == 2 and not unpacked(cache)


def test_no_model_files(web, cache, downloads):
    """ADD-31, ADD-46: known from the list of files, so nothing is unpacked."""
    page = show(web, pack(downloads / "Docs.zip", "readme.pdf", "more/notes.txt"))
    assert page.status_code == 400 and "contains no model file" in alert(page.text) and not unpacked(cache)


def test_other_files_are_refused(web, downloads):
    """ADD-31."""
    put(downloads, "notes.txt", "Hook.zip")
    assert "neither a folder nor a ZIP archive" in alert(show(web, downloads / "notes.txt").text)
    assert "damaged" in alert(show(web, downloads / "Hook.zip").text)
    assert "does not exist" in alert(show(web, downloads / "Gone.zip").text)


def test_a_folder_named_like_an_archive(web, library, downloads):
    """ADD-31: it is a folder all the same."""
    put(downloads, "Hook.zip/hook.stl")
    assert field(show(web, downloads / "Hook.zip").text, "title") == "Hook.zip"


# --- the question for large ones (ADD-71) -------------------------------------------------------------------

def test_a_large_archive_is_asked_about(web, library, cache, downloads, monkeypatch):
    """AC-ADD-62 (ADD-71)."""
    assert unpacking.ASK_ABOVE == 500 * 1024 * 1024
    monkeypatch.setattr(unpacking, "ASK_ABOVE", 2 * 1024 * 1024)
    archive = pack(downloads / "Hook.zip", "hook.stl", content=STL_BYTES + b" " * 3 * 1024 * 1024)
    page = show(web, archive)
    assert page.status_code == 200 and "3.0 MB" in page.text and "free" in page.text
    assert '<button type="submit" class="primary">Unpack</button>' in page.text and not unpacked(cache)
    page = show(web, archive, unpack="1").text
    assert field(page, "title") == "Hook" and unpacked(cache)
    assert field(show(web, archive).text, "title") == "Hook"  # once is enough
    add(web, archive, "Hook")
    assert files(library / "Hook") == ["hook.stl"]


def test_a_smaller_archive_is_not_asked_about(web, downloads, monkeypatch):
    """AC-ADD-62 (ADD-71): the limit itself is not above it."""
    archive = pack(downloads / "Hook.zip", "hook.stl")
    monkeypatch.setattr(unpacking, "ASK_ABOVE", len(STL_BYTES))
    assert field(show(web, archive).text, "title") == "Hook"


# --- the unpacked copy (ADD-66) -----------------------------------------------------------------------------

def test_the_copy_goes_when_something_else_is_chosen(web, cache, downloads):
    """AC-ADD-56 (ADD-66)."""
    first, second = (pack(downloads / f"{name}.zip", f"{name}.stl") for name in ("one", "two"))
    show(web, first)
    show(web, second)
    assert [p.name for p in unpacked(cache)] == ["two.stl"]
    show(web, put(downloads / "Lamp", "lamp.stl"))
    assert not unpacked(cache)


def test_the_copy_goes_at_the_start(web, config_dir, library, cache, downloads):
    """AC-ADD-56 (ADD-66); the page that was open still works, since the archive is unpacked again."""
    archive = pack(downloads / "Hook.zip", "hook.stl")
    show(web, archive)
    assert unpacked(cache)
    again = client_for(config_dir, cache_dir=cache)
    assert not unpacked(cache)
    add(again, archive, "Hook")
    assert files(library / "Hook") == ["hook.stl"] and not unpacked(cache)


def test_an_archive_is_unpacked_once(web, downloads, monkeypatch):
    """ADD-66: not for every page and question, but again when it has changed."""
    calls, original = [], unpacking.unpack
    monkeypatch.setattr(unpacking, "unpack", lambda *args: calls.append(args) or original(*args))
    archive = pack(downloads / "Hook.zip", "hook.stl")
    show(web, archive)
    show(web, archive)
    assert len(calls) == 1
    pack(archive, "other.stl", "more.stl")
    assert "more.stl" in show(web, archive).text and len(calls) == 2


def test_the_copy_stays_while_an_import_runs(web, cache, downloads, monkeypatch):
    """ADD-66: a page opened before cannot take the files away from the import."""
    first, second = (pack(downloads / f"{name}.zip", f"{name}.stl") for name in ("one", "two"))
    show(web, first)
    monkeypatch.setattr(web.app.state.butler, "import_running", lambda: True)
    page = add(web, second, "two")
    assert page.status_code == 400 and "import is running" in alert(page.text)
    add(web, put(downloads / "Lamp", "lamp.stl"), "Lamp")
    assert [p.name for p in unpacked(cache)] == ["one.stl"]


# --- names on the pages, the folder browser, "Add model" (ADD-62, ADD-70) -----------------------------------

def test_the_name_everywhere(web, library):
    """ADD-62."""
    make_model(library, "Hook")
    for address in ("/", "/models/new", PAGE):
        assert "Add folder / archive" in web.get(address).text
        assert not re.search(r"Add folder(?! / archive)", web.get(address).text)
    page = web.get(PAGE).text
    assert '<label for="path">Folder or ZIP archive</label>' in page and 'data-pick="folder-or-archive"' in page


def test_the_folder_browser_shows_archives(tmp_path, web):
    """AC-ADD-55 (ADD-62)."""
    put(tmp_path / "Look", "Hook.zip", "Upper.ZIP", ".hidden.zip", "a.stl", "Folder/b.stl")
    listing = BrowserPicker().list_entries(tmp_path / "Look", PickerKind.FOLDER_OR_ARCHIVE)
    assert [(e.name, e.type) for e in listing.entries] == [
        ("Folder", "directory"), ("Hook.zip", "archive"), ("Upper.ZIP", "archive")]
    answer = web.get("/api/picker", params={"kind": "directory", "path": str(tmp_path / "Look")}).json()
    assert [e["name"] for e in answer["entries"]] == ["Folder"]


@pytest.mark.parametrize("names", [["Hook.zip"], ["Hook.zip", "notes.txt"]])
def test_only_an_archive_in_add_model(web, library, names):
    """AC-ADD-61 (ADD-70)."""
    page = web.post("/models", data={"title": "Hook"}, files=[("files", (name, io.BytesIO(b"PK"))) for name in names])
    assert page.status_code == 400 and "Hook.zip" in alert(page.text)
    assert '<a href="/models/import-folder" data-dialog>Add folder / archive</a>' in alert(page.text) and not files(library)


def test_an_archive_beside_a_model_file(web, library):
    """AC-ADD-61 (ADD-70): it is copied as it is, also into a model that is there already (FIL-05)."""
    web.post("/models", data={"title": "Hook"}, files=[("files", ("hook.stl", io.BytesIO(STL_BYTES))),
                                                        ("files", ("Hook.zip", io.BytesIO(b"PK")))])
    assert files(library / "Hook") == ["Hook.zip", "hook.stl"]
    web.post(f"/models/{sidecar(library / 'Hook')['id']}/files", files=[("files", ("More.zip", io.BytesIO(b"PK")))])
    assert files(library / "Hook") == ["Hook.zip", "More.zip", "hook.stl"]


def test_a_path_with_special_characters(web, downloads):
    """ADD-31: the archive is found again from the address of the page."""
    archive = pack(downloads / "Hook & peg #1.zip", "hook.stl")
    assert field(web.get(f"{PAGE}?path={quote(str(archive))}").text, "title") == "Hook & peg #1"
    assert tree(downloads) == {"Hook & peg #1.zip": archive.read_bytes()}
