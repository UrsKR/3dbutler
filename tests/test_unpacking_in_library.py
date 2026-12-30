"""Unpacking ZIP archives in the library (specs/areas/sorting.md)."""

import errno
import re
import shutil
import zipfile
from html import unescape

import pytest
from conftest import (
    GROUP_FILE,
    SIDECAR,
    STL_BYTES,
    client_for,
    make_group,
    make_model,
    put,
    sidecar,
    tree,
)

from threedbutler import archive_folders, placing, sorting, unpacking
from threedbutler.import_rows import find
from threedbutler.library import Library, ProblemKind, Reason
from threedbutler.web import folder_problems

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8f01"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8f01"


def pack(archive, *names, content=STL_BYTES):
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        for name in names:
            target.writestr(zipfile.ZipInfo(name, (2001, 9, 9, 1, 46, 40)), content)
    return archive


def damaged(archive):
    pack(archive, "x.stl")
    archive.write_bytes(archive.read_bytes()[:40])


@pytest.fixture
def web(config_dir, library):
    return client_for(config_dir, library)


@pytest.fixture
def knights(library):
    """The folder of the examples in the spec."""
    pack(library / "Set" / "Knight.zip", "knight.stl", "readme.txt")
    pack(library / "Set" / "Dragon.zip", "Dragon/dragon.stl")
    return library / "Set"


def files(folder):
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and not p.name.startswith("3dbutler"))


def asked(library):
    return [(q.path.relative_to(library).as_posix(), q.reason) for q in Library(library).questions]


def stamp(text):
    return re.search(r'name="stamp" value="([^"]*)"', text).group(1)


def error(text):
    return unescape(re.search(r'<p class="error" role="alert">(.*?)</p>', text, re.DOTALL).group(1))


def answer(web, path, what, *chosen, **more):
    page = web.get("/sort", params={"at": path}).text
    return web.post("/sort", data={"path": path, "answer": what, "stamp": stamp(page), "archive": list(chosen), **more})


def unpack(web, address, *chosen, **more):
    """The question before unpacking, confirmed."""
    page = web.get(address)
    assert page.status_code == 200
    return web.post(address, data={"stamp": stamp(page.text), "archive": list(chosen), **more})


# --- a folder of archives is unclear (ZIP-10, ZIP-11, ZIP-16) -----------------------------------------------

def test_a_folder_of_archives_is_asked_about(web, library, knights):
    """AC-SRT-32 (ZIP-10)."""
    before = tree(library)
    page = web.post("/rescan", data={"next": "/"}).text
    assert "3D Butler is not sure about 1 folder" in page and "found while reading" not in page
    assert asked(library) == [("Set", Reason.ARCHIVES)] and tree(library) == before


def test_the_page_names_the_archives(web, library, knights, monkeypatch):
    """AC-SRT-41 (ZIP-11), AC-SRT-37 (ZIP-16)."""
    damaged(knights / "broken.zip")
    pack(knights / "photos.zip", "photo.jpg")
    (knights / "notes.pdf").write_bytes(b"x")
    monkeypatch.setattr(shutil, "disk_usage", lambda path: shutil._ntuple_diskusage(10, 8, 3 * 1024 * 1024))
    page = web.get("/sort", params={"at": "Set"}).text
    text = " ".join(unescape(re.sub(r"<[^>]*>", " ", page)).split())
    assert "It only has ZIP archives" in text and "notes.pdf" in text
    assert f"Dragon.zip 1 file {len(STL_BYTES)} bytes" in text and f"Knight.zip 2 files {2 * len(STL_BYTES)} bytes" in text
    assert "broken.zip It is damaged" in text and "photos.zip It has no model file" in text
    assert f"{3 * len(STL_BYTES)} bytes" in text and "3.0 MB" in text
    assert re.findall(r'<input type="checkbox" name="archive" value="([^"]*)"[^>]* checked', page) == ["Dragon.zip", "Knight.zip"]
    assert 'value="broken.zip"' not in page and not re.search(r'type="radio"[^>]* checked', page)
    assert not re.search(r'name="delete"[^>]* checked', page)


@pytest.mark.parametrize("make", [
    lambda folder: damaged(folder / "broken.zip"),
    lambda folder: pack(folder / "photos.zip", "photo.jpg"),
    lambda folder: (folder.mkdir(), (folder / "parts.rar").write_bytes(b"Rar!"))])
