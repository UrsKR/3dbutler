"""What a folder is: clear and unclear folders, the answers, what happens to the details (specs/areas/folder-kinds.md)."""

import json
import re

import pytest
from conftest import SIDECAR, make_group, make_model, put, sidecar, tree

from threedbutler.categories import relocate_level
from threedbutler.combining import combine, propose
from threedbutler.groups import GROUP_RECORD_NAME, read_group_record
from threedbutler.ignoring import (
    IGNORE_NAME,
    folder_ignored,
    ignore_files,
    ignore_folder,
    ignored_files,
    keep_separate,
)
from threedbutler.library import Library, ProblemKind, Reason, model_files, scan_library
from threedbutler.sidecar import read_sidecar
from threedbutler.sorting import GROUP, IGNORE, ONE, SEVERAL, AnswerRefused, answer, look, losses
from threedbutler.splitting import (
    DISSOLVE,
    SEPARATE,
    propose_split,
    split_model,
    stamp,
)

ID, INNER = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e20", "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e21"
A, B = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e30", "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e31"
OLD = "2024-01-01T00:00:00+00:00"


def files(root):
    """Everything but 3D Butler's own files."""
    return {name for name in tree(root) if not name.rsplit("/", 1)[-1].startswith("3dbutler")}


def asked(root):
    return [(q.path.relative_to(root).as_posix(), q.reason) for q in scan_library(root).questions]


@pytest.fixture
def box(library):
    put(library, "Box/box.3mf", "Box/Lid/lid.stl")
    return library / "Box"


@pytest.fixture
def dragon(library):
    """AC-FLD-06, AC-SRT-08."""
    make_model(library, "Dragon/STL", id=A, files=("dragon.stl", "wing.stl"), creator_name="Ann", keywords=["red"],
               source_urls=["https://example.org/a"], created_at="2026-03-01T00:00:00+00:00",
               file_info={"wing.stl": {"part_name": "Wing"}})
    make_model(library, "Dragon/Supported", id=B, files=("dragon.stl",), creator_name="Bob", keywords=["big", "Red"],
               source_urls=["https://example.org/a", "https://example.org/b"], license="CC0",
               created_at="2026-02-01T00:00:00+00:00", preview_file="dragon.stl")
    return library / "Dragon"


def question(root, path):
    return next(q for q in scan_library(root).questions if q.path == root / path)


def give(root, path, what):
    view = look(root, question(root, path))
    answer(root, view.question, what, "auto-adopted", view.stamp)


def hidden(page):
    """The hidden fields of the page's own form, not those of the top bar."""
    return dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', page.split("</header>")[1]))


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


@pytest.fixture
def bundle(library):
    folder = make_model(library, "Minis/Bundle", files=("cat.stl", "dog.stl"), creator_name="Jo Example", created_at=OLD,
                        keywords=["mini"], preview_file="Sub/s.stl", note="kept",
                        file_info={"Sub/s.stl": {"part_name": "tail"}, "Sub/t.stl": {"part_name": "Sub"},
                                   "Sub/Deep/d.stl": {"part_name": "Sub / Deep"}})
    put(folder, "Sub/s.stl", "Sub/t.stl", "Sub/Deep/pic.png")
    return folder


# --- which folders are unclear (ADD-02, CLN-25, CLN-32) -----------------------------------------------------

def test_the_four_folders(library, client):
    """AC-FLD-01, AC-SRT-01, CLN-01, ADD-50."""
    put(library, "Bundle/goblin.stl", "Bundle/orc.stl", "Dragon/STL/dragon.stl", "Dragon/Supported/dragon.stl",
        "Lamp/lamp.stl", "Lamp/images/photo.jpg", "Box/box.3mf", "Box/Lid/lid.stl")
    before = files(library)
    page = client.post("/rescan", data={"next": "/"}).text
    lib = Library(library)
    assert sorted(m.title for m in lib.models) == ["Bundle", "Lamp"]
    assert asked(library) == [("Box", Reason.OWN_FILES), ("Dragon", Reason.KINDS)]
    assert "not sure about 2 folders" in page and 'href="/sort"' in page
    assert lib.problems == [] and files(library) == before
    page = client.get("/").text  # also without a rescan
    assert page.count("not sure about 2 folders") == 1


