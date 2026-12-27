"""Splitting a model into several, and dissolving its folder (specs/areas/sorting.md, SPL-01 to SPL-14)."""

import json
import re

import pytest
from conftest import SIDECAR, client_for, make_group, make_model, put, put_model, sidecar, tree

from threedbutler import splitting
from threedbutler.groups import read_group_record
from threedbutler.ignoring import IGNORE_NAME, ignore_files, ignore_folder
from threedbutler.library import ProblemKind, scan_library
from threedbutler.sidecar import read_sidecar
from threedbutler.splitting import (
    DISSOLVE,
    SEPARATE,
    Split,
    SplitModel,
    SplitRefused,
    cannot_dissolve,
    propose,
    propose_split,
    split_model,
    stamp,
)

SIX = ("goblin.stl", "goblin_supported.stl", "orc_body.stl", "orc_arm.stl", "knight.stl", "wizard.stl")
ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e20"
DETAILS = {"description": "May rewards", "keywords": ["fantasy"], "creator_name": "Mini Maker",
           "license": "CC BY 4.0", "source_urls": ["https://example.org/may"]}
OLD = "2024-01-01T00:00:00+00:00"


def titles(models):
    return {m.title: m.files for m in models}


@pytest.fixture
def bundle(library):
    return make_model(library, "Minis/Bundle", id=ID, files=SIX, **DETAILS)


def by_name(directory, result="separate", rest=None):
    models, others = propose([p.name for p in directory.iterdir() if p.is_file() and p.name != SIDECAR])
    default = "leave" if result == "separate" else "own"
    return Split(result, models, {name: default for name in others} | (rest or {}))


def run(_library, directory, split):
    return split_model(directory, split, stamp(directory))


@pytest.fixture
def mini_bundle(library):
    folder = make_model(library, "Minis/Bundle", files=("cat.stl", "dog.stl"), creator_name="Jo Example", created_at=OLD,
                        keywords=["mini"], preview_file="Sub/s.stl", note="kept",
                        file_info={"Sub/s.stl": {"part_name": "tail"}, "Sub/t.stl": {"part_name": "Sub"},
                                   "Sub/Deep/d.stl": {"part_name": "Sub / Deep"}})
    put(folder, "Sub/s.stl", "Sub/t.stl", "Sub/Deep/pic.png")
    return folder


def refused(library, directory, split, text):
    before = tree(library)
    with pytest.raises(SplitRefused, match=text):
        run(library, directory, split)
    assert tree(library) == before


@pytest.fixture
def box(library):
    put(library, "Box/box.3mf", "Box/Lid/lid.stl")
    return library / "Box"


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


def form(directory, split):
    """The fields the page sends."""
    data = {"result": split.result, "stamp": stamp(directory), "model": [], "title": [], "file": [], "to": []}
    for number, model in enumerate(split.models):
        data["model"].append(f"m{number}")
        data["title"].append(model.title)
        for name in model.files:
            data["file"].append(name)
            data["to"].append(f"m{number}")
    for name, choice in split.rest.items():
        data["file"].append(name)
        data["to"].append(choice)
    return data


@pytest.fixture
def pets(library):
    return make_model(library, "Minis/Bundle", id=ID, files=("cat.stl", "dog.stl", "readme.txt"),
                      creator_name="Mini Maker", keywords=["fantasy"])


def dissolve(library, directory, **rest):
    split = propose_split(directory, result=DISSOLVE)
    split.rest.update(rest)
    return run(library, directory, split)


def inside(folder):
    return sorted(p.name for p in folder.iterdir())


def images(folder):
    (folder / "images").mkdir()
    (folder / "images" / "cat.png").write_bytes(b"x")


def ignored_file(folder):
    ignore_files(folder, ["readme.txt"])


def ignored_folder(folder):
    put(folder, "Old/old.stl")
    ignore_folder(folder / "Old")


# --- the proposal (SPL-02) ----------------------------------------------------------------------------------