def test_without_a_usable_archive(library, make):
    """AC-SRT-37 (ZIP-10, ZIP-16)."""
    make(library / "Set")
    index = Library(library)
    assert not index.questions and [p.kind for p in index.problems] == [ProblemKind.ONLY_OTHER_FILES]


@pytest.mark.parametrize("others", [["Set/part.stl"], ["Set/Sub/part.stl"]])
def test_with_model_files_it_is_none(library, knights, others):
    put(library, *others)
    assert ("Set", Reason.ARCHIVES) not in asked(library)


def test_only_the_highest_folder_is_asked_about(library, knights):
    """ZIP-10, CLN-25."""
    pack(knights / "More" / "Orc.zip", "orc.stl")
    assert asked(library) == [("Set", Reason.ARCHIVES)]


def test_such_a_folder_is_still_refused_in_an_import(web, tmp_path):
    """Q-523."""
    source = tmp_path / "Downloads" / "Set"
    pack(source / "Knight.zip", "knight.stl")
    page = web.get("/models/import-folder", params={"path": str(source)})
    assert page.status_code == 400 and "contains no model file" in page.text


def test_a_list_of_folders_to_import_leaves_it_out(tmp_path):
    """Q-523."""
    pack(tmp_path / "Set" / "Knight.zip", "knight.stl")
    put(tmp_path, "Hook/hook.stl")
    assert [found.folder.name for found in find(tmp_path)[0]] == ["Hook"]


# --- several archives (ZIP-13) ------------------------------------------------------------------------------

def test_a_group(web, library, knights):
    """AC-SRT-33, AC-SRT-42 (ZIP-13, ZIP-18)."""
    assert "Set is a group now." in answer(web, "Set", "group", "Knight.zip", "Dragon.zip").text
    assert files(knights) == ["Dragon.zip", "Dragon/dragon.stl", "Knight.zip", "Knight/knight.stl", "Knight/readme.txt"]
    index = Library(library)
    assert [m.record.title for m in index.groups[0].member_models] == ["Dragon", "Knight"] and not index.questions
    assert sidecar(knights / "Knight")["keywords"] == ["auto-adopted"]
    assert (knights / "Knight" / "knight.stl").stat().st_mtime < 1_100_000_000  # ADD-69
    assert not list(library.glob(".3dbutler*"))


def test_several_models(web, library, knights):
    """AC-SRT-33 (ZIP-13)."""
    assert "Set is a category" in answer(web, "Set", "several", "Knight.zip", "Dragon.zip").text
    index = Library(library)
    assert [(m.record.title, m.path) for m in index.models] == [("Dragon", ("Set",)), ("Knight", ("Set",))]
    assert not index.groups and not index.questions


def test_one_model(web, library, knights):
    """AC-SRT-33 (ZIP-13)."""
    answer(web, "Set", "one", "Knight.zip", "Dragon.zip")
    record = sidecar(knights)
    assert {n: i["part_name"] for n, i in record["file_info"].items()} == {
        "Dragon/dragon.stl": "Dragon", "Knight/knight.stl": "Knight", "Knight/readme.txt": "Knight"}
    assert [p.parent for p in library.rglob(SIDECAR)] == [knights]


def test_only_the_ticked_ones(web, library, knights):
    """AC-SRT-43 (ZIP-13, ZIP-18): the other one stays, and the list of problems offers it."""
    answer(web, "Set", "several", "Knight.zip", delete="1")
    assert files(knights) == ["Dragon.zip", "Knight/knight.stl", "Knight/readme.txt"]
    page = web.get("/").text
    assert 'href="/unpack?path=Set"' in page and ">Unpack archive</a>" in page


def test_only_the_ticked_ones_in_a_group(web, library, knights):
    """AC-SRT-43 (ZIP-13)."""
    answer(web, "Set", "group", "Knight.zip", delete="1")
    group = Library(library).groups[0]
    assert [m.record.title for m in group.member_models] == ["Knight"] and [f.name for f in group.files] == ["Dragon.zip"]


@pytest.mark.parametrize("what", ["one", "several", "group"])
def test_without_a_tick(web, library, knights, what):
    """ZIP-13."""
    before = tree(library)
    refused = answer(web, "Set", what)
    assert refused.status_code == 400 and "tick" in error(refused.text) and tree(library) == before
    assert not re.search(r'name="archive"[^>]* checked', refused.text)