def test_one_folder_is_grammatical_and_shown_on_other_pages(box, library, client):
    make_model(library, "Hook", id=ID)
    page = client.post("/rescan", data={"next": f"/models/{ID}"}).text
    assert "not sure about 1 folder." in page and 'href="/sort"' in page


@pytest.mark.parametrize(("names", "unclear"), [
    (("STL", "3MF"), True), (("Dragon STLs", "dragon_supported"), True), (("Presupported", "Unsupported"), True),
    (("G-code", "step files"), True), (("Doorstep", "Step stool"), False), (("STL", "Wings"), False),
    (("STL",), False)])
def test_split_by_kind(library, names, unclear):
    """AC-FLD-02, U2: the names count as whole words."""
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
    """AC-FLD-03: A loose file must not put a sorted category in question; the list of problems keeps its fix."""
    put(library, "Minis/dice.stl", "Minis/Humans/Elf/elf.stl")
    make_model(library, "Minis/Humans/Orc")
    if record == GROUP_RECORD_NAME:
        (library / "Minis" / "Humans" / "Orc" / SIDECAR).rename(library / "Minis" / "Humans" / "Orc" / "x.json")
        (library / "Minis" / "Humans" / "Orc" / GROUP_RECORD_NAME).write_text(
            json.dumps({"id": "g", "title": "Orc"}), encoding="utf-8")
    result = scan_library(library)
    assert result.questions == []
    assert (ProblemKind.NESTED, library / "Minis", "create-models") in [(p.kind, p.path, p.fix) for p in result.problems]


@pytest.mark.parametrize("loose", ["Home/loose.stl", "Home/Wall/loose.stl"])
def test_a_loose_file_leaves_the_groups_beside_it_alone(library, loose):
    """AC-FLD-12."""
    make_group(library, "Home/Wall/Shelf")
    make_model(library, "Home/Wall/Shelf/Cloud")
    make_model(library, "Home/Wall/Hook")
    put(library, loose, "Home/Wall/Shelf/own.stl")
    lib = Library(library)
    assert [(g.record.title, [m.title for m in g.member_models]) for g in lib.groups] == [("Shelf", ["Cloud"])]
    assert sorted(m.title for m in lib.models) == ["Cloud", "Hook"] and lib.questions == []
    assert [(p.kind, p.path) for p in lib.problems] == [(ProblemKind.NESTED, (library / loose).parent)]


def test_model_with_a_model_inside(library):
    """U3."""
    make_model(library, "Box", id=ID)
    make_model(library, "Box/parts/Lid")
    result = scan_library(library)
    assert [q.reason for q in result.questions] == [Reason.INNER_MODEL] and result.problems == []
    assert [m.title for m in result.models] == ["Box"]


# --- models named after kinds of files (CLN-25) -------------------------------------------------------------

def test_adopted_kinds_are_asked_about_and_stay_in_the_library(dragon, library, client):
    """U4: until the answer, the models are shown as before."""
    lib = Library(library)
    assert asked(library) == [("Dragon", Reason.MODELS)] and len(lib.models) == 2 and lib.problems == []
    page = client.get("/").text
    assert "not sure about 1 folder." in page
    page = client.get("/sort").text
    assert "Do these belong together?" in page and re.search(r'value="one"[^>]* checked', page)
    assert "Keep them separate" in page and "A group of related models" in page and 'value="ignore"' not in page and "lost" not in page


@pytest.mark.parametrize("extra", ["Dragon/dragon.3mf", "Dragon/readme.txt", "Dragon/3MF/new.3mf"])
def test_other_files_and_new_kinds_do_not_matter(dragon, library, extra):
    """Q-338; a sub-folder that is no model yet waits for the answer too."""
    put(library, extra)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert asked(library) == [("Dragon", Reason.MODELS)] and lib.problems == [] and len(lib.models) == 2


def test_folders_that_are_not_asked_about(library):
    make_model(library, "Minis/Orc")
    make_model(library, "Minis/STL")
    make_model(library, "Dragon/STL")  # only one
    make_model(library, "Elf/STL/Old")  # deeper models
    make_model(library, "Elf/3MF")
    make_model(library, "Troll/STL")
    make_model(library, "Troll/3MF")
    keep_separate(library / "Troll")
    assert asked(library) == []


# --- what is ignored (CLN-06) -------------------------------------------------------------------------------

