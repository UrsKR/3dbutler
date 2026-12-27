"""Sorting out folders in a real browser (specs/areas/sorting.md)."""

import re

import pytest
from browser import shot
from conftest import SIDECAR, make_model, put, tree
from playwright.sync_api import expect

from threedbutler.sidecar import read_sidecar

pytestmark = pytest.mark.ui

ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e21"
CONFIRM = "ControlOrMeta+Enter"
FILES = ("goblin.stl", "goblin_supported.stl", "orc_body.stl", "orc_arm.stl", "knight.stl", "wizard.stl",
         "license.txt", "notes.txt")
DISSOLVE = "Dissolve it: Move the models to “Minis” and delete it afterwards"


@pytest.fixture
def live_questions(tmp_path, serve):
    library = tmp_path / "library"
    put(library, "Box/box.3mf", "Box/Lid/lid.stl", "Crate/crate.3mf", "Crate/Lid/lid.stl", "Crate/Hinge/hinge.stl",
        "Dragon/STL/dragon.stl", "Dragon/Supported/dragon.stl", "Set/a.stl", "Set/b.stl", "Set/Base/base.stl",
        "Tin/tin.stl", "Tin/Lid/lid.stl")
    make_model(library, "Vase", keywords=["home"])
    make_model(library, "Vase/Insert", keywords=["small"])
    return serve(library), library


@pytest.fixture
def live_kinds(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Dragon/STL", files=("dragon.stl", "wing.stl"), creator_name="Ann", keywords=["red"],
               file_info={"wing.stl": {"part_name": "Wing"}}, license="CC0")
    make_model(library, "Dragon/Supported", files=("dragon.stl",), creator_name="Bob", keywords=["big"])
    make_model(library, "Elf/3MF")
    make_model(library, "Elf/STL")
    make_model(library, "Robot/Left arm")
    make_model(library, "Robot/Right arm")
    return serve(library), library


@pytest.fixture
def live_bundle(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Minis/Bundle", id=ID, files=FILES, creator_name="Mini Maker")
    return serve(library), library / "Minis" / "Bundle"


@pytest.fixture
def live_pets(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Minis/Bundle", id=ID, files=("cat.stl", "dog.stl", "owl.stl", "license.txt", "notes.txt"),
               creator_name="Mini Maker")
    put(tmp_path, "Downloads/Lamp/lamp.stl", "Downloads/Hook/hook.stl")
    return serve(library), library, tmp_path / "Downloads"


def options(select):
    return select.locator("option").all_text_contents()


# --- the questions (CLN-02, CLN-03, CLN-12) -----------------------------------------------------------------

def test_sort_folders(page, live_questions):
    base, library = live_questions
    page.goto(base)
    page.get_by_role("button", name="Rescan library").click()
    expect(page.get_by_text("not sure about 6 folders.")).to_be_visible()
    shot(page, "overview")
    page.get_by_role("link", name="Tell it what").click()

    expect(page.get_by_text("Folder 1 of 6")).to_be_visible()
    expect(page.locator("input[name=answer]:checked")).to_have_count(0)
    shot(page, "question")
    page.get_by_role("radio", name="One model").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("Box is one model now.")).to_be_visible()

    expect(page.locator(".sort-folder code")).to_have_text("Crate")
    page.get_by_role("link", name="Later").click()
    expect(page.locator(".sort-folder code")).to_have_text("Dragon")
    expect(page.get_by_role("radio", name="One model")).to_be_checked()
    page.get_by_role("button", name="Continue").click()

    expect(page.locator(".sort-folder code")).to_have_text("Set")
    page.get_by_role("radio", name="Several unrelated models").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.locator(".split-model")).to_have_count(2)
    page.get_by_role("link", name="By first word").click()
    expect(page.locator(".split-model")).to_have_count(2)
    shot(page, "split")
    page.get_by_role("link", name="Cancel").click()
    expect(page.locator(".sort-folder code")).to_have_text("Set")
    page.get_by_role("radio", name="Several unrelated models").check()
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("button", name="Split", exact=True).click()
    assert (library / "Set" / "a" / "a.stl").is_file()

    page.get_by_role("link", name="Later").click()  # Tin
    expect(page.locator(".sort-folder code")).to_have_text("Vase")
    shot(page, "inner")
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("The details of this model are lost")).to_contain_text("Insert")
    shot(page, "loss")
    page.get_by_role("button", name="Make it one model").click()
    expect(page.get_by_text("still not sure about 2 folders.")).to_be_visible()
    page.get_by_role("link", name="Start again").click()
    page.get_by_role("radio", name="Ignore and don't ask again").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.locator(".sort-folder code")).to_have_text("Tin")
    page.get_by_role("radio", name="One model").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("knows what all folders are.")).to_be_visible()
    shot(page, "end")
    page.get_by_role("link", name="Settings").click()
    page.get_by_role("button", name="Ask again about Crate").click()
    page.get_by_role("link", name="Tell it what").click()
    expect(page.locator(".sort-folder code")).to_have_text("Crate")