def test_no_group_with_several_folders_in_an_archive(web, library, knights):
    """AC-SRT-36 (ZIP-13): possible as soon as this archive is left out."""
    pack(knights / "Both.zip", "A/a.stl", "B/b.stl")
    page = web.get("/sort", params={"at": "Set"}).text
    assert "Not possible with Both.zip. To form a group, every archive needs model files directly in its folder." in page
    assert re.search(r'value="group"[^>]* disabled', page) and page.count("data-not-in-group") == 1
    before = tree(library)
    refused = answer(web, "Set", "group", "Both.zip", "Knight.zip")
    assert refused.status_code in (400, 409) and "Both.zip" in error(refused.text) and tree(library) == before
    answer(web, "Set", "group", "Knight.zip")
    assert (knights / GROUP_FILE).is_file()


def test_an_unclear_archive_is_asked_about_afterwards(web, library, knights):
    """ZIP-13, CLN-10."""
    pack(knights / "Box.zip", "box.3mf", "Lid/lid.stl")
    page = answer(web, "Set", "several", "Box.zip", "Knight.zip").text
    assert "<code>Set/Box</code>" in page and asked(library) == [("Set/Box", Reason.OWN_FILES)]


def test_archives_named_after_kinds_of_files(web, library):
    """CLN-25: the answer was given already."""
    pack(library / "Dragon" / "STL.zip", "d.stl")
    pack(library / "Dragon" / "Supported.zip", "s.stl")
    answer(web, "Dragon", "several", "STL.zip", "Supported.zip")
    assert asked(library) == [] and len(Library(library).models) == 2


def test_a_folder_of_archives_in_a_group(web, library):
    """ZIP-13, CLN-26."""
    group = make_group(library, "Shelf", id=SHELF)
    make_model(group, "Hook")
    pack(group / "Set" / "Knight.zip", "knight.stl")
    pack(group / "Set" / "Dragon.zip", "A/a.stl", "B/b.stl")
    page = web.get("/sort", params={"at": "Shelf/Set"}).text
    assert re.findall(r'type="radio" name="answer" value="(\w+)"', page) == ["one", "ignore"]
    answer(web, "Shelf/Set", "one", "Knight.zip", "Dragon.zip")
    assert [m.record.title for m in Library(library).groups[0].member_models] == ["Hook", "Set"]


def test_a_name_that_is_taken(web, library, knights):
    """AC-SRT-40 (ZIP-17)."""
    put(knights, "Knight/info.pdf")
    answer(web, "Set", "several", "Knight.zip")
    assert files(knights / "Knight (2)") == ["knight.stl", "readme.txt"] and files(knights / "Knight") == ["info.pdf"]


def test_archives_with_the_same_folder_in_them(web, library):
    """ZIP-17, ADD-63."""
    for name in ("one.zip", "two.zip"):
        pack(library / "Set" / name, "Hook/hook.stl")
    answer(web, "Set", "several", "one.zip", "two.zip")
    assert files(library / "Set") == ["Hook (2)/hook.stl", "Hook/hook.stl", "one.zip", "two.zip"]


def test_records_in_an_archive_are_left_out(web, library, knights):
    """ZIP-17: otherwise a model could be there twice."""
    pack(knights / "Knight.zip", "knight.stl", SIDECAR, "Sub/" + GROUP_FILE)
    answer(web, "Set", "several", "Knight.zip")
    assert files(knights / "Knight") == ["knight.stl"] and sidecar(knights / "Knight")["title"] == "Knight"


def test_a_member_on_another_disk(web, library, knights, monkeypatch):
    """ZIP-15: files and folders are copied where they cannot be renamed, and taken back."""
    def another_disk(*args):
        raise OSError(errno.EXDEV, "Cross-device link")
    monkeypatch.setattr(placing.os, "rename", another_disk)
    before = tree(library)
    with monkeypatch.context() as patch:
        patch.setattr(sorting, "_write_group", another_disk)
        assert answer(web, "Set", "group", "Knight.zip", "Dragon.zip").status_code == 409
    assert tree(library) == before
    pack(library / "Hook" / "x.zip", "hook.stl")
    web.post("/rescan")
    answer(web, "Hook", "unpack")
    assert files(library / "Hook") == ["hook.stl", "x.zip"] and not list(library.glob(".3dbutler*"))


# --- one archive (ZIP-12) -----------------------------------------------------------------------------------

