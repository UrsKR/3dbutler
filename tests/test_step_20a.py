"""Step 20a: splitting a model into several models (SPEC-060 SPL-01 to SPL-11, AC-1 to AC-9)."""

import json

import pytest
from conftest import SIDECAR, make_model
from fastapi.testclient import TestClient

from threedbutler import splitting
from threedbutler.categories import relocate_level
from threedbutler.groups import read_group_record
from threedbutler.ignoring import IGNORE_NAME, ignore_files, ignored_files
from threedbutler.library import ProblemKind, scan_library
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.splitting import Split, SplitModel, SplitRefused, propose, split_model, stamp
from threedbutler.web.app import create_app

ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e20"
SIX = ("goblin.stl", "goblin_supported.stl", "orc_body.stl", "orc_arm.stl", "knight.stl", "wizard.stl")
DETAILS = {"description": "May rewards", "keywords": ["fantasy"], "creator_name": "Mini Maker",
           "license": "CC BY 4.0", "source_urls": ["https://example.org/may"]}


def titles(models):
    return {m.title: m.files for m in models}


def tree(root):
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


@pytest.fixture
def bundle(library):
    return make_model(library, "Minis/Bundle", id=ID, files=SIX, **DETAILS)


def by_name(directory, result="separate", rest=None):
    models, others = propose([p.name for p in directory.iterdir() if p.is_file() and p.name != SIDECAR])
    default = "leave" if result == "separate" else "own"
    return Split(result, models, {name: default for name in others} | (rest or {}))


def run(_library, directory, split):
    return split_model(directory, split, stamp(directory))


# --- SPL-02: the proposal --------------------------------------------------------------------------------

def test_proposal_by_name():
    """AC-1."""
    models, others = propose(SIX)
    assert titles(models) == {"goblin": ["goblin.stl", "goblin_supported.stl"], "knight": ["knight.stl"],
                              "orc_arm": ["orc_arm.stl"], "orc_body": ["orc_body.stl"], "wizard": ["wizard.stl"]}
    assert others == []


def test_proposal_by_first_word():
    """AC-1."""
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


# --- SPL-04, SPL-05, SPL-07: separate models -------------------------------------------------------------

def test_separate_models(library, bundle):
    """AC-3."""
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
    """AC-2, SPL-03."""
    split = Split("separate", [SplitModel("Orc: big", ["orc_arm.stl", "orc_body.stl"]),
                               SplitModel("Rest", ["goblin.stl", "goblin_supported.stl", "knight.stl", "wizard.stl"])])
    run(library, bundle, split)
    assert read_sidecar(bundle / "Orc- big").title == "Orc: big"  # LIB-05
    assert (bundle / "Orc- big" / "orc_arm.stl").is_file()


# --- SPL-04: a group -------------------------------------------------------------------------------------

def test_as_a_group(library):
    """AC-4."""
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


# --- SPL-10, SPL-11: files that belong to no model -------------------------------------------------------

def test_choices_for_other_files(library):
    """AC-8."""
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
    """AC-9."""
    split = by_name(bundle)
    split.models = [m for m in split.models if m.title != "wizard"]
    split.rest["wizard.stl"] = "ignore"
    run(library, bundle, split)
    result = scan_library(library)
    assert (bundle / "wizard.stl").is_file() and result.problems == [] and result.candidates == []
    assert result.ignored == [(bundle, "wizard.stl")]


# --- SPL-08: refusals and failures ------------------------------------------------------------------------

def refused(library, directory, split, text):
    before = tree(library)
    with pytest.raises(SplitRefused, match=text):
        run(library, directory, split)
    assert tree(library) == before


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
    """AC-6."""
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


# --- SPL-11: the ignore note elsewhere ---------------------------------------------------------------------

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
    client(config_dir, library).post("/problems/fix", data={"action": "delete-folder", "path": "Box"})
    assert not folder.exists()


def test_create_model_folders_leaves_ignored_files(library, config_dir):
    make_model(library, "Set/Base")
    for name in ("a.stl", "b.stl"):
        (library / "Set" / name).write_bytes(b"x")
    ignore_files(library / "Set", ["b.stl"])
    client(config_dir, library).post("/problems/fix", data={"action": "create-models", "path": "Set"})
    assert (library / "Set" / "a" / "a.stl").is_file() and (library / "Set" / "b.stl").is_file()