def test_proposal_by_name():
    """AC-SRT-11."""
    models, others = propose(SIX)
    assert titles(models) == {"goblin": ["goblin.stl", "goblin_supported.stl"], "knight": ["knight.stl"],
                              "orc_arm": ["orc_arm.stl"], "orc_body": ["orc_body.stl"], "wizard": ["wizard.stl"]}
    assert others == []


def test_proposal_by_first_word():
    """AC-SRT-11."""
    models, _ = propose(SIX, by="word")
    assert {t: len(f) for t, f in titles(models).items()} == {"goblin": 2, "knight": 1, "orc": 2, "wizard": 1}


def test_names_continue_only_after_a_separator():
    models, _ = propose(["Orc.stl", "orc.3mf", "orcish.stl", "orc (2).stl", "orc-big.stl", "orc v1.2.stl"])
    assert titles(models) == {"orc": ["orc (2).stl", "orc v1.2.stl", "orc-big.stl", "orc.3mf", "Orc.stl"],
                              "orcish": ["orcish.stl"]}


def test_other_files_join_the_model_whose_name_they_share():
    models, others = propose(["goblin.stl", "goblin.png", "goblin_front.jpg", "orc.stl", "readme.txt"])
    assert titles(models)["goblin"] == ["goblin.png", "goblin.stl", "goblin_front.jpg"]
    assert others == ["readme.txt"]


@pytest.mark.parametrize("by", ["name", "word"])
def test_names_without_words_give_usable_titles(by):
    models, _ = propose(["_.stl", "- a.stl"], by=by)
    assert len(models) == 2 and all(m.title.strip() for m in models)


# --- separate models (SPL-04, SPL-05, SPL-07) ---------------------------------------------------------------

def test_separate_models(library, bundle):
    """AC-SRT-13."""
    assert run(library, bundle, by_name(bundle)).directory == bundle
    assert sorted(p.name for p in (bundle / "goblin").iterdir()) == [SIDECAR, "goblin.stl", "goblin_supported.stl"]
    assert not (bundle / SIDECAR).exists()
    record = read_sidecar(bundle / "goblin")
    assert record.title == "goblin" and record.id != ID
    assert {name: getattr(record, name) for name in DETAILS} == DETAILS
    result = scan_library(library)
    assert {m.record.title for m in result.models} == {"goblin", "knight", "orc_arm", "orc_body", "wizard"}
    assert all(m.path == ("Minis", "Bundle") for m in result.models)
    assert result.problems == [] and result.candidates == []


def test_part_names_and_thumbnail_follow_their_files(library):
    directory = make_model(library, "Set", files=("a.stl", "b.stl"), preview_file="b.stl",
                           file_info={"a.stl": {"part_name": "left"}}, note="kept")
    run(library, directory, by_name(directory))
    a, b = read_sidecar(directory / "a"), read_sidecar(directory / "b")
    assert a.file_info == {"a.stl": {"part_name": "left"}} and a.preview_file is None
    assert b.preview_file == "b.stl" and b.file_info == {}
    assert a.extra == {"note": "kept"} == b.extra  # MOD-07: fields this version does not know


def test_sub_folders_are_not_touched(library, bundle):
    (bundle / "images").mkdir()
    (bundle / "images" / "a.png").write_bytes(b"x")
    run(library, bundle, by_name(bundle))
    assert (bundle / "images" / "a.png").read_bytes() == b"x"


def test_combined_and_renamed_models(library, bundle):
    """AC-SRT-12, SPL-03."""
    split = Split("separate", [SplitModel("Orc: big", ["orc_arm.stl", "orc_body.stl"]),
                               SplitModel("Rest", ["goblin.stl", "goblin_supported.stl", "knight.stl", "wizard.stl"])])
    run(library, bundle, split)
    assert read_sidecar(bundle / "Orc- big").title == "Orc: big"  # LIB-05
    assert (bundle / "Orc- big" / "orc_arm.stl").is_file()