def test_one_archive_becomes_the_model(web, library):
    """AC-SRT-34 (ZIP-12)."""
    pack(library / "Hook" / "download-123.zip", "Hook v2/hook.stl", "Hook v2/img/photo.jpg")
    page = web.get("/sort", params={"at": "Hook"}).text
    assert "only has a ZIP archive with" in page and "becomes a model" in page and ">Unpack</button>" in page and 'type="radio"' not in page
    assert "Hook is one model now." in answer(web, "Hook", "unpack", "download-123.zip").text
    assert files(library / "Hook") == ["download-123.zip", "hook.stl", "img/photo.jpg"]
    assert [(m.record.title, m.path) for m in Library(library).models] == [("Hook", ())]


def test_files_of_the_folder_are_never_replaced(web, library):
    """ZIP-17: also those that differ only in case, which some systems do not tell apart."""
    pack(library / "Hook" / "x.zip", "hook.stl", "ReadMe.txt", "img/new.jpg")
    put(library / "Hook", "readme.txt", "img/old.jpg", content=b"mine")
    answer(web, "Hook", "unpack")
    assert files(library / "Hook") == ["ReadMe (2).txt", "hook.stl", "img (2)/new.jpg", "img/old.jpg", "readme.txt", "x.zip"]
    assert (library / "Hook" / "readme.txt").read_bytes() == b"mine"


def test_one_unclear_archive(web, library):
    """AC-SRT-35 (ZIP-12)."""
    pack(library / "Box" / "x.zip", "box.3mf", "Lid/lid.stl")
    assert "asks what the folder is" in web.get("/sort", params={"at": "Box"}).text
    page = answer(web, "Box", "unpack", "x.zip").text
    assert "<code>Box</code>" in page and 'value="one"' in page and asked(library) == [("Box", Reason.OWN_FILES)]


def test_one_archive_with_several_folders(web, library):
    """ZIP-12."""
    pack(library / "Figures" / "x.zip", "Knight/k.stl", "Dragon/d.stl")
    assert "level of a category" in web.get("/sort", params={"at": "Figures"}).text
    answer(web, "Figures", "unpack", "x.zip")
    assert [(m.record.title, m.path) for m in Library(library).models] == [("Dragon", ("Figures",)), ("Knight", ("Figures",))]


def test_one_archive_with_kinds_of_files(web, library):
    """ZIP-12, CLN-25."""
    pack(library / "Dragon" / "x.zip", "STL/d.stl", "Supported/s.stl")
    assert "asks what the folder is" in web.get("/sort", params={"at": "Dragon"}).text
    answer(web, "Dragon", "unpack", "x.zip")
    assert asked(library) == [("Dragon", Reason.KINDS)]


def test_one_archive_in_a_group(web, library):
    """ZIP-12, CLN-26."""
    group = make_group(library, "Shelf", id=SHELF)
    make_model(group, "Hook")
    pack(group / "Set" / "x.zip", "A/a.stl", "B/b.stl")
    assert "becomes a model" in web.get("/sort", params={"at": "Shelf/Set"}).text
    answer(web, "Shelf/Set", "unpack", "x.zip")
    assert [m.record.title for m in Library(library).groups[0].member_models] == ["Hook", "Set"]


def test_ignoring(web, library, knights):
    """ZIP-14."""
    before = files(knights)
    answer(web, "Set", "ignore")
    assert files(knights) == before and asked(library) == [] and not Library(library).problems


# --- completely or not at all (ZIP-15) ----------------------------------------------------------------------

@pytest.fixture
def full_disk(monkeypatch):
    """The disk is full while the second archive is unpacked."""
    done, original = [], unpacking._write

    def write(source, info, target):
        done.append(target)
        if len(done) > 2:
            raise OSError(errno.ENOSPC, "No space left on device")
        original(source, info, target)
    monkeypatch.setattr(unpacking, "_write", write)


@pytest.mark.parametrize("what", ["one", "several", "group"])
def test_a_full_disk(web, library, knights, full_disk, what):
    """AC-SRT-38 (ZIP-15)."""
    pack(knights / "Orc.zip", "orc.stl")
    before = tree(library)
    refused = answer(web, "Set", what, "Knight.zip", "Dragon.zip", "Orc.zip", delete="1")
    assert refused.status_code == 409 and "No space left on device" in error(refused.text) and "Nothing was changed" in error(refused.text)
    assert tree(library) == before


