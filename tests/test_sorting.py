"""Sorting out folders: the questions about the library, and ignoring (specs/areas/sorting.md)."""

import re

import pytest
from conftest import SIDECAR, client_for, make_model, put, tree

from threedbutler import sorting
from threedbutler.ignoring import IGNORE_NAME, ignore_files, ignored_files
from threedbutler.library import ProblemKind, Reason, scan_library
from threedbutler.sorting import GROUP, ONE, AnswerRefused, answer, look

ID, INNER = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e20", "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e21"


@pytest.fixture
def box(library):
    put(library, "Box/box.3mf", "Box/Lid/lid.stl")
    return library / "Box"


def question(root, path):
    return next(q for q in scan_library(root).questions if q.path == root / path)


def asked(root):
    return [(q.path.relative_to(root).as_posix(), q.reason) for q in scan_library(root).questions]


def give(root, path, what):
    view = look(root, question(root, path))
    answer(root, view.question, what, "auto-adopted", view.stamp)


def adopted(library):
    return sorted(p.parent.relative_to(library).as_posix() for p in library.rglob("3dbutler.json"))


def fix(web, action, path, **more):
    return web.post("/problems/fix", data={"action": action, "path": path, "next": "/", **more})


# --- the page (CLN-02, CLN-03, CLN-20) ----------------------------------------------------------------------

def test_the_question_page(box, library, client):
    """AC-FLD-04, AC-SRT-04."""
    put(library, "Dragon/STL/d.stl", "Dragon/3MF/d.3mf")
    page = client.get("/sort").text
    assert "What is this folder?" in page and "1 of 2" in page and "box.3mf" in page and "Lid" in page
    assert not re.search(r'name="answer"[^>]* checked', page) and 'href="/sort?after=Box"' in page
    page = client.get("/sort?after=Box").text
    assert "2 of 2" in page and re.search(r'value="one"[^>]* checked', page)
    page = client.get("/sort?after=Dragon").text
    assert "still not sure about 2 folders" in page and 'href="/sort"' in page
    assert client.get("/sort?at=Nothing").status_code == 404


def test_answering_leads_to_the_next_folder(box, library, client):
    put(library, "Dragon/STL/d.stl", "Dragon/3MF/d.3mf")
    stamp = look(library, question(library, "Box")).stamp
    page = client.post("/sort", data={"path": "Box", "stamp": stamp, "answer": ONE}).text
    assert "Dragon" in page and "1 of 1" in page and "Box is one model now." in page
    assert client.post("/sort", data={"path": "Box", "stamp": stamp, "answer": ONE}).status_code == 404


def test_no_answer_chosen(box, library, client):
    before = tree(library)
    stamp = look(library, question(library, "Box")).stamp
    page = client.post("/sort", data={"path": "Box", "stamp": stamp})
    assert page.status_code == 400 and "Please choose what the folder is." in page.text and tree(library) == before


def test_a_loss_is_confirmed(library, client):
    """AC-FLD-05, AC-SRT-07, CLN-07."""
    make_model(library, "Box", id=ID)
    make_model(library, "Box/Lid", id=INNER)
    before = tree(library)
    data = {"path": "Box", "stamp": look(library, question(library, "Box")).stamp, "answer": ONE}
    page = client.post("/sort", data=data).text
    assert "Lid" in page and "lost" in page and tree(library) == before
    fields = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', page))
    fields.pop("next")  # of the rescan button in the top bar
    assert fields == {**data, "confirmed": "1"}
    client.post("/sort", data=fields)
    assert not (library / "Box" / "Lid" / SIDECAR).exists()


def test_every_folder_gets_its_own_answer(library, client):
    """CLN-02: nothing is offered for several folders."""
    put(library, "A/x.stl", "A/Sub/s.stl", "B/x.stl", "B/Sub/s.stl")
    assert "checkbox" not in client.get("/sort").text
    data = {"path": "A", "stamp": look(library, question(library, "A")).stamp, "answer": ONE, "all": "1"}
    client.post("/sort", data=data)
    assert asked(library) == [("B", Reason.OWN_FILES)]


def test_the_folder_is_shown(box, library, config_dir):
    shown = []

    class Opener:
        def reveal(self, path):
            shown.append(path)

        open = reveal

    client = client_for(config_dir, library, opener=Opener())
    client.post("/sort/reveal", data={"path": "Box"})
    assert shown == [box] and client.post("/sort/reveal", data={"path": ".."}).status_code == 404


@pytest.mark.parametrize(("answer", "title", "button"), [
    ("one", "Make Vase one model?", "Make it one model"), ("group", "Make Vase a group?", "Make it a group")])
def test_losing_details(library, client, answer, title, button):
    """CLN-20."""
    make_model(library, "Vase", keywords=["home"])
    make_model(library, "Vase/Insert", keywords=["small"])
    stamp = re.search(r'name="stamp" value="([^"]+)"', client.get("/sort?at=Vase").text)[1]
    page = client.post("/sort", data={"path": "Vase", "stamp": stamp, "answer": answer}).text
    assert f"<h1>{title}</h1>" in page and f">{button}</button>" in page