# --- the files in the folder and its sub-folders (SPL-02, SPL-05) -------------------------------------------

def test_splitting_uses_only_the_files_directly_in_the_folder(library, config_dir):
    directory = put_model(library, "Knight", "knight.stl", "Base/base.stl", id=ID)
    assert "/split" not in client_for(config_dir, library).get(f"/models/{ID}").text
    put(directory, "orc.stl")
    page = client_for(config_dir, library).get(f"/models/{ID}/split").text
    assert "base.stl" not in page and "Sub-folders stay where they are" in page
    assert [m.title for m in propose_split(directory).models] == ["knight", "orc"]


def test_all_models_are_shown_right_after_splitting(web, library, mini_bundle):
    """AC-SRT-27, through the page."""
    web.get("/")
    address = f"/models/{sidecar(mini_bundle)['id']}/split"
    page = web.get(address).text
    assert "next rescan" not in page
    answer = web.post(address, data={
        "stamp": re.search(r'name="stamp" value="([^"]*)"', page)[1], "by": "name", "result": "separate",
        "model": ["m0", "m1"], "title": ["cat", "dog"], "file": ["cat.stl", "dog.stl"], "to": ["m0", "m1"]})
    assert answer.status_code == 303
    shown = web.get("/").text
    assert all(f'<span class="title">{name}</span>' in shown for name in ("cat", "dog", "Sub"))


# --- a group (SPL-04) ---------------------------------------------------------------------------------------

def test_split_into_a_group(library):
    """AC-SRT-13."""
    directory = make_model(library, "Minis/Bundle", files=(*SIX, "readme.txt"), preview_file="goblin.stl",
                           file_info={"readme.txt": {"part_name": "info"}}, **DETAILS)
    run(library, directory, by_name(directory, "group"))
    group = read_group_record(directory)
    assert (group.title, group.description, group.preview_file) == ("Bundle", "May rewards", "goblin/goblin.stl")
    assert group.file_info == {"readme.txt": {"part_name": "info"}}
    result = scan_library(library)
    assert len(result.groups) == 1 and len(result.groups[0].members) == 5
    assert (directory / "readme.txt").is_file() and not (directory / SIDECAR).exists()
    assert result.problems == []
    assert read_sidecar(directory / "orc_arm").creator_name == "Mini Maker"


def test_group_keeps_a_model_file(library, bundle):
    split = by_name(bundle, "group")
    split.models = [m for m in split.models if m.title != "wizard"]
    split.rest["wizard.stl"] = "own"
    run(library, bundle, split)
    assert (bundle / "wizard.stl").is_file() and scan_library(library).problems == []


# --- files that belong to no model (SPL-10, CLN-33) ---------------------------------------------------------

def test_choices_for_other_files(library):
    """AC-SRT-14."""
    directory = make_model(library, "Bundle", files=("a.stl", "b.stl", "license.txt", "offer.pdf", "notes.txt"))
    split = by_name(directory, rest={"license.txt": "copy", "offer.pdf": "delete", "notes.txt": "ignore"})
    assert run(library, directory, split).not_deleted == []
    assert (directory / "a" / "license.txt").is_file() and (directory / "b" / "license.txt").is_file()
    assert sorted(p.name for p in directory.iterdir()) == [IGNORE_NAME, "a", "b", "notes.txt"]
    result = scan_library(library)
    assert result.problems == [] and result.ignored == [(directory, "notes.txt")]


def test_left_files_are_reported_as_today(library):
    directory = make_model(library, "Bundle", files=("a.stl", "b.stl", "readme.txt"))
    run(library, directory, by_name(directory))
    assert [p.kind for p in scan_library(library).problems] == [ProblemKind.LOOSE_FILES]


def test_ignored_model_file(library, bundle):
    """AC-SRT-14 (SPL-10, CLN-33)."""
    split = by_name(bundle)
    split.models = [m for m in split.models if m.title != "wizard"]
    split.rest["wizard.stl"] = "ignore"
    run(library, bundle, split)
    result = scan_library(library)
    assert (bundle / "wizard.stl").is_file() and result.problems == [] and result.candidates == []
    assert result.ignored == [(bundle, "wizard.stl")]