def test_too_little_room(web, library, knights, monkeypatch):
    """ZIP-15."""
    pack(knights / "Knight.zip", "knight.stl", content=b"x" * 3 * 1024 * 1024)
    before = tree(library)
    monkeypatch.setattr(shutil, "disk_usage", lambda path: shutil._ntuple_diskusage(10, 8, 2 * 1024 * 1024))
    refused = answer(web, "Set", "one", "Knight.zip")
    assert "3.0 MB" in error(refused.text) and "2.0 MB" in error(refused.text) and tree(library) == before


@pytest.mark.parametrize("what", ["one", "group"])
def test_the_record_cannot_be_written(web, library, knights, monkeypatch, what):
    """ZIP-15: what was unpacked is gone again."""
    def fail(*args):
        raise OSError("no")
    monkeypatch.setattr(sorting, "_write_model" if what == "one" else "_write_group", fail)
    before = tree(library)
    assert answer(web, "Set", what, "Knight.zip", "Dragon.zip", delete="1").status_code == 409
    assert tree(library) == before


def test_a_replaced_archive(web, library, knights):
    """AC-SRT-39 (ZIP-15)."""
    seen = stamp(web.get("/sort", params={"at": "Set"}).text)
    pack(knights / "Knight.zip", "another.stl", "more.stl", "third.stl")
    before = tree(library)
    refused = web.post("/sort", data={"path": "Set", "answer": "group", "stamp": seen, "archive": ["Knight.zip"]})
    assert refused.status_code == 409 and "has changed" in error(refused.text) and tree(library) == before


# --- deleting the archives (ZIP-18) -------------------------------------------------------------------------

def test_the_archives_are_deleted(web, library, knights):
    """AC-SRT-42 (ZIP-18)."""
    damaged(knights / "broken.zip")
    answer(web, "Set", "group", "Knight.zip", "Dragon.zip", delete="1")
    assert files(knights) == ["Dragon/dragon.stl", "Knight/knight.stl", "Knight/readme.txt", "broken.zip"]


def test_an_archive_that_cannot_be_deleted(web, library, knights, monkeypatch):
    """ZIP-18."""
    def refuse(path):
        raise PermissionError(errno.EACCES, "Permission denied")
    monkeypatch.setattr(archive_folders, "_remove", refuse)
    page = answer(web, "Set", "group", "Knight.zip", delete="1").text
    assert "Set is a group now." in page and "Knight.zip could not be deleted: Permission denied" in page
    assert (knights / "Knight.zip").is_file()


# --- archives next to models (ZIP-19) -----------------------------------------------------------------------

@pytest.fixture
def figures(library):
    make_model(library, "Figures/Knight")
    pack(library / "Figures" / "Dragon.zip", "dragon.stl")
    (library / "Figures" / "notes.txt").write_bytes(b"x")
    return library / "Figures"


def test_an_archive_next_to_a_model(web, library, figures):
    """AC-SRT-44 (ZIP-19)."""
    before = tree(figures / "Knight")
    assert 'href="/unpack?path=Figures"' in web.get("/").text
    question = web.get("/unpack", params={"path": "Figures"}).text
    assert "Dragon.zip" in question and 'type="checkbox" name="archive"' not in question
    done = unpack(web, "/unpack?path=Figures").text
    assert "Unpacked Dragon.zip" in done and "Files outside any model folder" in done
    assert files(figures) == ["Dragon.zip", "Dragon/dragon.stl", "Knight/model.stl", "notes.txt"]
    assert tree(figures / "Knight") == before
    assert [(m.record.title, m.path) for m in Library(library).models] == [("Dragon", ("Figures",)), ("Knight", ("Figures",))]


def test_archives_in_the_library_folder(web, library, figures):
    """AC-SRT-44, AC-SRT-42 (ZIP-19, ZIP-18): only the ticked one."""
    pack(library / "Orc.zip", "orc.stl")
    pack(library / "Elf.zip", "elf.stl")
    put(library, "New/new.stl")
    assert ">Unpack 2 archives</a>" in web.get("/").text
    unpack(web, "/unpack?path=.", "Orc.zip", delete="1")
    assert (library / "Orc" / SIDECAR).is_file() and not (library / "Orc.zip").exists() and (library / "Elf.zip").is_file()
    assert not (library / "Elf").exists() and not (library / "New" / SIDECAR).exists()  # Q-438


def ignored(library):
    return [(folder.relative_to(library).as_posix(), name) for folder, name in Library(library).ignored]


