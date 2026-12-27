"""Step 20c: "What is this folder?" for the library (SPEC-050 CLN-01 to CLN-09, AC-1 to AC-4, AC-6, AC-7)."""

import re

import pytest
from conftest import SIDECAR, client_for, make_model, put, tree

from threedbutler import sorting
from threedbutler.library import Reason, scan_library
from threedbutler.sorting import GROUP, ONE, AnswerRefused, answer, look

ID, INNER = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e20", "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e21"


def asked(root):
    return [(q.path.relative_to(root).as_posix(), q.reason) for q in scan_library(root).questions]


def question(root, path):
    return next(q for q in scan_library(root).questions if q.path == root / path)


def give(root, path, what):
    view = look(root, question(root, path))
    answer(root, view.question, what, "auto-adopted", view.stamp)


@pytest.fixture
def box(library):
    put(library, "Box/box.3mf", "Box/Lid/lid.stl")
    return library / "Box"


# --- several models -----------------------------------------------------------------------------------------------

def split_form(page):
    """What the split page would send."""
    pairs = re.findall(r'<input type="hidden" name="(stamp|by|path|result)" value="([^"]*)"', page)
    data = {name: [value] for name, value in pairs}
    body = page.split("<template")[0] + page.split("</template>")[1]
    data["model"] = re.findall(r'name="model" value="(\w+)"', body)
    data["title"] = re.findall(r'name="title" value="([^"]*)"', body)
    data["file"] = re.findall(r'name="file" value="([^"]*)"', body)
    data["to"] = re.findall(r'<option value="([^"]*)" selected', body)
    return data


def test_changed_files_are_not_split(box, library, client):
    data = split_form(client.get("/sort/split?path=Box").text)
    put(library, "Box/new.stl")
    before = tree(library)
    page = client.post("/sort/split", data=data)
    assert page.status_code == 409 and "have changed" in page.text and tree(library) == before


# --- the page (CLN-02, CLN-04, CLN-07) --------------------------------------------------------------------

def test_page(box, library, client):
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
    """CLN-05 withdrawn: nothing is offered for several folders."""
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


# --- safe (CLN-08) ------------------------------------------------------------------------------------------------

def test_a_changed_folder_is_not_answered(box, library, client):
    stamp = look(library, question(library, "Box")).stamp
    put(library, "Box/Cover/cover.stl")
    before = tree(library)
    page = client.post("/sort", data={"path": "Box", "stamp": stamp, "answer": ONE})
    assert page.status_code == 409 and "has changed" in page.text and "Cover" in page.text and tree(library) == before


@pytest.mark.parametrize("what", [ONE, GROUP])
@pytest.mark.parametrize("fails", ["write", "remove"])
def test_a_failure_leaves_everything_as_it_was(library, monkeypatch, what, fails):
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