# --- refusals and failures (SPL-08) -------------------------------------------------------------------------

def test_refusals_change_nothing(library, bundle):
    (bundle / "Taken").mkdir()
    five = [m for m in by_name(bundle).models if m.title != "wizard"]
    for title, text in [("", "needs a name"), ("...", "usable"), ("GOBLIN", "used twice"), ("taken", "already exists")]:
        refused(library, bundle, Split("separate", [*five, SplitModel(title, ["wizard.stl"])]), text)
    for choice in ("leave", "copy", "delete", "own"):
        refused(library, bundle, Split("separate", five, {"wizard.stl": choice}), "wizard.stl")
    refused(library, bundle, Split("separate", [SplitModel("All", list(SIX))]), "at least two")
    refused(library, bundle, Split("other", by_name(bundle).models), "choose")


def test_a_model_needs_a_model_file(library):
    directory = make_model(library, "Bundle", files=("a.stl", "b.stl", "readme.txt"))
    models = [SplitModel("a", ["a.stl"]), SplitModel("b", ["b.stl"]), SplitModel("c", ["readme.txt"])]
    refused(library, directory, Split("separate", models), "no model file")


def test_changed_files_are_refused(library, bundle):
    """SPL-08: a file has changed since the page was opened."""
    split, seen = by_name(bundle), stamp(bundle)
    (bundle / "new.stl").write_bytes(b"x")
    before = tree(library)
    with pytest.raises(SplitRefused, match="changed"):
        split_model(bundle, split, seen)
    assert tree(library) == before


@pytest.mark.parametrize("failing", ["orc_arm.stl", "wizard.stl"])
@pytest.mark.parametrize("result", ["separate", "group"])
def test_a_failed_move_puts_everything_back(library, bundle, monkeypatch, failing, result):
    """AC-SRT-17."""
    before, original = tree(library), splitting._rename

    def rename(source, target):
        if source.name == failing and source.parent == bundle:
            raise PermissionError(13, "Permission denied")
        original(source, target)

    monkeypatch.setattr(splitting, "_rename", rename)
    with pytest.raises(SplitRefused, match=failing):
        run(library, bundle, by_name(bundle, result))
    assert tree(library) == before


@pytest.mark.parametrize("result", ["separate", "group"])
def test_a_failed_record_puts_everything_back(library, monkeypatch, result):
    directory = make_model(library, "Bundle", files=("a.stl", "b.stl", "notes.txt", "license.txt"))
    ignore_files(directory, ["license.txt"])
    before = tree(library)
    monkeypatch.setattr(splitting, "_remove_record", lambda path: (_ for _ in ()).throw(OSError(5, "Disk error")))
    rest = {"notes.txt": "ignore"} if result == "separate" else {}
    split = by_name(directory, result, rest)
    split.rest = {k: v for k, v in split.rest.items() if k == "notes.txt"}
    with pytest.raises(SplitRefused, match="Disk error"):
        run(library, directory, split)
    assert tree(library) == before


def test_a_file_that_cannot_be_deleted_stays(library, monkeypatch):
    directory = make_model(library, "Bundle", files=("a.stl", "b.stl", "offer.pdf"))
    monkeypatch.setattr(splitting, "_delete", lambda path: (_ for _ in ()).throw(OSError(13, "Permission denied")))
    outcome = run(library, directory, by_name(directory, rest={"offer.pdf": "delete"}))
    assert outcome.not_deleted == ["offer.pdf"] and (directory / "a" / "a.stl").is_file()


def test_changed_files_are_not_split(box, library, client):
    data = split_form(client.get("/sort/split?path=Box").text)
    put(library, "Box/new.stl")
    before = tree(library)
    page = client.post("/sort/split", data=data)
    assert page.status_code == 409 and "have changed" in page.text and tree(library) == before


