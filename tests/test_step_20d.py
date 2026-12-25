"""Step 20d: combining models (SPEC-050 CLN-06, CLN-12, CLN-13, AC-9)."""

import json
import re

import pytest
from conftest import SIDECAR, STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler import combining
from threedbutler.combining import CombineRefused, combinable, combine, propose
from threedbutler.groups import GROUP_RECORD_NAME
from threedbutler.ignoring import IGNORE_NAME, ignore_folder, keep_separate, kept_separate
from threedbutler.library import Library, Reason, scan_library
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

A, B = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e30", "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e31"


def put(root, *names):
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(STL_BYTES)


def tree(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


def files(root):
    return {name for name in tree(root) if not name.rsplit("/", 1)[-1].startswith("3dbutler")}


def asked(root):
    return [(q.path.relative_to(root).as_posix(), q.reason) for q in scan_library(root).questions]


def hidden(page):
    """The hidden fields of the page's own form, not those of the top bar."""
    return dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', page.split("</header>")[1]))


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765")


@pytest.fixture
def dragon(library):
    """AC-9."""
    make_model(library, "Dragon/STL", id=A, files=("dragon.stl", "wing.stl"), creator_name="Ann", keywords=["red"],
               source_urls=["https://example.org/a"], created_at="2026-03-01T00:00:00+00:00",
               file_info={"wing.stl": {"part_name": "Wing"}})
    make_model(library, "Dragon/Supported", id=B, files=("dragon.stl",), creator_name="Bob", keywords=["big", "Red"],
               source_urls=["https://example.org/a", "https://example.org/b"], license="CC0",
               created_at="2026-02-01T00:00:00+00:00", preview_file="dragon.stl")
    return library / "Dragon"


# --- which folders are asked about ---------------------------------------------------------------------------------

def test_adopted_kinds_are_asked_about_and_stay_in_the_library(dragon, library, web):
    """U4: until the answer, the models are shown as before."""
    lib = Library(library)
    assert asked(library) == [("Dragon", Reason.MODELS)] and len(lib.models) == 2 and lib.problems == []
    page = web.get("/").text
    assert "not sure about 1 folder." in page
    page = web.get("/sort").text
    assert "Do these belong together?" in page and re.search(r'value="one"[^>]* checked', page)
    assert "Keep them separate" in page and "A group of related models" in page and 'value="ignore"' not in page and "lost" not in page


@pytest.mark.parametrize("extra", ["Dragon/dragon.3mf", "Dragon/readme.txt", "Dragon/3MF/new.3mf"])
def test_other_files_and_new_kinds_do_not_matter(dragon, library, extra):
    """Q-338; a sub-folder that is no model yet waits for the answer too."""
    put(library, extra)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert asked(library) == [("Dragon", Reason.MODELS)] and lib.problems == [] and len(lib.models) == 2


def test_not_asked_about(library):
    make_model(library, "Minis/Orc")
    make_model(library, "Minis/STL")
    make_model(library, "Dragon/STL")  # only one
    make_model(library, "Elf/STL/Old")  # deeper models
    make_model(library, "Elf/3MF")
    make_model(library, "Troll/STL")
    make_model(library, "Troll/3MF")
    keep_separate(library / "Troll")
    assert asked(library) == []


# --- the result ---------------------------------------------------------------------------------------------------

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


def test_combine_from_the_question(dragon, library, web):
    """AC-9."""
    before = files(library)
    page = web.post("/sort", data={**hidden(web.get("/sort").text), "answer": "one"}).text
    for text in ("Ann", "Bob", "CC0", "Wing", "STL/dragon.stl", "Supported", "big"):
        assert text in page
    assert (dragon / "STL" / SIDECAR).exists()
    refused = web.post("/combine", data=hidden(page))
    assert refused.status_code == 400 and "Please choose the creator." in refused.text
    page = web.post("/combine", data={**hidden(page), "creator_name": "0"}).text
    assert "Dragon is one model now." in page and "knows what all folders are." in page
    lib = Library(library)
    assert [(m.title, m.record.creator_name, m.record.keywords) for m in lib.models] == [("Dragon", "Ann", ["red", "big"])]
    assert len(lib.models[0].files) == 3 and files(library) == before and lib.questions == []


def test_a_group(dragon, library, web):
    web.post("/sort", data={**hidden(web.get("/sort").text), "answer": "group"})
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


def test_keep_them_separate(dragon, library, web):
    """AC-9, CLN-06, Q-343: listed in the settings, with "Ask again"."""
    put(library, "Dragon/3MF/d.3mf")
    page = web.post("/sort", data={**hidden(web.get("/sort").text), "answer": "several"}).text
    assert "in the settings" in page
    lib = Library(library)
    assert asked(library) == [] and [m.title for m in lib.models] == ["3MF", "STL", "Supported"]
    assert "Ask again about Dragon" in web.get("/settings").text and "Models kept separate" in web.get("/settings").text
    web.post("/problems/fix", data={"action": "ask-again", "kind": "separate", "path": "Dragon", "next": "/settings"})
    assert asked(library) == [("Dragon", Reason.MODELS)] and not (dragon / IGNORE_NAME).exists()
    assert "Models kept separate" not in web.get("/settings").text


# --- by hand (CLN-13) ---------------------------------------------------------------------------------------------

def test_combine_by_hand(library, web):
    make_model(library, "Toys/Robot/Left arm", files=("l.stl",))
    make_model(library, "Toys/Robot/Right arm", files=("r.stl",))
    make_model(library, "Toys/Ball")
    link = 'href="/combine?path=Toys/Robot"'
    assert link in web.get("/?cat=Toys/Robot").text and link in web.get("/?cat=toys/robot").text
    for other in ("/", "/?cat=Toys", "/?cat=Toys/Robot&q=arm"):
        assert "/combine" not in web.get(other).text
    page = web.get("/combine?path=Toys/Robot").text
    assert "Left arm" in page and "Right arm" in page and 'href="/?cat=Toys/Robot"' in page
    page = web.post("/combine", data=hidden(page), follow_redirects=False)
    assert page.headers["location"].startswith("/models/")
    record = read_sidecar(library / "Toys" / "Robot")
    assert record.file_info["Left arm/l.stl"]["part_name"] == "Left arm"


@pytest.mark.parametrize("extra", ["Robot/loose.stl", "Robot/notes.txt", "Robot/New/n.stl", "Robot/Set/Leg/l.stl"])
def test_only_levels_with_nothing_but_models(library, web, extra):
    make_model(library, "Robot/A")
    make_model(library, "Robot/B")
    assert combinable(library / "Robot")
    put(library, extra)
    assert not combinable(library / "Robot") and "/combine" not in web.get("/?cat=Robot").text
    assert web.get("/combine?path=Robot").status_code == 404


def test_what_cannot_be_combined(library, web):
    make_model(library, "One/A")
    make_model(library, "Two/A")
    make_model(library, "Two/A/Inner")
    make_model(library, "Two/B")
    make_model(library, "Bad/A")
    (make_model(library, "Bad/B") / SIDECAR).write_text("{", encoding="utf-8")
    for folder in ("One", "Two", "Bad", ".", "..", "Nothing", ""):
        assert web.get("/combine", params={"path": folder}).status_code == 404


def test_the_separate_note_goes(library):
    make_model(library, "Dragon/STL")
    make_model(library, "Dragon/3MF")
    keep_separate(library / "Dragon")
    combine(library, library / "Dragon", {}, propose(library, library / "Dragon").stamp)
    assert not kept_separate(library / "Dragon")


# --- safe ---------------------------------------------------------------------------------------------------------

def test_a_changed_folder_is_not_combined(dragon, library, web):
    page = web.get("/combine?path=Dragon").text
    put(library, "Dragon/STL/new.stl")
    before = tree(library)
    answer = web.post("/combine", data={**hidden(page), "creator_name": "0"})
    assert answer.status_code == 409 and "has changed" in answer.text and "new.stl" in answer.text
    assert tree(library) == before


@pytest.mark.parametrize(("name", "at"), [("_write", 1), ("_remove", 1), ("_remove", 2)])
def test_a_failure_leaves_everything_as_it_was(dragon, library, monkeypatch, name, at):
    keep_separate(dragon)
    before, calls, original = tree(library), [], getattr(combining, name)

    def failing(*args):
        calls.append(args)
        if len(calls) == at:
            raise PermissionError(13, "Permission denied")
        return original(*args)

    monkeypatch.setattr(combining, name, failing)
    with pytest.raises(CombineRefused, match="Permission denied.*Nothing was changed"):
        combine(library, dragon, {"creator_name": 0}, propose(library, dragon).stamp)
    assert tree(library) == before


def test_choices_are_checked(dragon, library):
    before, seen = tree(library), propose(library, dragon).stamp
    for choice in ({}, {"creator_name": 2}, {"creator_name": -1}):
        with pytest.raises(CombineRefused, match="creator"):
            combine(library, dragon, choice, seen)
    assert tree(library) == before


def test_no_settings_section_without_entries(library, web):
    make_model(library, "Orc")
    assert "Ignored files and folders" not in web.get("/settings").text


# --- found when checking the step again ---------------------------------------------------------------------------

def test_hidden_and_ignored_folders_keep_their_records(dragon, library):
    make_model(library, "Dragon/.old")
    make_model(library, "Dragon/Skip")
    ignore_folder(dragon / "Skip")
    combine(library, dragon, {"creator_name": 0}, propose(library, dragon).stamp)
    assert (dragon / ".old" / SIDECAR).is_file() and (dragon / "Skip" / SIDECAR).is_file()
    assert not (dragon / "STL" / SIDECAR).exists()


def test_an_unreadable_record_is_explained(dragon, library, web):
    (dragon / "STL" / SIDECAR).write_text("{", encoding="utf-8")
    before = tree(library)
    page = web.post("/sort", data={**hidden(web.get("/sort").text), "answer": "one"})
    assert page.status_code == 409 and "could not be read" in page.text and "Do these belong together?" in page.text
    assert tree(library) == before


def test_a_level_changed_meanwhile_is_explained(library, web):
    make_model(library, "Robot/A")
    make_model(library, "Robot/B")
    page = web.get("/combine?path=Robot").text
    put(library, "Robot/loose.stl")
    before = tree(library)
    answer = web.post("/combine", data=hidden(page))
    assert answer.status_code == 200 and "Robot can no longer be combined. Nothing was changed." in answer.text
    assert tree(library) == before


def test_a_choice_is_asked_again_after_a_change(dragon, library, web):
    """The number of the chosen value may stand for another one now."""
    page = web.get("/combine?path=Dragon").text
    make_model(library, "Dragon/3MF", creator_name="Zoe")
    answer = web.post("/combine", data={**hidden(page), "creator_name": "0"})
    assert answer.status_code == 409 and "Zoe" in answer.text and " checked" not in answer.text


def test_odd_file_information_is_left_out(library):
    make_model(library, "Dragon/STL", file_info={"model.stl": "odd", "Base/base.stl": "odd"})
    make_model(library, "Dragon/3MF")
    info = propose(library, library / "Dragon").record.file_info
    assert info["STL/model.stl"] == {"part_name": "STL"} and "STL/Base/base.stl" not in info