def test_an_unpacked_archive_is_ignored(web, library, figures):
    """AC-SRT-46 (ZIP-21)."""
    assert "3D Butler ignores it" in web.get("/unpack?path=Figures").text
    done = unpack(web, "/unpack?path=Figures").text
    assert "1 archive is ignored now. You can change this in the settings." in done and "/unpack?" not in done
    assert ignored(library) == [("Figures", "Dragon.zip")] and "Ask again about Dragon.zip" in web.get("/settings").text
    web.post("/problems/fix", data={"action": "ask-again", "path": "Figures", "name": "Dragon.zip", "next": "/settings"})
    assert ignored(library) == [] and "/unpack?" in web.get("/").text


def test_an_unpacked_archive_in_the_library_folder_is_ignored(web, library):
    """AC-SRT-46 (ZIP-21)."""
    pack(library / "Orc.zip", "orc.stl")
    unpack(web, "/unpack?path=.")
    assert ignored(library) == [(".", "Orc.zip")] and not Library(library).problems


def test_archives_of_separate_models_are_ignored(web, library, knights):
    """AC-SRT-46 (ZIP-21): not those that were not ticked."""
    pack(knights / "Orc.zip", "orc.stl")
    text = answer(web, "Set", "several", "Knight.zip", "Dragon.zip").text
    assert "2 archives are ignored now. You can change this in the settings." in text
    assert ignored(library) == [("Set", "Dragon.zip"), ("Set", "Knight.zip")]
    assert [p.archives for p in Library(library).problems] == [["Orc.zip"]]


def test_the_only_archive_of_a_category_is_ignored(web, library):
    """AC-SRT-46 (ZIP-21)."""
    pack(library / "Figures" / "x.zip", "Knight/k.stl", "Dragon/d.stl")
    answer(web, "Figures", "unpack", "x.zip")
    assert ignored(library) == [("Figures", "x.zip")] and not Library(library).problems


@pytest.mark.parametrize("what", ["one", "group"])
def test_archives_of_a_model_or_group_are_not_ignored(web, library, knights, what):
    """AC-SRT-46 (ZIP-21): they are in its file table."""
    answer(web, "Set", what, "Knight.zip", "Dragon.zip")
    index = Library(library)
    entry = index.models[0] if what == "one" else index.groups[0]
    assert ignored(library) == [] and {"Knight.zip", "Dragon.zip"} <= {f.name for f in entry.files}


def test_an_archive_in_a_model_is_not_ignored(web, library):
    """AC-SRT-46 (ZIP-21)."""
    pack(make_model(library, "Hook", id=ID) / "more.zip", "peg.stl")
    unpack(web, f"/models/{ID}/unpack?name=more.zip")
    assert ignored(library) == []


def test_a_deleted_archive_is_not_ignored(web, library, figures):
    """ZIP-21: a new one of the same name is reported again."""
    done = unpack(web, "/unpack?path=Figures", delete="1").text
    assert "Unpacked Dragon.zip." in done and "ignored now" not in done and not (figures / "3dbutler-ignore.json").exists()


def test_the_answer_fails_after_ignoring(web, library, monkeypatch):
    """ZIP-15, ZIP-21: the note is taken back."""
    def fail(*args):
        raise OSError("no")
    pack(library / "Dragon" / "STL.zip", "d.stl")
    pack(library / "Dragon" / "Supported.zip", "s.stl")
    monkeypatch.setattr(archive_folders, "keep_separate", fail)
    before = tree(library)
    assert answer(web, "Dragon", "several", "STL.zip", "Supported.zip").status_code == 409 and tree(library) == before


def test_nothing_is_ignored_if_unpacking_fails(web, library, figures, monkeypatch):
    """ZIP-15, ZIP-21: and nothing stays if the note cannot be written."""
    def fail(*args):
        raise OSError("no")
    monkeypatch.setattr(archive_folders, "ignore_files", fail)
    before = tree(library)
    assert unpack(web, "/unpack?path=Figures").status_code == 409 and tree(library) == before


def test_ignoring_archives(web, library, figures):
    """AC-SRT-47 (ZIP-22)."""
    damaged(figures / "broken.zip")
    page = unescape(web.post("/rescan", data={"next": "/"}).text)
    assert "Ignore broken.zip and Dragon.zip in Figures?" in page and ">Ignore 2 archives</button>" in page
    before = files(library)
    page = web.post("/problems/fix", data={"action": "ignore-archives", "path": "Figures", "next": "/"}).text
    assert "2 archives are ignored now. You can change this in the settings." in page
    assert ignored(library) == [("Figures", "broken.zip"), ("Figures", "Dragon.zip")] and files(library) == before
    assert [(p.kind, p.detail) for p in Library(library).problems] == [(ProblemKind.LOOSE_FILES, "1 file")]