def test_later_and_stop(page, live_questions):
    """AC-SRT-03."""
    base, library = live_questions
    before = tree(library)
    page.goto(f"{base}/sort")
    expect(page.get_by_text("Folder 1 of 6")).to_be_visible()
    page.get_by_role("link", name="Later").click()
    expect(page.get_by_text("Folder 2 of 6")).to_be_visible()
    page.get_by_role("link", name="Stop").click()
    expect(page.get_by_text("not sure about 6 folders.")).to_be_visible()
    assert tree(library) == before
    page.get_by_role("link", name="Tell it what").click()
    expect(page.get_by_text("Folder 1 of 6")).to_be_visible()
    expect(page.locator(".sort-folder code")).to_have_text("Box")


def test_sorting_with_the_keys(page, live_questions):
    """AC-DLG-13: "Continue" and "Split"; holding the key does nothing more."""
    base, library = live_questions
    page.goto(f"{base}/sort?at=Crate")
    page.get_by_role("radio", name="One model").check()
    page.keyboard.down("ControlOrMeta")
    page.keyboard.down("Enter")
    expect(page.get_by_text("Crate is one model now.")).to_be_visible()
    expect(page.locator(".sort-folder code")).to_have_text("Dragon")
    expect(page.get_by_role("radio", name="One model")).to_be_checked()  # so the key would answer this one, too
    page.keyboard.down("Enter")  # held
    page.wait_for_timeout(500)
    expect(page.locator(".sort-folder code")).to_have_text("Dragon")
    page.keyboard.up("Enter")
    page.keyboard.up("ControlOrMeta")
    page.goto(f"{base}/sort?at=Set")
    page.get_by_role("radio", name="Several unrelated models").check()
    page.keyboard.press(CONFIRM)
    expect(page.locator(".split-model")).to_have_count(2)
    page.keyboard.press(CONFIRM)
    expect(page.locator(".split-model")).to_have_count(0)
    assert (library / "Set" / "a" / "a.stl").is_file()


# --- problems with folders (FIX-04) -------------------------------------------------------------------------

def test_a_cancelled_question_changes_nothing(page, tmp_path, serve):
    """AC-SRT-23."""
    library = tmp_path / "library"
    make_model(library, "Hook")
    put(library, "loose.stl")
    for name in ("Empty", "Old"):
        (library / name).mkdir()
    before = tree(library)
    page.goto(serve(library))
    page.locator("details.problems summary").click()
    for name in ("Create model folder", "Delete all empty folders", "Delete folder"):
        page.get_by_role("button", name=name, exact=True).first.click()
        box = page.locator("dialog.app-dialog")
        box.get_by_role("button", name="Cancel").click()
        expect(box).to_have_count(0)
    page.reload()
    assert tree(library) == before


# --- combining (CLN-13, CLN-28) -----------------------------------------------------------------------------

