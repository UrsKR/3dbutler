"""Step 20c: "What is this folder?" for the library (SPEC-050 CLN-01 to CLN-09, AC-1 to AC-7)."""

import json
import re
from pathlib import Path

import pytest
from conftest import SIDECAR, STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler import sorting
from threedbutler.categories import relocate_level
from threedbutler.groups import GROUP_RECORD_NAME, read_group_record
from threedbutler.ignoring import (
    IGNORE_NAME,
    folder_ignored,
    ignore_files,
    ignore_folder,
    ignored_files,
)
from threedbutler.library import Library, ProblemKind, Reason, model_files, scan_library
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.sorting import GROUP, IGNORE, ONE, SEVERAL, AnswerRefused, answer, look, losses
from threedbutler.web.app import create_app

ID, INNER = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e20", "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e21"


def put(root, *names):
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(STL_BYTES)


def tree(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


def files(root):
    """Everything but 3D Butler's own files."""
    return {name for name in tree(root) if not name.rsplit("/", 1)[-1].startswith("3dbutler")}


def asked(root):
    return [(q.path.relative_to(root).as_posix(), q.reason) for q in scan_library(root).questions]


def question(root, path):
    return next(q for q in scan_library(root).questions if q.path == root / path)


def give(root, path, what):
    view = look(root, question(root, path))
    answer(root, view.question, what, "auto-adopted", view.stamp)


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765")


@pytest.fixture
def box(library):
    put(library, "Box/box.3mf", "Box/Lid/lid.stl")
    return library / "Box"


# --- which folders are unclear -----------------------------------------------------------------------------------

def test_the_four_folders(library, web):
    """AC-1, CLN-01, CLN-09."""
    put(library, "Bundle/goblin.stl", "Bundle/orc.stl", "Dragon/STL/dragon.stl", "Dragon/Supported/dragon.stl",
        "Lamp/lamp.stl", "Lamp/images/photo.jpg", "Box/box.3mf", "Box/Lid/lid.stl")
    before = files(library)
    page = web.post("/rescan", data={"next": "/"}).text
    lib = Library(library)
    assert sorted(m.title for m in lib.models) == ["Bundle", "Lamp"]
    assert asked(library) == [("Box", Reason.OWN_FILES), ("Dragon", Reason.KINDS)]
    assert "2 folders need an answer" in page and 'href="/sort"' in page
    assert lib.problems == [] and files(library) == before
    page = web.get("/").text  # also without a rescan
    assert page.count("2 folders need an answer") == 1


def test_one_folder_is_grammatical_and_shown_on_other_pages(box, library, web):
    make_model(library, "Hook", id=ID)
    page = web.post("/rescan", data={"next": f"/models/{ID}"}).text
    assert "1 folder needs an answer" in page and 'href="/sort"' in page


@pytest.mark.parametrize(("names", "unclear"), [
    (("STL", "3MF"), True), (("Dragon STLs", "dragon_supported"), True), (("Presupported", "Unsupported"), True),
    (("G-code", "step files"), True), (("Doorstep", "Step stool"), False), (("STL", "Wings"), False),
    (("STL",), False)])
def test_split_by_kind(library, names, unclear):
    """U2: the names count as whole words."""
    put(library, *(f"Dragon/{name}/a.stl" for name in names))
    assert [r for _, r in asked(library)] == ([Reason.KINDS] if unclear else [])


def test_only_the_highest_folder_is_asked_about(library):
    put(library, "Set/a.stl", "Set/Box/box.stl", "Set/Box/Lid/lid.stl", "Set/Dragon/STL/d.stl", "Set/Dragon/3MF/d.3mf")
    assert asked(library) == [("Set", Reason.OWN_FILES)]


def test_sub_folders_at_any_depth_count(library):
    put(library, "Box/box.stl", "Box/parts/Lid/lid.stl")
    assert asked(library) == [("Box", Reason.OWN_FILES)]


@pytest.mark.parametrize("record", [SIDECAR, GROUP_RECORD_NAME])
def test_a_category_with_records_is_not_asked_about(library, record):
    """A loose file must not put a sorted category in question; the list of problems keeps its fix."""
    put(library, "Minis/dice.stl", "Minis/Humans/Elf/elf.stl")
    make_model(library, "Minis/Humans/Orc")
    if record == GROUP_RECORD_NAME:
        (library / "Minis" / "Humans" / "Orc" / SIDECAR).rename(library / "Minis" / "Humans" / "Orc" / "x.json")
        (library / "Minis" / "Humans" / "Orc" / GROUP_RECORD_NAME).write_text(
            json.dumps({"id": "g", "title": "Orc"}), encoding="utf-8")
    result = scan_library(library)
    assert result.questions == []
    assert (ProblemKind.NESTED, library / "Minis", "create-models") in [(p.kind, p.path, p.fix) for p in result.problems]


def test_partly_adopted_kinds_are_not_asked_about(library):
    put(library, "Dragon/STL/d.stl")
    make_model(library, "Dragon/Supported")
    assert asked(library) == []


def test_model_with_a_model_inside(library):
    """U3."""
    make_model(library, "Box", id=ID)
    make_model(library, "Box/parts/Lid")
    result = scan_library(library)
    assert [q.reason for q in result.questions] == [Reason.INNER_MODEL] and result.problems == []
    assert [m.title for m in result.models] == ["Box"]


# --- one model (CLN-03, CLN-07) -----------------------------------------------------------------------------------

def test_one_model(box, library):
    """AC-2."""
    before = files(library)
    (box / "origin.url").write_text("[InternetShortcut]\nURL=https://example.org/box\n", encoding="utf-8")
    before.add("Box/origin.url")
    give(library, "Box", ONE)
    record = read_sidecar(box)
    assert (record.title, record.keywords, record.source_urls) == ("Box", ["auto-adopted"], ["https://example.org/box"])
    assert record.file_info == {"Lid/lid.stl": {"part_name": "Lid"}}
    assert files(library) == before and asked(library) == [] and scan_library(library).problems == []


def test_one_model_takes_in_the_inner_ones(library):
    """AC-7."""
    make_model(library, "Box", id=ID, keywords=["home"])
    make_model(library, "Box/Lid", title="My lid", id=INNER)
    make_model(library, "Box/Set/Hinge")
    (library / "Box" / "Set" / GROUP_RECORD_NAME).write_text(json.dumps({"id": "g", "title": "Set"}), encoding="utf-8")
    before = files(library)
    view = look(library, question(library, "Box"))
    assert losses(view, ONE) == ["My lid", "Hinge", "Set"] and losses(view, SEVERAL) == []
    give(library, "Box", ONE)
    lib = Library(library)
    assert [m.title for m in lib.models] == ["Box"] and lib.models[0].record.keywords == ["home"]
    assert lib.models[0].record.id == ID and len(lib.models[0].files) == 3
    assert lib.models[0].record.file_info["Lid/model.stl"] == {"part_name": "Lid"}
    assert files(library) == before and lib.questions == []


# --- a group ------------------------------------------------------------------------------------------------------

def test_a_group(box, library):
    """AC-3."""
    before = files(library)
    give(library, "Box", GROUP)
    lib = Library(library)
    assert [g.title for g in lib.groups] == ["Box"] and [f.name for f in lib.groups[0].files] == ["box.3mf"]
    assert [m.title for m in lib.groups[0].member_models] == ["Lid"]
    assert files(library) == before and lib.questions == [] and lib.problems == []


def test_a_model_becomes_a_group(library):
    """AC-7: the member keeps its details; the group the outer model's, as far as it can hold them."""
    make_model(library, "Box", files=("a.stl",), id=ID, description="A box", keywords=["home"], creator_name="Me",
               preview_file="a.stl", file_info={"a.stl": {"part_name": "Base"}, "Lid/x.stl": {"part_name": "Lid"}})
    make_model(library, "Box/Lid", id=INNER, keywords=["round"])
    put(library, "Box/Hinge/hinge.stl")
    view = look(library, question(library, "Box"))
    assert losses(view, GROUP) == ["Keywords", "Creator"]
    give(library, "Box", GROUP)
    group = read_group_record(library / "Box")
    assert (group.title, group.description, group.preview_file) == ("Box", "A box", "a.stl")
    assert group.file_info == {"a.stl": {"part_name": "Base"}}
    lib = Library(library)
    assert [m.title for m in lib.groups[0].member_models] == ["Hinge", "Lid"]
    assert lib.get(INNER).record.keywords == ["round"] and not (library / "Box" / SIDECAR).exists()


def test_a_member_may_have_sub_folders(library):
    put(library, "Set/a.stl", "Set/Box/box.stl", "Set/Box/Lid/lid.stl")
    give(library, "Set", GROUP)
    lib = Library(library)
    assert lib.questions == [] and [f.name for f in lib.models[0].files] == ["box.stl", "Lid/lid.stl"]
    assert lib.models[0].record.file_info == {"Lid/lid.stl": {"part_name": "Lid"}}


def test_which_answers_are_offered(box, library):
    """CLN-03, CLN-04."""
    view = look(library, question(library, "Box"))
    assert view.answers == [ONE, SEVERAL, GROUP, IGNORE] and view.preselected == ""
    assert view.folders == [("Lid", 1)] and [f.name for f in view.own] == ["box.3mf"]
    put(library, "Deep/a.stl", "Deep/parts/Lid/lid.stl", "Dragon/STL/a.stl", "Dragon/3MF/a.3mf", "Set/Cloud/c.stl",
        "Set/Cloud/Variant/v.stl")
    (library / "Set" / GROUP_RECORD_NAME).write_text(json.dumps({"id": "g", "title": "Set"}), encoding="utf-8")
    assert look(library, question(library, "Deep")).answers == [ONE, SEVERAL, IGNORE]  # no folder can be a member
    assert look(library, question(library, "Dragon")).preselected == ONE
    member = look(library, question(library, "Set/Cloud"))
    assert member.answers == [ONE, IGNORE] and member.preselected == ""
    with pytest.raises(AnswerRefused):
        answer(library, member.question, GROUP, "auto-adopted", member.stamp)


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


def test_several_models(library, web):
    """AC-4."""
    put(library, "Set/a.stl", "Set/b.stl", "Set/Base/base.stl", "Set/readme.txt")
    before = tree(library)
    stamp = look(library, question(library, "Set")).stamp
    page = web.post("/sort", data={"path": "Set", "stamp": stamp, "answer": SEVERAL}).text
    assert "Split Set" in page and 'value="a.stl"' in page and "Base/base.stl" not in page
    assert 'name="result" value="group"' not in page and 'href="/sort?at=Set"' in page
    assert tree(library) == before
    assert "What is this folder?" in web.get("/sort?at=Set").text
    web.post("/sort/split", data=split_form(page))
    lib = Library(library)
    assert sorted(m.title for m in lib.models) == ["Base", "a", "b"] and lib.questions == []
    assert (library / "Set" / "a" / "a.stl").is_file() and (library / "Set" / "Base" / "base.stl").is_file()
    assert {k for m in lib.models for k in m.record.keywords} == {"auto-adopted"}


def test_a_single_own_file(box, library, web):
    """CLN-03: it gets a folder of its name."""
    page = web.get("/sort/split?path=Box").text
    web.post("/sort/split", data=split_form(page))
    assert (box / "box" / "box.3mf").is_file()
    assert sorted(m.title for m in Library(library).models) == ["Lid", "box"]


def test_several_models_split_by_kind(library, web):
    """U2: no file moves, and it is not asked about again."""
    put(library, "Dragon/STL/d.stl", "Dragon/Supported/d.stl", "Dragon/Supported/Large/l.stl")
    before = files(library)
    view = look(library, question(library, "Dragon"))
    web.post("/sort", data={"path": "Dragon", "stamp": view.stamp, "answer": SEVERAL})
    lib = Library(library)
    assert [m.title for m in lib.models] == ["STL"] and files(library) == before
    assert asked(library) == [("Dragon/Supported", Reason.OWN_FILES)]  # asked about if unclear


def test_several_models_from_a_model(library, web):
    make_model(library, "Box", files=("box.stl",), id=ID, creator_name="Me")
    make_model(library, "Box/Lid", id=INNER, keywords=["round"])
    web.post("/sort/split", data=split_form(web.get("/sort/split?path=Box").text))
    lib = Library(library)
    assert {m.title: m.record.creator_name for m in lib.models} == {"box": "Me", "Lid": None}
    assert lib.get(INNER).record.keywords == ["round"] and lib.questions == []


def test_changed_files_are_not_split(box, library, web):
    data = split_form(web.get("/sort/split?path=Box").text)
    put(library, "Box/new.stl")
    before = tree(library)
    page = web.post("/sort/split", data=data)
    assert page.status_code == 409 and "have changed" in page.text and tree(library) == before


# --- ignore (CLN-06) ----------------------------------------------------------------------------------------------

def test_ignore_and_ask_again(box, library, web):
    """AC-6."""
    give(library, "Box", IGNORE)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert lib.questions == [] and lib.models == [] and lib.problems == [] and lib.ignored == [(box, "")]
    page = web.get("/sort").text
    assert "Box/" in page and "Ask again" in page
    web.post("/problems/fix", data={"action": "ask-again", "path": "Box", "name": "", "next": "/sort"})
    assert asked(library) == [("Box", Reason.OWN_FILES)] and not (box / IGNORE_NAME).exists()


def test_notes_do_not_disturb_each_other(library):
    put(library, "Box/a.stl", "Box/b.stl")
    ignore_files(library / "Box", ["a.stl"])
    ignore_folder(library / "Box")
    assert ignored_files(library / "Box") == {"a.stl"} and folder_ignored(library / "Box")
    ignore_files(library / "Box", ["b.stl"])
    assert folder_ignored(library / "Box")


def test_an_ignored_folder_in_a_model_and_in_a_level(library):
    """It is no part of the model, and a merge of levels does not empty it."""
    make_model(library, "Knight", files=("k.stl",))
    put(library, "Knight/Old/o.stl", "One/Old/o.stl")
    make_model(library, "One/Orc")
    make_model(library, "Two/Elf")
    for name in ("Knight/Old", "One/Old"):
        ignore_folder(library / name)
    assert [f.name for f in model_files(library / "Knight")] == ["k.stl"]
    relocate_level(library, ["One"], ["Two"])
    assert folder_ignored(library / "Two" / "Old") and (library / "Two" / "Old" / "o.stl").is_file()


# --- the page (CLN-02, CLN-04, CLN-05, CLN-07) --------------------------------------------------------------------

def test_page(box, library, web):
    """AC-2."""
    put(library, "Dragon/STL/d.stl", "Dragon/3MF/d.3mf")
    page = web.get("/sort").text
    assert "What is this folder?" in page and "1 of 2" in page and "box.3mf" in page and "Lid" in page
    assert not re.search(r'name="answer"[^>]* checked', page) and 'href="/sort?after=Box"' in page
    page = web.get("/sort?after=Box").text
    assert "2 of 2" in page and re.search(r'value="one"[^>]* checked', page)
    page = web.get("/sort?after=Dragon").text
    assert "2 folders still need an answer" in page and 'href="/sort"' in page
    assert web.get("/sort?at=Nothing").status_code == 404


def test_answering_leads_to_the_next_folder(box, library, web):
    put(library, "Dragon/STL/d.stl", "Dragon/3MF/d.3mf")
    stamp = look(library, question(library, "Box")).stamp
    page = web.post("/sort", data={"path": "Box", "stamp": stamp, "answer": ONE}).text
    assert "Dragon" in page and "1 of 1" in page and "Box is one model now." in page
    assert web.post("/sort", data={"path": "Box", "stamp": stamp, "answer": ONE}).status_code == 404


def test_no_answer_chosen(box, library, web):
    before = tree(library)
    stamp = look(library, question(library, "Box")).stamp
    page = web.post("/sort", data={"path": "Box", "stamp": stamp})
    assert page.status_code == 400 and "Please choose what the folder is." in page.text and tree(library) == before


def test_a_loss_is_confirmed(library, web):
    """AC-7, CLN-07."""
    make_model(library, "Box", id=ID)
    make_model(library, "Box/Lid", id=INNER)
    before = tree(library)
    data = {"path": "Box", "stamp": look(library, question(library, "Box")).stamp, "answer": ONE}
    page = web.post("/sort", data=data).text
    assert "Lid" in page and "lost" in page and tree(library) == before
    chosen = re.search(r'name="folder" value="([^"]+)"', page).group(1)
    web.post("/sort/apply", data={"answer": ONE, "folder": chosen})
    assert not (library / "Box" / "Lid" / SIDECAR).exists()


def test_the_same_answer_for_all(library, web):
    """AC-5; the folders put off before stay out of it."""
    put(library, *(f"{n}/{f}" for n in "ABCDEF" for f in ("x.stl", "Sub/s.stl", "Sub2/s.stl")))
    put(library, "Dragon/STL/d.stl", "Dragon/3MF/d.3mf")
    before = tree(library)
    data = {"path": "B", "stamp": look(library, question(library, "B")).stamp, "answer": ONE, "all": "1"}
    page = web.post("/sort", data=data).text
    chosen = re.findall(r'name="folder" value="([^"]+)"', page)
    assert len(chosen) == 5 and page.count("2 sub-folders") == 5 and tree(library) == before
    page = web.post("/sort/apply", data={"answer": ONE, "folder": chosen[:4]}).text
    assert "4 folders" in page
    assert sorted(m.title for m in Library(library).models) == ["B", "C", "D", "E"]
    assert [p for p, _ in asked(library)] == ["A", "Dragon", "F"]


def test_several_models_not_for_all(box, library, web):
    """Q-249."""
    data = {"path": "Box", "stamp": look(library, question(library, "Box")).stamp, "answer": SEVERAL, "all": "1"}
    assert "Split Box" in web.post("/sort", data=data).text


def test_the_folder_is_shown(box, library, config_dir):
    shown = []

    class Opener:
        def reveal(self, path):
            shown.append(path)

        open = reveal

    save_settings(config_dir, Settings(library))
    web = TestClient(create_app(config_dir, opener=Opener()), base_url="http://127.0.0.1:8765")
    web.post("/sort/reveal", data={"path": "Box"})
    assert shown == [box] and web.post("/sort/reveal", data={"path": ".."}).status_code == 404


# --- safe (CLN-08) ------------------------------------------------------------------------------------------------

def test_a_changed_folder_is_not_answered(box, library, web):
    stamp = look(library, question(library, "Box")).stamp
    put(library, "Box/Cover/cover.stl")
    before = tree(library)
    page = web.post("/sort", data={"path": "Box", "stamp": stamp, "answer": ONE})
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


def test_one_failure_does_not_stop_the_others(library, web, monkeypatch):
    put(library, "A/x.stl", "A/Sub/s.stl", "B/x.stl", "B/Sub/s.stl")
    original = sorting._write_model

    def failing(directory: Path, record):
        if directory.name == "A":
            raise PermissionError(13, "Permission denied")
        original(directory, record)

    monkeypatch.setattr(sorting, "_write_model", failing)
    data = {"path": "A", "stamp": look(library, question(library, "A")).stamp, "answer": ONE, "all": "1"}
    chosen = re.findall(r'name="folder" value="([^"]+)"', web.post("/sort", data=data).text)
    page = web.post("/sort/apply", data={"answer": ONE, "folder": chosen}).text
    assert "Permission denied" in page and [m.title for m in Library(library).models] == ["B"]