def test_ignoring_an_archive_that_cannot_be_unpacked(web, library):
    """ZIP-22: also in a folder with nothing else."""
    (library / "Set").mkdir()
    damaged(library / "Set" / "broken.zip")
    page = web.post("/rescan", data={"next": "/"}).text
    assert ">Ignore archive</button>" in page and "/unpack?" not in page
    web.post("/problems/fix", data={"action": "ignore-archives", "path": "Set", "next": "/"})
    assert not Library(library).problems


def test_ignoring_archives_in_the_library_folder(web, library, figures):
    """ZIP-22."""
    damaged(library / "broken.zip")
    assert "Ignore broken.zip in the library folder?" in web.post("/rescan", data={"next": "/"}).text
    web.post("/problems/fix", data={"action": "ignore-archives", "path": ".", "next": "/"})
    assert ignored(library) == [(".", "broken.zip")]


def test_nothing_to_ignore(web, library, figures):
    """ZIP-22."""
    (figures / "Dragon.zip").unlink()
    page = web.post("/rescan", data={"next": "/"}).text
    assert "ignore-archives" not in page
    assert web.post("/problems/fix", data={"action": "ignore-archives", "path": "Figures"}).status_code == 404


def test_ignoring_fails(web, library, figures, monkeypatch):
    """ZIP-22."""
    def fail(*args):
        raise PermissionError(errno.EACCES, "Permission denied")
    web.get("/")
    monkeypatch.setattr(folder_problems, "ignore_files", fail)
    page = web.post("/problems/fix", data={"action": "ignore-archives", "path": "Figures", "next": "/"}).text
    assert "could not be ignored: Permission denied" in page and ignored(library) == []


def test_an_unclear_archive_next_to_a_model(web, library, figures):
    """ZIP-19, FIX-05."""
    pack(figures / "Dragon.zip", "box.3mf", "Lid/lid.stl")
    assert "not sure about 1 folder" in unpack(web, "/unpack?path=Figures").text


def test_loose_model_files_come_first(web, library, figures):
    """ZIP-19, FIX-01."""
    put(figures, "loose.stl")
    page = web.post("/rescan", data={"next": "/"}).text
    assert "Create model folder" in page and "/unpack?" not in page
    assert web.get("/unpack", params={"path": "Figures"}).status_code == 404


def test_problems_without_a_usable_archive(web, library, figures):
    damaged(figures / "Dragon.zip")
    assert "/unpack?" not in web.get("/").text
    assert web.get("/unpack", params={"path": "Figures"}).status_code == 404


def test_unpacking_next_to_a_model_fails(web, library, figures, monkeypatch):
    """ZIP-15, ZIP-19."""
    def fail(*args):
        raise OSError(errno.ENOSPC, "No space left on device")
    monkeypatch.setattr(unpacking, "_write", fail)
    before = tree(library)
    refused = unpack(web, "/unpack?path=Figures", delete="1")
    assert refused.status_code == 409 and "No space left" in error(refused.text) and tree(library) == before


def test_a_replaced_archive_next_to_a_model(web, library, figures):
    """ZIP-15, ZIP-19."""
    seen = stamp(web.get("/unpack?path=Figures").text)
    pack(figures / "Dragon.zip", "another.stl", "more.stl")
    before = tree(library)
    refused = web.post("/unpack?path=Figures", data={"stamp": seen})
    assert refused.status_code == 409 and "has changed" in error(refused.text) and tree(library) == before


# --- on the page of a model or group (ZIP-20) ---------------------------------------------------------------

def test_an_archive_of_a_model(web, library):
    """AC-SRT-45 (ZIP-20)."""
    hook = make_model(library, "Hook", id=ID, files=("hook.stl",), keywords=["wall"])
    pack(hook / "more.zip", "peg.stl")
    before = sidecar(hook)
    address = f"/models/{ID}/unpack?name=more.zip"
    assert f'href="{address}"' in web.get(f"/models/{ID}").text
    done = unpack(web, address)
    assert done.url.path == f"/models/{ID}" and "Unpacked more.zip" in done.text and "peg.stl" in done.text
    assert files(hook) == ["hook.stl", "more.zip", "more/peg.stl"]
    after = sidecar(hook)
    assert after.pop("file_info") == {"more/peg.stl": {"part_name": "more"}}
    before.pop("file_info", None)
    assert {key: after[key] for key in before} == before  # also the date of the change
    assert "Unpacked" not in web.get(f"/models/{ID}").text  # said once