def test_combine_and_keep_separate(page, live_kinds):
    base, library = live_kinds
    page.goto(base)
    page.get_by_role("link", name="Tell it what").click()
    expect(page.get_by_role("heading", name="Do these belong together?")).to_be_visible()
    shot(page, "question")
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_role("heading", name="Combine into one model")).to_be_visible()
    shot(page, "combine")
    page.get_by_role("button", name="Combine").click()  # the browser asks for the creator first
    expect(page.get_by_role("heading", name="Combine into one model")).to_be_visible()
    page.get_by_role("radio", name="Bob").check()
    page.get_by_role("button", name="Combine").click()
    expect(page.get_by_text("Dragon is one model now.")).to_be_visible()
    assert read_sidecar(library / "Dragon").creator_name == "Bob"

    page.get_by_role("radio", name="Keep them separate").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("The models in Elf stay separate. You can change this in the settings.")).to_be_visible()
    page.get_by_role("link", name="Settings").click()
    expect(page.get_by_role("heading", name="Models kept separate")).to_be_visible()
    shot(page, "settings")
    page.get_by_role("button", name="Ask again about Elf").click()
    expect(page.get_by_role("heading", name="Models kept separate")).to_have_count(0)
    expect(page.get_by_text("not sure about 1 folder.")).to_be_visible()


def test_combine_a_level(page, live_kinds):
    base, library = live_kinds
    page.goto(base)
    expect(page.get_by_role("link", name="Combine into one model")).to_have_count(0)
    page.get_by_role("link", name="Robot").first.click()
    link = page.get_by_role("link", name="Combine into one model")
    expect(link).to_be_visible()
    shot(page, "overview")
    link.click()
    page.get_by_role("link", name="Cancel").click()
    link.click()
    page.get_by_role("button", name="Combine").click()
    expect(page.get_by_role("heading", name="Robot", exact=True)).to_be_visible()
    shot(page, "model")
    assert (library / "Robot" / "Left arm" / "model.stl").is_file()


def test_combining_with_the_keys(page, live_kinds):
    """AC-DLG-13."""
    base, library = live_kinds
    page.goto(f"{base}/combine?path=Robot")
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("heading", name="Robot", exact=True)).to_be_visible()
    assert (library / "Robot" / SIDECAR).is_file()


# --- splitting (SPL-02 to SPL-10) ---------------------------------------------------------------------------

def test_correct_the_proposal_and_split(page, live_bundle):
    base, folder = live_bundle
    page.goto(f"{base}/models/{ID}")
    page.get_by_role("link", name="Split into models").click()
    expect(page.locator(".split-model")).to_have_count(5)
    combine = page.get_by_role("button", name="Combine selected")
    expect(combine).to_be_disabled()
    page.get_by_label("Select orc_arm to combine").check()
    page.get_by_label("Select orc_body to combine").check()
    combine.click()
    expect(page.locator(".split-model")).to_have_count(4)
    page.keyboard.type("Orc")  # the name of the combined model is selected
    page.get_by_label("Where goblin_supported.stl goes").select_option("New model")
    expect(page.locator(".split-model")).to_have_count(5)
    page.get_by_label("Where goblin_supported.stl goes").select_option("goblin")
    expect(page.locator(".split-model")).to_have_count(4)  # the empty model is gone
    page.get_by_label("Where wizard.stl goes").select_option("Ignore and don't ask again")
    expect(page.locator(".split-model")).to_have_count(3)
    expect(page.locator(".split-rest .split-name")).to_have_text(["license.txt", "notes.txt", "wizard.stl"])
    page.get_by_label("For all files in no model").select_option("Copy to every model")
    page.get_by_label("Where notes.txt goes").select_option("Delete for good")
    assert sorted(p.name for p in folder.iterdir()) == sorted([*FILES, "3dbutler.json"])  # nothing changed yet
    page.get_by_role("button", name="Split", exact=True).click()
    page.wait_for_url(re.compile(r"\?cat="))
    expect(page.get_by_role("link", name="Orc")).to_be_visible()
    assert sorted(p.name for p in (folder / "Orc").iterdir()) == [
        "3dbutler.json", "license.txt", "orc_arm.stl", "orc_body.stl"]
    assert sorted(p.name for p in folder.iterdir()) == [
        "3dbutler-ignore.json", "Orc", "goblin", "knight", "wizard.stl"]