def test_ignore_and_ask_again(box, library, client):
    """AC-SRT-18."""
    give(library, "Box", IGNORE)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert lib.questions == [] and lib.models == [] and lib.problems == [] and lib.ignored == [(box, "")]
    assert "Ask again" not in client.get("/sort").text + client.get("/").text
    page = client.get("/settings").text
    assert "Box/" in page and "Ask again" in page
    client.post("/problems/fix", data={"action": "ask-again", "path": "Box", "name": "", "next": "/settings"})
    assert asked(library) == [("Box", Reason.OWN_FILES)] and not (box / IGNORE_NAME).exists()


def test_notes_do_not_disturb_each_other(library):
    put(library, "Box/a.stl", "Box/b.stl")
    ignore_files(library / "Box", ["a.stl"])
    ignore_folder(library / "Box")
    assert ignored_files(library / "Box") == {"a.stl"} and folder_ignored(library / "Box")
    ignore_files(library / "Box", ["b.stl"])
    assert folder_ignored(library / "Box")


def test_an_ignored_file_makes_the_folder_clear(box, library):
    """AC-FLD-09."""
    assert asked(library) == [("Box", Reason.OWN_FILES)]
    ignore_files(box, ["box.3mf"])
    lib = Library(library)
    lib.refresh(adopt=True)
    assert lib.questions == [] and lib.problems == [] and [m.directory for m in lib.models] == [box / "Lid"]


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


# --- one model (CLN-07, CLN-10) -----------------------------------------------------------------------------

def test_a_folder_becomes_one_model(box, library):
    """AC-FLD-04, AC-SRT-04."""
    before = files(library)
    (box / "origin.url").write_text("[InternetShortcut]\nURL=https://example.org/box\n", encoding="utf-8")
    before.add("Box/origin.url")
    give(library, "Box", ONE)
    record = read_sidecar(box)
    assert (record.title, record.keywords, record.source_urls) == ("Box", ["auto-adopted"], ["https://example.org/box"])
    assert record.file_info == {"Lid/lid.stl": {"part_name": "Lid"}}
    assert files(library) == before and asked(library) == [] and scan_library(library).problems == []


def test_one_model_takes_in_the_inner_ones(library):
    """AC-FLD-05, AC-SRT-07."""
    make_model(library, "Box", id=ID, keywords=["home"])
    make_model(library, "Box/Lid", title="My lid", id=INNER)
    make_model(library, "Box/Set/Hinge", file_info={"model.stl": {"part_name": "Pin"}})  # stays (Q-339)
    (library / "Box" / "Set" / GROUP_RECORD_NAME).write_text(json.dumps({"id": "g", "title": "Set"}), encoding="utf-8")
    before = files(library)
    view = look(library, question(library, "Box"))
    assert losses(view, ONE) == ["My lid", "Hinge", "Set"] and losses(view, SEVERAL) == []
    give(library, "Box", ONE)
    lib = Library(library)
    assert [m.title for m in lib.models] == ["Box"] and lib.models[0].record.keywords == ["home"]
    assert lib.models[0].record.id == ID and len(lib.models[0].files) == 3
    assert lib.models[0].record.file_info["Lid/model.stl"] == {"part_name": "Lid"}
    assert lib.models[0].record.file_info["Set/Hinge/model.stl"] == {"part_name": "Pin"}
    assert files(library) == before and lib.questions == []


# --- one model from models named after kinds of files (CLN-31) ----------------------------------------------

def test_the_proposal(dragon, library):
    before = tree(library)
    proposal = propose(library, dragon)
    record = proposal.record
    assert record.title == "Dragon" and record.keywords == ["red", "big"]
    assert record.source_urls == ["https://example.org/a", "https://example.org/b"]
    assert record.license == "CC0" and record.created_at == "2026-02-01T00:00:00+00:00"
    assert record.preview_file == "Supported/dragon.stl"
    assert record.file_info == {"STL/wing.stl": {"part_name": "Wing"}, "STL/dragon.stl": {"part_name": "STL"},
                                "Supported/dragon.stl": {"part_name": "Supported"}}
    assert proposal.choices == {"creator_name": [("Ann", ["STL"]), ("Bob", ["Supported"])]}
    assert tree(library) == before