def test_an_archive_in_a_sub_folder_of_a_model(web, library):
    """ZIP-20."""
    hook = make_model(library, "Hook", id=ID)
    pack(hook / "Extra" / "more.zip", "peg.stl")
    web.post("/rescan")
    unpack(web, f"/models/{ID}/unpack?name=Extra/more.zip", delete="1")
    assert files(hook) == ["Extra/more/peg.stl", "model.stl"]


def test_deleting_takes_the_part_name_along(web, library):
    """ZIP-18, TRS-01."""
    hook = make_model(library, "Hook", id=ID, file_info={"more.zip": {"part_name": "Extras"}})
    pack(hook / "more.zip", "peg.stl")
    unpack(web, f"/models/{ID}/unpack?name=more.zip", delete="1")
    assert "more.zip" not in sidecar(hook)["file_info"] and not (hook / "more.zip").exists()


@pytest.mark.parametrize("names", [["dragon.stl"], ["A/a.stl", "B/b.stl"], ["box.3mf", "Lid/lid.stl"]])
def test_an_archive_of_a_group(web, library, names):
    """AC-SRT-45 (ZIP-20): always one member (CLN-26)."""
    group = make_group(library, "Shelf", id=SHELF)
    make_model(group, "Hook")
    pack(group / "Dragon.zip", *names)
    done = unpack(web, f"/groups/{SHELF}/unpack?name=Dragon.zip")
    assert done.url.path == f"/groups/{SHELF}" and "Unpacked Dragon.zip" in done.text
    index = Library(library)
    assert [m.record.title for m in index.groups[0].member_models] == ["Dragon", "Hook"] and not index.questions
    assert sidecar(group / "Dragon")["keywords"] == ["auto-adopted"]


def test_an_archive_of_a_member(web, library):
    """ZIP-20: on the page of the group."""
    group = make_group(library, "Shelf", id=SHELF)
    hook = make_model(group, "Hook", files=("hook.stl",))
    pack(hook / "more.zip", "peg.stl")
    unpack(web, f"/groups/{SHELF}/unpack?name=Hook/more.zip", delete="1")
    assert files(hook) == ["hook.stl", "more/peg.stl"] and len(Library(library).models) == 1


def test_what_cannot_be_unpacked(web, library):
    """AC-SRT-45 (ZIP-16, ZIP-20): an archive with other files only can be, since a model may need them."""
    hook = make_model(library, "Hook", id=ID)
    damaged(hook / "broken.zip")
    pack(hook / "docs.zip", "manual.pdf")
    (hook / "x.rar").write_bytes(b"Rar!")
    page = web.get(f"/models/{ID}").text
    assert re.findall(r'aria-label="Unpack ([^"]*)"', page) == ["docs.zip"]
    for name in ("broken.zip", "x.rar", "model.stl", "none.zip", "../Hook/docs.zip"):
        assert web.get(f"/models/{ID}/unpack", params={"name": name}).status_code == 404


def test_an_archive_of_a_group_without_a_model_file(web, library):
    """ZIP-20: it would be no member (GRP-01)."""
    group = make_group(library, "Shelf", id=SHELF)
    pack(make_model(group, "Hook") / "docs.zip", "manual.pdf")
    pack(group / "photos.zip", "photo.jpg")
    assert re.findall(r'aria-label="Unpack ([^"]*)"', web.get(f"/groups/{SHELF}").text) == ["docs.zip"]
    assert web.get(f"/groups/{SHELF}/unpack?name=photos.zip").status_code == 404
    assert web.get(f"/groups/{SHELF}/unpack?name=Hook/docs.zip").status_code == 200


def test_unpacking_in_a_group_fails(web, library, monkeypatch):
    """ZIP-15, ZIP-20."""
    group = make_group(library, "Shelf", id=SHELF)
    make_model(group, "Hook")
    pack(group / "Dragon.zip", "dragon.stl")

    def fail(*args):
        raise OSError("no")
    monkeypatch.setattr(sorting, "_write_model", fail)
    before = tree(library)
    assert unpack(web, f"/groups/{SHELF}/unpack?name=Dragon.zip", delete="1").status_code == 409
    assert tree(library) == before