def test_splitting_is_undone_if_a_sub_folder_gets_no_record(library, mini_bundle, monkeypatch):
    """SPL-08."""
    before, original = tree(library), splitting.write_sidecar

    def write(folder, new):
        if folder.name == "Sub":
            raise PermissionError(13, "Permission denied")
        original(folder, new)

    monkeypatch.setattr(splitting, "write_sidecar", write)
    with pytest.raises(SplitRefused, match="Nothing was changed"):
        split_model(mini_bundle, propose_split(mini_bundle), stamp(mini_bundle))
    assert tree(library) == before


# --- the pages (SPL-01, SPL-03, SPL-09, SPL-10) -------------------------------------------------------------

def test_offered_only_for_several_models(library, config_dir, bundle):
    """AC-SRT-11, SPL-01."""
    single = make_model(library, "Clip", files=("clip.stl", "clip.3mf"))
    member = make_model(library, "Set/Part", files=("a.stl", "b.stl"))
    make_group(library, "Set")
    web = client_for(config_dir, library)
    assert f"/models/{ID}/split" in web.get(f"/models/{ID}").text
    for directory in (single, member):
        model_id = read_sidecar(directory).id
        assert "/split" not in web.get(f"/models/{model_id}").text
        assert web.get(f"/models/{model_id}/split").status_code == 400
        assert web.post(f"/models/{model_id}/split", data={}).status_code == 400
    assert web.get("/models/none/split").status_code == 404


def test_page_shows_the_proposal_and_changes_nothing(library, config_dir, bundle):
    """AC-SRT-06, SPL-02."""
    before = tree(library)
    web = client_for(config_dir, library)
    page = web.get(f"/models/{ID}/split").text
    assert 'value="orc_arm"' in page and 'value="orc"' not in page
    assert 'value="orc"' in web.get(f"/models/{ID}/split?by=word").text
    assert tree(library) == before