def test_part_names_follow(library):
    """Q-339: those set by the user stay; those taken from a sub-folder get the whole path."""
    make_model(library, "Dragon/STL", files=("a.stl",), file_info={
        "Base/b.stl": {"part_name": "Base"}, "Base/c.stl": {"part_name": "Foot"}, "Base/d.stl": {"part_name": ""}})
    make_model(library, "Dragon/3MF")
    put(library, "Dragon/STL/Base/b.stl", "Dragon/STL/Base/c.stl", "Dragon/STL/Base/d.stl", "Dragon/own.3mf")
    info = propose(library, library / "Dragon").record.file_info
    assert {name: i["part_name"] for name, i in info.items()} == {
        "STL/a.stl": "STL", "STL/Base/b.stl": "STL / Base", "STL/Base/c.stl": "Foot", "STL/Base/d.stl": "",
        "3MF/model.stl": "3MF"}


def test_combine_from_the_question(dragon, library, client):
    """AC-FLD-06, AC-SRT-08."""
    before = files(library)
    page = client.post("/sort", data={**hidden(client.get("/sort").text), "answer": "one"}).text
    for text in ("Ann", "Bob", "CC0", "Wing", "STL/dragon.stl", "Supported", "big"):
        assert text in page
    assert (dragon / "STL" / SIDECAR).exists()
    refused = client.post("/combine", data=hidden(page))
    assert refused.status_code == 400 and "Please choose the creator." in refused.text
    page = client.post("/combine", data={**hidden(page), "creator_name": "0"}).text
    assert "Dragon is one model now." in page and "knows what all folders are." in page
    lib = Library(library)
    assert [(m.title, m.record.creator_name, m.record.keywords) for m in lib.models] == [("Dragon", "Ann", ["red", "big"])]
    assert len(lib.models[0].files) == 3 and files(library) == before and lib.questions == []


# --- a group (CLN-07, CLN-10, CLN-26, CLN-30) ---------------------------------------------------------------

def test_a_folder_becomes_a_group(box, library):
    """AC-FLD-04, AC-FLD-08, AC-SRT-04."""
    before = files(library)
    give(library, "Box", GROUP)
    lib = Library(library)
    assert [g.title for g in lib.groups] == ["Box"] and [f.name for f in lib.groups[0].files] == ["box.3mf"]
    assert [(m.title, m.record.keywords) for m in lib.groups[0].member_models] == [("Lid", ["auto-adopted"])]
    assert files(library) == before and lib.questions == [] and lib.problems == []


def test_a_model_becomes_a_group(library):
    """AC-FLD-05, AC-SRT-07: the member keeps its details; the group the outer model's, as far as it can hold them."""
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


def test_a_group_from_kinds_of_files(dragon, library, client):
    client.post("/sort", data={**hidden(client.get("/sort").text), "answer": "group"})
    lib = Library(library)
    assert [m.title for m in lib.groups[0].member_models] == ["STL", "Supported"]
    assert lib.get(A).record.creator_name == "Ann" and lib.questions == []


def test_kinds_in_a_group(dragon, library):
    from threedbutler.sorting import look
    (library / "Set").mkdir()
    (library / "Set" / GROUP_RECORD_NAME).write_text(json.dumps({"id": "g", "title": "Set"}), encoding="utf-8")
    dragon.rename(library / "Set" / "Dragon")
    assert look(library, scan_library(library).questions[0]).answers == ["one", "several"]
    combine(library, library / "Set" / "Dragon", {"creator_name": 1}, propose(library, library / "Set" / "Dragon").stamp)
    assert [m.title for m in Library(library).groups[0].member_models] == ["Dragon"]


def test_a_group_made_from_a_model_keeps_its_date(web, library):
    """AC-FLD-10."""
    box = make_model(library, "Box", created_at=OLD, note="kept")
    make_model(library, "Box/Lid")
    seen = re.search(r'name="stamp" value="([^"]*)"', web.get("/sort?at=Box").text)[1]
    web.post("/sort", data={"path": "Box", "answer": "group", "stamp": seen, "confirmed": "1"})
    group = sidecar(box, "3dbutler-group.json")
    assert (group["created_at"], group["note"]) == (OLD, "kept")


# --- several models (CLN-10, SPL-07) ------------------------------------------------------------------------

