"""Combining models into one (specs/areas/sorting.md, CLN-12, CLN-13, CLN-28)."""

import re

import pytest
from conftest import SIDECAR, make_model, put, tree

from threedbutler import combining
from threedbutler.combining import CombineRefused, combinable, combine, propose
from threedbutler.ignoring import ignore_folder, keep_separate, kept_separate
from threedbutler.sidecar import read_sidecar

A, B = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e30", "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e31"


def hidden(page):
    """The hidden fields of the page's own form, not those of the top bar."""
    return dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', page.split("</header>")[1]))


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


# --- by hand (CLN-13) ---------------------------------------------------------------------------------------

def test_combine_by_hand(library, client):
    make_model(library, "Toys/Robot/Left arm", files=("l.stl",))
    make_model(library, "Toys/Robot/Right arm", files=("r.stl",))
    make_model(library, "Toys/Ball")
    link = 'href="/combine?path=Toys/Robot"'
    assert link in client.get("/?cat=Toys/Robot").text and link in client.get("/?cat=toys/robot").text
    for other in ("/", "/?cat=Toys", "/?cat=Toys/Robot&q=arm"):
        assert "/combine" not in client.get(other).text
    page = client.get("/combine?path=Toys/Robot").text
    assert "Left arm" in page and "Right arm" in page and 'href="/?cat=Toys/Robot"' in page
    page = client.post("/combine", data=hidden(page), follow_redirects=False)
    assert page.headers["location"].startswith("/models/")
    record = read_sidecar(library / "Toys" / "Robot")
    assert record.file_info["Left arm/l.stl"]["part_name"] == "Left arm"


@pytest.mark.parametrize("extra", ["Robot/loose.stl", "Robot/notes.txt", "Robot/New/n.stl", "Robot/Set/Leg/l.stl"])
def test_only_levels_with_nothing_but_models(library, client, extra):
    """AC-SRT-09."""
    make_model(library, "Robot/A")
    make_model(library, "Robot/B")
    assert combinable(library / "Robot")
    put(library, extra)
    assert not combinable(library / "Robot") and "/combine" not in client.get("/?cat=Robot").text
    assert client.get("/combine?path=Robot").status_code == 404


def test_a_level_with_a_chosen_keyword_is_not_combined(library, client):
    """AC-SRT-09."""
    make_model(library, "Robot/A", keywords=["red"])
    make_model(library, "Robot/B", keywords=["red"])
    assert "/combine" in client.get("/?cat=Robot").text
    assert "/combine" not in client.get("/?cat=Robot&kw=red").text


def test_what_cannot_be_combined(library, client):
    make_model(library, "One/A")
    make_model(library, "Two/A")
    make_model(library, "Two/A/Inner")
    make_model(library, "Two/B")
    make_model(library, "Bad/A")
    (make_model(library, "Bad/B") / SIDECAR).write_text("{", encoding="utf-8")
    for folder in ("One", "Two", "Bad", ".", "..", "Nothing", ""):
        assert client.get("/combine", params={"path": folder}).status_code == 404


def test_the_separate_note_goes(library):
    make_model(library, "Dragon/STL")
    make_model(library, "Dragon/3MF")
    keep_separate(library / "Dragon")
    combine(library, library / "Dragon", {}, propose(library, library / "Dragon").stamp)
    assert not kept_separate(library / "Dragon")


# --- completely or not at all (CLN-08) ----------------------------------------------------------------------

def test_a_changed_folder_is_not_combined(dragon, library, client):
    page = client.get("/combine?path=Dragon").text
    put(library, "Dragon/STL/new.stl")
    before = tree(library)
    answer = client.post("/combine", data={**hidden(page), "creator_name": "0"})
    assert answer.status_code == 409 and "has changed" in answer.text and "new.stl" in answer.text
    assert tree(library) == before


@pytest.mark.parametrize(("name", "at"), [("_write", 1), ("_remove", 1), ("_remove", 2)])
def test_a_failed_combination_leaves_everything_as_it_was(dragon, library, monkeypatch, name, at):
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


# --- details that need care (CLN-28, CLN-31) ----------------------------------------------------------------

def test_hidden_and_ignored_folders_keep_their_records(dragon, library):
    make_model(library, "Dragon/.old")
    make_model(library, "Dragon/Skip")
    ignore_folder(dragon / "Skip")
    combine(library, dragon, {"creator_name": 0}, propose(library, dragon).stamp)
    assert (dragon / ".old" / SIDECAR).is_file() and (dragon / "Skip" / SIDECAR).is_file()
    assert not (dragon / "STL" / SIDECAR).exists()


def test_an_unreadable_record_is_explained(dragon, library, client):
    (dragon / "STL" / SIDECAR).write_text("{", encoding="utf-8")
    before = tree(library)
    page = client.post("/sort", data={**hidden(client.get("/sort").text), "answer": "one"})
    assert page.status_code == 409 and "could not be read" in page.text and "Do these belong together?" in page.text
    assert tree(library) == before


def test_a_level_changed_meanwhile_is_explained(library, client):
    make_model(library, "Robot/A")
    make_model(library, "Robot/B")
    page = client.get("/combine?path=Robot").text
    put(library, "Robot/loose.stl")
    before = tree(library)
    answer = client.post("/combine", data=hidden(page))
    assert answer.status_code == 200 and "Robot can no longer be combined. Nothing was changed." in answer.text
    assert tree(library) == before


def test_a_choice_is_asked_again_after_a_change(dragon, library, client):
    """The number of the chosen value may stand for another one now."""
    page = client.get("/combine?path=Dragon").text
    make_model(library, "Dragon/3MF", creator_name="Zoe")
    answer = client.post("/combine", data={**hidden(page), "creator_name": "0"})
    assert answer.status_code == 409 and "Zoe" in answer.text and " checked" not in answer.text


def test_odd_file_information_is_left_out(library):
    make_model(library, "Dragon/STL", file_info={"model.stl": "odd", "Base/base.stl": "odd"})
    make_model(library, "Dragon/3MF")
    info = propose(library, library / "Dragon").record.file_info
    assert info["STL/model.stl"] == {"part_name": "STL"} and "STL/Base/base.stl" not in info