def test_splitting_shows_the_level(library, config_dir, bundle):
    """SPL-09."""
    web = client_for(config_dir, library)
    response = web.post(f"/models/{ID}/split", data=form(bundle, by_name(bundle)), follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"].startswith("/?cat=Minis%2FBundle")
    page = web.get(response.headers["location"]).text
    assert "goblin" in page and web.get(f"/models/{ID}").status_code == 404


def test_splitting_shows_the_group(library, config_dir, bundle):
    web = client_for(config_dir, library)
    response = web.post(f"/models/{ID}/split", data=form(bundle, by_name(bundle, "group")), follow_redirects=False)
    assert response.headers["location"] == f"/groups/{read_group_record(bundle).id}"
    assert web.get(response.headers["location"]).status_code == 200


def test_a_refusal_keeps_what_was_entered(library, config_dir, bundle):
    split = by_name(bundle)
    split.models[0].title = "My goblins"
    split.models[1].title = ""
    response = client_for(config_dir, library).post(f"/models/{ID}/split", data=form(bundle, split))
    assert response.status_code == 400 and "needs a name" in response.text and 'value="My goblins"' in response.text


def test_a_changed_folder_shows_a_new_proposal(library, config_dir, bundle):
    data = form(bundle, by_name(bundle))
    (bundle / "new.stl").write_bytes(b"x")
    response = client_for(config_dir, library).post(f"/models/{ID}/split", data=data)
    assert response.status_code == 409 and "changed" in response.text and 'value="new"' in response.text
    assert (bundle / "goblin.stl").is_file()


def test_not_deleted_files_are_named(library, config_dir, monkeypatch):
    directory = make_model(library, "Bundle", id=ID, files=("a.stl", "b.stl", "offer.pdf"))
    monkeypatch.setattr(splitting, "_delete", lambda path: (_ for _ in ()).throw(OSError(13, "Permission denied")))
    web = client_for(config_dir, library)
    page = web.post(f"/models/{ID}/split", data=form(directory, by_name(directory, rest={"offer.pdf": "delete"})))
    assert "offer.pdf could not be deleted" in page.text


def test_ask_again(library, config_dir, bundle):
    """AC-SRT-18 (CLN-29)."""
    split = by_name(bundle)
    split.models = [m for m in split.models if m.title != "wizard"]
    split.rest["wizard.stl"] = "ignore"
    web = client_for(config_dir, library)
    web.post(f"/models/{ID}/split", data=form(bundle, split))
    assert "Ask again" not in web.get("/").text
    assert "Ask again" in web.get("/settings").text
    data = {"action": "ask-again", "path": "Minis/Bundle", "name": "wizard.stl"}
    page = web.post("/problems/fix", data=data).text
    assert not (bundle / IGNORE_NAME).exists() and ProblemKind.NESTED.value in page and "Ask again" not in page
    assert web.post("/problems/fix", data=data).status_code == 404


def test_split_is_an_icon(pets, client):
    """SPL-01."""
    page = client.get(f"/models/{ID}").text
    location = page.split('class="title-row"')[1].split("</div>")[0]  # TRL-07
    assert f'href="/models/{ID}/split" aria-label="Split into models" title="Split into models"' in location
    assert page.count(f"/models/{ID}/split") == 1


def test_details_are_mentioned_for_a_folder_with_a_record(pets, client):
    """SPL-01."""
    assert "description, keywords, creator" in client.get(f"/models/{ID}/split").text


def test_separate_stays_the_default(pets):
    assert propose_split(pets).result == SEPARATE


# --- dissolving the folder (SPL-04, SPL-10) -----------------------------------------------------------------

def test_dissolve_moves_the_models_up(library, pets):
    """AC-SRT-15."""
    outcome = dissolve(library, pets)
    assert inside(library / "Minis") == ["cat", "dog"]
    for name in ("cat", "dog"):
        folder = library / "Minis" / name
        assert inside(folder) == ["3dbutler.json", f"{name}.stl", "readme.txt"]
        record = read_sidecar(folder)
        assert (record.title, record.creator_name, record.keywords) == (name, "Mini Maker", ["fantasy"])
    assert outcome.directory == library / "Minis" and outcome.left is None and outcome.not_deleted == []
    assert scan_library(library).problems == []


def test_a_taken_name_is_refused(library, pets):
    """AC-SRT-15."""
    split = propose_split(pets, result=DISSOLVE)
    make_model(library, "Minis/Cat")
    before = tree(library)
    with pytest.raises(SplitRefused, match="already exists in “Minis”"):
        run(library, pets, split)
    assert tree(library) == before


def test_the_proposal_has_free_names(library, pets):
    make_model(library, "Minis/Cat")
    assert [m.title for m in propose_split(pets, result=DISSOLVE).models] == ["cat (2)", "dog"]


@pytest.mark.parametrize("name", ["Bundle", "bundle"])
def test_the_folders_own_name(library, pets, name):
    split = propose_split(pets, result=DISSOLVE)
    split.models[0].title = name
    run(library, pets, split)
    assert inside(library / "Minis") == sorted([name, "dog"])
    assert inside(library / "Minis" / name) == ["3dbutler.json", "cat.stl", "readme.txt"]


def test_deleted_and_moved_files(library):
    directory = make_model(library, "Bundle", files=("a.stl", "b.stl", "notes.txt", "offer.pdf"))
    split = propose_split(directory, result=DISSOLVE)
    assert split.rest == {"notes.txt": "copy", "offer.pdf": "copy"}
    split.models[1].files.append("notes.txt")
    split.rest = {"offer.pdf": "delete"}
    run(library, directory, split)
    assert inside(library) == ["a", "b"]
    assert inside(library / "a") == ["3dbutler.json", "a.stl"]
    assert inside(library / "b") == ["3dbutler.json", "b.stl", "notes.txt"]


@pytest.mark.parametrize(("name", "choice"), [("readme.txt", "leave"), ("readme.txt", "ignore"),
                                              ("readme.txt", "own"), ("cat.stl", "ignore"), ("cat.stl", "copy"),
                                              ("cat.stl", "delete")])
def test_nothing_can_stay_in_the_folder(library, pets, name, choice):
    split = propose_split(pets, result=DISSOLVE)
    split.models = [m for m in split.models if name not in m.files]
    split.rest[name] = choice
    before = tree(library)
    with pytest.raises(SplitRefused, match=name):
        run(library, pets, split)
    assert tree(library) == before


def test_system_files_and_an_old_note_do_not_keep_the_folder(library, pets):
    (pets / ".DS_Store").write_bytes(b"x")
    (pets / IGNORE_NAME).write_text(json.dumps({"files": ["gone.txt"], "separate": True}), encoding="utf-8")
    assert cannot_dissolve(pets) == ""
    dissolve(library, pets)
    assert not pets.exists()


@pytest.mark.parametrize("own_name", [False, True])
def test_an_undeletable_file_keeps_the_folder(library, pets, monkeypatch, own_name):
    split = propose_split(pets, result=DISSOLVE)
    split.rest = {"readme.txt": "delete"}
    if own_name:
        split.models[0].title = "Bundle"
    monkeypatch.setattr(splitting, "_delete", lambda path: (_ for _ in ()).throw(OSError(13, "Permission denied")))
    outcome = run(library, pets, split)
    assert outcome.not_deleted == ["readme.txt"]
    assert outcome.left.name == ("Bundle (rest)" if own_name else "Bundle")
    assert inside(outcome.left) == ["readme.txt"]


@pytest.mark.parametrize("own_name", [False, True])
@pytest.mark.parametrize("failing", ["Bundle", "dog.stl", "Lid", "record"])
def test_a_failure_while_dissolving_puts_everything_back(library, pets, monkeypatch, failing, own_name):
    put(pets, "Lid/lid.stl")
    split = propose_split(pets, result=DISSOLVE)
    if own_name:
        split.models[0].title = "Bundle"
    elif failing == "Bundle":
        pytest.skip("the folder is renamed only for its own name")
    before, original, failed = tree(library), splitting._rename, []

    def rename(source, target):
        if source.name == failing and not failed:
            failed.append(source)
            raise PermissionError(13, "Permission denied")
        original(source, target)

    monkeypatch.setattr(splitting, "_rename", rename)
    if failing == "record":
        monkeypatch.setattr(splitting, "_remove_record", lambda path: (_ for _ in ()).throw(OSError(5, "Disk error")))
    with pytest.raises(SplitRefused, match="Nothing was changed"):
        run(library, pets, split)
    assert tree(library) == before


def test_sub_folders_with_model_files_move_along(library, pets):
    put(pets, "Lid/lid.stl", "Deep/More/deep.stl")
    make_model(library, "Minis/Bundle/Bundle", files=("inner.stl",))  # named like the folder itself
    dissolve(library, pets)
    assert inside(library / "Minis") == ["Bundle", "Deep", "Lid", "cat", "dog"]
    assert (library / "Minis/Deep/More/deep.stl").is_file()
    assert inside(library / "Minis/Bundle") == ["3dbutler.json", "inner.stl"]


def test_a_model_and_a_sub_folder_of_the_same_name(library, pets):
    put(pets, "Lid/lid.stl")
    split = propose_split(pets, result=DISSOLVE)
    split.models[0].title = "lid"
    before = tree(library)
    with pytest.raises(SplitRefused, match="“lid”"):
        run(library, pets, split)
    assert tree(library) == before


# --- when dissolving is not offered (SPL-14) ----------------------------------------------------------------

@pytest.mark.parametrize(("prepare", "named"), [
    (images, "images"), (ignored_file, "readme.txt"), (ignored_folder, "Old"),
    (lambda folder: (folder / ".hidden").write_bytes(b"x"), ".hidden"),
    (lambda folder: (folder / ".git").mkdir(), ".git"),
    (lambda folder: put(folder, "Lid/lid.stl", "../Lid/other.stl"), "Lid")])
def test_dissolving_is_not_offered(library, pets, client, prepare, named):
    """AC-SRT-16."""
    assert 'value="dissolve"' in client.get(f"/models/{ID}/split").text
    prepare(pets)
    assert named in cannot_dissolve(pets)
    page = client.get(f"/models/{ID}/split?result=dissolve").text
    assert 'value="dissolve"' not in page and re.search(rf"cannot be dissolved[^<]*{re.escape(named)}", page)
    split = propose_split(pets, result=DISSOLVE)
    before = tree(library)
    with pytest.raises(SplitRefused, match=re.escape(named)):
        run(library, pets, split)
    assert tree(library) == before


def test_a_model_with_such_a_folder_is_not_dissolved(web, library, locked_folder):
    mini_bundle = make_model(library, "Bundle", files=("cat.stl", "dog.stl"))
    put(mini_bundle, "Sub/s.stl")
    locked_folder(mini_bundle / "Sub")
    page = web.get(f"/models/{sidecar(mini_bundle)['id']}/split")
    assert page.status_code == 200 and "cannot be dissolved" in page.text and "Sub" in page.text


# --- dissolving on the pages (SPL-04, SPL-09) ---------------------------------------------------------------

def test_the_answers_name_what_happens(library, pets, client):
    make_model(library, "Loose", id=ID[:-1] + "1", files=("a.stl", "b.stl"))
    page = client.get(f"/models/{ID}/split").text
    for text in ("What happens to the folder?", "Treat it as a category with separate models",
                 "Treat it as a group with these models as members",
                 "Dissolve it: Move the models to “Minis” and delete it afterwards", "Propose models:"):
        assert text in page
    assert "Move the models to the library folder and delete it afterwards" in client.get(
        f"/models/{ID[:-1]}1/split").text


def test_dissolving_shows_the_parent(library, pets, client):
    response = client.post(f"/models/{ID}/split", data=form(pets, propose_split(pets, result=DISSOLVE)),
                        follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/?cat=Minis"
    page = client.get("/?cat=Minis").text
    assert "Bundle was dissolved. Its models are in “Minis” now." in page


def test_dissolving_in_the_library_folder(library, client):
    directory = make_model(library, "Bundle", id=ID, files=("a.stl", "b.stl"))
    page = client.post(f"/models/{ID}/split", data=form(directory, propose_split(directory, result=DISSOLVE))).text
    assert "Its models are in the library folder now." in page


def test_a_file_left_behind_is_named(library, pets, client, monkeypatch):
    monkeypatch.setattr(splitting, "_delete", lambda path: (_ for _ in ()).throw(OSError(13, "Permission denied")))
    split = propose_split(pets, result=DISSOLVE)
    split.rest = {"readme.txt": "delete"}
    page = client.post(f"/models/{ID}/split", data=form(pets, split)).text
    assert "readme.txt could not be deleted and is still in the folder “Bundle”." in page
    assert "was dissolved" not in page


def test_dissolving_an_unclear_folder(library, client):
    """SPL-04, SPL-05: "Several models" of a folder without a record; its sub-folder is adopted in its new place."""
    put(library, "Minis/Box/box.stl", "Minis/Box/Lid/lid.stl")
    page = client.get("/sort/split?path=Minis/Box").text
    assert 'value="dissolve"' in page and 'value="group"' not in page
    assert "description, keywords, creator" not in page  # SPL-01
    folder = library / "Minis" / "Box"
    data = form(folder, propose_split(folder, result=DISSOLVE)) | {"path": "Minis/Box"}
    page = client.post("/sort/split", data=data).text
    assert "Box was dissolved. Its models are in “Minis” now." in page
    assert inside(library / "Minis") == ["Lid", "box"]
    assert sorted(m.title for m in scan_library(library).models) == ["Lid", "box"]