def test_several_models(library, client):
    """AC-SRT-06."""
    put(library, "Set/a.stl", "Set/b.stl", "Set/Base/base.stl", "Set/readme.txt")
    before = tree(library)
    stamp = look(library, question(library, "Set")).stamp
    page = client.post("/sort", data={"path": "Set", "stamp": stamp, "answer": SEVERAL}).text
    assert "Split Set" in page and 'value="a.stl"' in page and "Base/base.stl" not in page
    assert 'name="result" value="group"' not in page and 'href="/sort?at=Set"' in page
    assert tree(library) == before
    assert "What is this folder?" in client.get("/sort?at=Set").text
    client.post("/sort/split", data=split_form(page))
    lib = Library(library)
    assert sorted(m.title for m in lib.models) == ["Base", "a", "b"] and lib.questions == []
    assert (library / "Set" / "a" / "a.stl").is_file() and (library / "Set" / "Base" / "base.stl").is_file()
    assert {k for m in lib.models for k in m.record.keywords} == {"auto-adopted"}


def test_a_single_own_file(box, library, client):
    """CLN-03: it gets a folder of its name."""
    page = client.get("/sort/split?path=Box").text
    client.post("/sort/split", data=split_form(page))
    assert (box / "box" / "box.3mf").is_file()
    assert sorted(m.title for m in Library(library).models) == ["Lid", "box"]


def test_several_models_split_by_kind(library, client):
    """U2: no file moves, and it is not asked about again."""
    put(library, "Dragon/STL/d.stl", "Dragon/Supported/d.stl", "Dragon/Supported/Large/l.stl")
    before = files(library)
    view = look(library, question(library, "Dragon"))
    client.post("/sort", data={"path": "Dragon", "stamp": view.stamp, "answer": SEVERAL})
    lib = Library(library)
    assert [m.title for m in lib.models] == ["STL"] and files(library) == before
    assert asked(library) == [("Dragon/Supported", Reason.OWN_FILES)]  # asked about if unclear


def test_several_models_from_a_model(library, client):
    make_model(library, "Box", files=("box.stl",), id=ID, creator_name="Me")
    make_model(library, "Box/Lid", id=INNER, keywords=["round"])
    client.post("/sort/split", data=split_form(client.get("/sort/split?path=Box").text))
    lib = Library(library)
    assert {m.title: m.record.creator_name for m in lib.models} == {"box": "Me", "Lid": None}
    assert lib.get(INNER).record.keywords == ["round"] and lib.questions == []


def test_keep_them_separate(dragon, library, client):
    """AC-FLD-06, AC-SRT-08, CLN-06, Q-343: listed in the settings, with "Ask again"."""
    put(library, "Dragon/3MF/d.3mf")
    page = client.post("/sort", data={**hidden(client.get("/sort").text), "answer": "several"}).text
    assert "in the settings" in page
    lib = Library(library)
    assert asked(library) == [] and [m.title for m in lib.models] == ["3MF", "STL", "Supported"]
    assert "Ask again about Dragon" in client.get("/settings").text and "Models kept separate" in client.get("/settings").text
    client.post("/problems/fix", data={"action": "ask-again", "kind": "separate", "path": "Dragon", "next": "/settings"})
    assert asked(library) == [("Dragon", Reason.MODELS)] and not (dragon / IGNORE_NAME).exists()
    assert "Models kept separate" not in client.get("/settings").text


@pytest.mark.parametrize(("result", "home"), [(SEPARATE, "Minis/Bundle"), (GROUP, "Minis/Bundle"), (DISSOLVE, "Minis")])
def test_sub_folders_become_models_with_the_details(web, library, bundle, result, home):
    """AC-FLD-07."""
    web.get("/")
    split_model(bundle, propose_split(bundle, "name", result), stamp(bundle))
    sub = sidecar(library / home / "Sub")
    assert (sub["title"], sub["creator_name"], sub["keywords"], sub["note"]) == ("Sub", "Jo Example", ["mini"], "kept")
    assert sub["preview_file"] == "s.stl" and sub["created_at"] == OLD
    assert {n: i["part_name"] for n, i in sub["file_info"].items() if "part_name" in i} == {
        "s.stl": "tail", "Deep/pic.png": "Deep"}
    for name in ("cat", "dog"):
        assert sidecar(library / home / name)["created_at"] == OLD
    if result == GROUP:
        group = sidecar(bundle, "3dbutler-group.json")
        assert (group["created_at"], group["note"], group["preview_file"]) == (OLD, "kept", "Sub/s.stl")