def test_merging_levels_joins_their_notes(library):
    """SPEC-048 DEP-22: a note in both levels is no name clash."""
    for level, name in (("One", "a.txt"), ("Two", "b.txt")):
        make_model(library, f"{level}/Model {level}")
        (library / level / name).write_bytes(b"x")
        ignore_files(library / level, [name])
    relocate_level(library, ["One"], ["Two"])
    assert not (library / "One").exists() and ignored_files(library / "Two") == {"a.txt", "b.txt"}
    assert scan_library(library).problems == []


# --- the pages (SPL-01, SPL-06, SPL-09, SPL-11) ------------------------------------------------------------

def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765")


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


def test_offered_only_for_several_models(library, config_dir, bundle):
    """AC-7, SPL-01."""
    single = make_model(library, "Clip", files=("clip.stl", "clip.3mf"))
    group = library / "Set"
    member = make_model(library, "Set/Part", files=("a.stl", "b.stl"))
    (group / "3dbutler-group.json").write_text(json.dumps({"id": "g", "title": "Set"}), encoding="utf-8")
    web = client(config_dir, library)
    assert f"/models/{ID}/split" in web.get(f"/models/{ID}").text
    for directory in (single, member):
        model_id = read_sidecar(directory).id
        assert "/split" not in web.get(f"/models/{model_id}").text
        assert web.get(f"/models/{model_id}/split").status_code == 400
        assert web.post(f"/models/{model_id}/split", data={}).status_code == 400
    assert web.get("/models/none/split").status_code == 404


def test_page_shows_the_proposal_and_changes_nothing(library, config_dir, bundle):
    """AC-5, SPL-02, SPL-06."""
    before = tree(library)
    web = client(config_dir, library)
    page = web.get(f"/models/{ID}/split").text
    assert 'value="orc_arm"' in page and 'value="orc"' not in page
    assert 'value="orc"' in web.get(f"/models/{ID}/split?by=word").text
    assert tree(library) == before


def test_splitting_shows_the_level(library, config_dir, bundle):
    """SPL-09."""
    web = client(config_dir, library)
    response = web.post(f"/models/{ID}/split", data=form(bundle, by_name(bundle)), follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"].startswith("/?cat=Minis%2FBundle")
    page = web.get(response.headers["location"]).text
    assert "goblin" in page and web.get(f"/models/{ID}").status_code == 404


def test_splitting_shows_the_group(library, config_dir, bundle):
    web = client(config_dir, library)
    response = web.post(f"/models/{ID}/split", data=form(bundle, by_name(bundle, "group")), follow_redirects=False)
    assert response.headers["location"] == f"/groups/{read_group_record(bundle).id}"
    assert web.get(response.headers["location"]).status_code == 200


def test_a_refusal_keeps_what_was_entered(library, config_dir, bundle):
    split = by_name(bundle)
    split.models[0].title = "My goblins"
    split.models[1].title = ""
    response = client(config_dir, library).post(f"/models/{ID}/split", data=form(bundle, split))
    assert response.status_code == 400 and "needs a name" in response.text and 'value="My goblins"' in response.text


def test_a_changed_folder_shows_a_new_proposal(library, config_dir, bundle):
    data = form(bundle, by_name(bundle))
    (bundle / "new.stl").write_bytes(b"x")
    response = client(config_dir, library).post(f"/models/{ID}/split", data=data)
    assert response.status_code == 409 and "changed" in response.text and 'value="new"' in response.text
    assert (bundle / "goblin.stl").is_file()


def test_not_deleted_files_are_named(library, config_dir, monkeypatch):
    directory = make_model(library, "Bundle", id=ID, files=("a.stl", "b.stl", "offer.pdf"))
    monkeypatch.setattr(splitting, "_delete", lambda path: (_ for _ in ()).throw(OSError(13, "Permission denied")))
    web = client(config_dir, library)
    page = web.post(f"/models/{ID}/split", data=form(directory, by_name(directory, rest={"offer.pdf": "delete"})))
    assert "offer.pdf could not be deleted" in page.text


def test_ask_again(library, config_dir, bundle):
    """AC-9, SPL-11."""
    split = by_name(bundle)
    split.models = [m for m in split.models if m.title != "wizard"]
    split.rest["wizard.stl"] = "ignore"
    web = client(config_dir, library)
    web.post(f"/models/{ID}/split", data=form(bundle, split))
    assert "Ask again" not in web.get("/").text
    assert "Ask again" in web.get("/settings").text
    data = {"action": "ask-again", "path": "Minis/Bundle", "name": "wizard.stl"}
    page = web.post("/problems/fix", data=data).text
    assert not (bundle / IGNORE_NAME).exists() and ProblemKind.NESTED.value in page and "Ask again" not in page
    assert web.post("/problems/fix", data=data).status_code == 404