def test_the_notice_about_unclear_folders(library, client):
    """CLN-01."""
    put(library, "Box/box.stl", "Box/Lid/lid.stl")
    page = client.get("/").text
    assert re.search(r'class="warning sort-notice"[^>]*>3D Butler is not sure about 1 folder\. '
                     r'<a href="/sort">Tell it what it is</a>', page)
    put(library, "Tin/tin.stl", "Tin/Lid/lid.stl")
    client.post("/rescan")
    page = client.get("/").text
    assert "not sure about 2 folders" in page and "Tell it what they are" in page
    assert "still not sure about 2 folders" in client.get("/sort?after=Tin").text


# --- completely or not at all (CLN-08) ----------------------------------------------------------------------

def test_a_changed_folder_is_not_answered(box, library, client):
    """AC-SRT-10."""
    stamp = look(library, question(library, "Box")).stamp
    put(library, "Box/Cover/cover.stl")
    before = tree(library)
    page = client.post("/sort", data={"path": "Box", "stamp": stamp, "answer": ONE})
    assert page.status_code == 409 and "has changed" in page.text and "Cover" in page.text and tree(library) == before


@pytest.mark.parametrize("what", [ONE, GROUP])
@pytest.mark.parametrize("fails", ["write", "remove"])
def test_a_failed_answer_leaves_everything_as_it_was(library, monkeypatch, what, fails):
    """AC-SRT-10."""
    make_model(library, "Box", id=ID)
    make_model(library, "Box/Lid", id=INNER)
    make_model(library, "Box/Pin")
    put(library, "Box/A/a.stl", "Box/B/b.stl")
    before = tree(library)
    name = {"write": "_write_group" if what == GROUP else "_write_model", "remove": "_remove"}[fails]
    original, calls = getattr(sorting, name), []

    def failing(*args):
        calls.append(args)
        if len(calls) == (2 if (what, fails) == (ONE, "remove") else 1):
            raise PermissionError(13, "Permission denied")
        return original(*args)

    monkeypatch.setattr(sorting, name, failing)
    with pytest.raises(AnswerRefused, match="Permission denied.*Nothing was changed"):
        give(library, "Box", what)
    assert calls and tree(library) == before


def test_a_failure_is_shown_with_the_question(box, library, client, monkeypatch):
    def failing(*_):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(sorting, "_write_model", failing)
    data = {"path": "Box", "stamp": look(library, question(library, "Box")).stamp, "answer": ONE}
    page = client.post("/sort", data=data)
    assert page.status_code == 409 and "Permission denied" in page.text and "What is this folder?" in page.text


# --- only the folder concerned is adopted (FIX-05) ----------------------------------------------------------

def test_answers_adopt_only_there(web, library):
    """AC-SRT-30: also after "Ask again"."""
    put(library, "Dragon/STL/a.stl", "Dragon/Supported/b.stl", "Box/box.stl", "Box/Lid/lid.stl", "Plain/p.stl")
    (library / "Plain/3dbutler-ignore.json").write_text('{"schema_version": 1, "folder": true}', encoding="utf-8")
    web.post("/rescan")
    put(library, "New/new.stl")
    seen = re.search(r'name="stamp" value="([^"]*)"', web.get("/sort?at=Dragon").text)[1]
    web.post("/sort", data={"path": "Dragon", "answer": "several", "stamp": seen})
    assert adopted(library) == ["Dragon/STL", "Dragon/Supported"]
    fix(web, "ask-again", "Plain", kind="folder", name="")
    assert adopted(library) == ["Dragon/STL", "Dragon/Supported", "Plain"]
    page = web.get("/sort/split?path=Box&result=dissolve").text
    web.post("/sort/split", data={
        "path": "Box", "stamp": re.search(r'name="stamp" value="([^"]*)"', page)[1], "by": "name", "result": "dissolve",
        "model": ["m0"], "title": ["box"], "file": ["box.stl"], "to": ["m0"]})
    assert adopted(library) == ["Dragon/STL", "Dragon/Supported", "Lid", "Plain", "box"]


# --- ignoring (CLN-33, CLN-29) ------------------------------------------------------------------------------

def test_ignore_note(library):
    folder = library / "Box"
    folder.mkdir()
    assert ignored_files(folder) == set()
    ignore_files(folder, ["b.txt"])
    ignore_files(folder, ["a.txt"])
    assert ignored_files(folder) == {"a.txt", "b.txt"}
    (folder / IGNORE_NAME).write_text("not json", encoding="utf-8")
    assert ignored_files(folder) == set()


def test_folder_with_only_ignored_files_is_not_reported(library):
    folder = library / "Box"
    folder.mkdir()
    (folder / "a.stl").write_bytes(b"x")
    ignore_files(folder, ["a.stl"])
    result = scan_library(library)
    assert result.problems == [] and result.candidates == [] and result.ignored == [(folder, "a.stl")]


def test_note_without_its_file_leaves_an_empty_folder(library, config_dir):
    folder = library / "Box"
    folder.mkdir()
    ignore_files(folder, ["gone.stl"])
    result = scan_library(library)
    assert [p.kind for p in result.problems] == [ProblemKind.EMPTY_FOLDER] and result.ignored == []
    client_for(config_dir, library).post("/problems/fix", data={"action": "delete-folder", "path": "Box"})
    assert not folder.exists()


def test_no_settings_section_without_entries(library, client):
    make_model(library, "Orc")
    assert "Ignored files and folders" not in client.get("/settings").text