def test_split_into_a_group_on_the_page(page, live_bundle):
    base, folder = live_bundle
    page.goto(f"{base}/models/{ID}/split?by=word")
    expect(page.locator(".split-model")).to_have_count(4)
    page.get_by_label("Treat it as a group with these models as members").check()
    expect(page.get_by_label("Where notes.txt goes")).to_have_value("own")
    expect(page.get_by_label("For all files in no model")).to_be_hidden()
    page.get_by_role("link", name="By name").click()  # keeps the choice
    expect(page.get_by_label("Treat it as a group with these models as members")).to_be_checked()
    page.get_by_role("button", name="Split", exact=True).click()
    page.wait_for_url(re.compile("/groups/"))
    expect(page.get_by_role("heading", name="Bundle")).to_be_visible()
    assert (folder / "notes.txt").is_file() and (folder / "goblin" / "goblin.stl").is_file()


def test_cancel_and_ask_again(page, live_bundle):
    base, folder = live_bundle
    page.goto(f"{base}/models/{ID}/split")
    page.get_by_role("link", name="Cancel").click()
    page.wait_for_url(f"{base}/models/{ID}")
    assert (folder / "goblin.stl").is_file()
    page.goto(f"{base}/models/{ID}/split")
    page.get_by_label("For all files in no model").select_option("Ignore and don't ask again")
    page.get_by_role("button", name="Split", exact=True).click()
    page.wait_for_url(re.compile(r"\?cat="))
    expect(page.get_by_text("2 files are ignored now. You can change this in the settings.")).to_be_visible()
    page.goto(f"{base}/settings")
    page.get_by_role("button", name="Ask again about notes.txt").click()
    expect(page.get_by_role("button", name="Ask again about")).to_have_count(1)  # license.txt stays ignored
    page.goto(base)
    page.locator("details.problems summary").click()
    expect(page.get_by_text("Files outside any model folder")).to_be_visible()


# --- dissolving (SPL-04, SPL-14) ----------------------------------------------------------------------------

def test_dissolve_on_the_page(page, live_pets):
    base, library, _ = live_pets
    page.goto(f"{base}/models/{ID}")
    shot(page, "model")
    page.get_by_role("link", name="Split into models").click()
    page.get_by_label("Where owl.stl goes").select_option("Ignore and don't ask again")
    expect(page.locator(".split-model")).to_have_count(2)
    shot(page, "separate")
    page.get_by_label(DISSOLVE).check()
    expect(page.locator(".split-model")).to_have_count(3)  # SPL-10: a model file has to belong to a model
    notes = page.get_by_label("Where notes.txt goes")
    expect(notes).to_have_value("copy")
    assert options(notes) == ["cat", "dog", "owl", "New model", "Copy to every model", "Delete for good"]
    assert options(page.get_by_label("For all files in no model")) == [
        "For all...", "Copy to every model", "Delete for good"]
    expect(page.get_by_text("Each model gets a folder of its name in “Minis”.")).to_be_visible()
    expect(page.get_by_text("inside the present folder")).to_be_hidden()
    shot(page, "dissolve")
    page.get_by_role("link", name="By first word").click()  # keeps the choice
    expect(page.get_by_label(DISSOLVE)).to_be_checked()
    page.get_by_label("Where notes.txt goes").select_option("Delete for good")
    page.get_by_role("button", name="Split", exact=True).click()
    page.wait_for_url(re.compile(r"\?cat=Minis$"))
    expect(page.get_by_text("Bundle was dissolved. Its models are in “Minis” now.")).to_be_visible()
    shot(page, "dissolved")
    assert sorted(p.name for p in (library / "Minis").iterdir()) == ["cat", "dog", "owl"]
    assert sorted(p.name for p in (library / "Minis" / "owl").iterdir()) == ["3dbutler.json", "license.txt", "owl.stl"]


def test_dissolving_that_is_not_possible(page, live_pets):
    base, library, _ = live_pets
    (library / "Minis/Bundle/images").mkdir()
    page.goto(f"{base}/models/{ID}/split")
    expect(page.get_by_text("The folder cannot be dissolved: the sub-folder “images” has no model files.")).to_be_visible()
    expect(page.get_by_label(DISSOLVE)).to_have_count(0)
    shot(page, "not-possible")
