""""Add folder" in a real browser (specs/areas/adding.md)."""

import json
import re
import threading

import pytest
from browser import shot
from conftest import SIDECAR, STL_BYTES, make_group, make_model, put
from playwright.sync_api import expect

from threedbutler import importer

pytestmark = pytest.mark.ui

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e45"
CONFIRM = "ControlOrMeta+Enter"
ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e31"


@pytest.fixture
def live_stand(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Battery stand", files=("battery.3mf",))
    return serve(library), library


@pytest.fixture
def lid_rack(tmp_path):
    folder = tmp_path / "Downloads" / "Home" / "Kitchen" / "Lid rack"  # Downloads ends the proposal (DEP-12)
    folder.mkdir(parents=True)
    (folder / "lid.stl").write_bytes(STL_BYTES)
    (folder / "notes.txt").write_text("x")
    return folder


@pytest.fixture
def live_shelf_and_downloads(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Hook")
    source = tmp_path / "Downloads"
    put(source, "Kitchen/Lid rack/lid.stl", "Kitchen/Lid rack/notes.txt", "Kitchen/Pot/pot.stl",
        "Box/box.stl", "Box/Lid/lid.stl")
    return serve(library), library, source


def open_folder(page, url):
    page.goto(url)
    page.get_by_text("Add", exact=True).click()
    page.get_by_role("link", name="Add folder").click()
    dialog = page.get_by_role("dialog", name="Add folder")
    expect(dialog).to_be_visible()
    return dialog


def type_path(dialog, path):
    dialog.get_by_label("Folder or ZIP archive").fill(str(path))
    dialog.page.keyboard.press(CONFIRM)


def models(root):
    return sorted(p.parent.relative_to(root).as_posix() for p in root.rglob(SIDECAR))


@pytest.fixture
def live_unclear(tmp_path, serve):
    library = tmp_path / "library"
    library.mkdir()
    source = tmp_path / "Downloads"
    put(source, "Dragon/STL/d.stl", "Dragon/Supported/d.stl", "Box/box.3mf", "Box/Lid/lid.stl", "Bundle/cat.stl",
        "Bundle/dog.stl", "Bundle/readme.txt", "Lamp/lamp.stl")
    return serve(library), library, source


def open_import(page, base, path):
    page.goto(f"{base}/models/import-folder")
    page.get_by_label("Folder or ZIP archive").fill(str(path))
    page.get_by_role("button", name="Continue").click()


@pytest.fixture
def live_collection(tmp_path, serve):
    library = tmp_path / "library"
    library.mkdir()
    droid = "Toys & Gaming/Miniatures/Droid7"
    source = put(tmp_path / "3D Models", f"{droid}/droid7.3mf", f"{droid}/Core/part.stl",
                 f"{droid}/Fitted Torso/part.stl", f"{droid}/Gear Set/part.stl",
                 "Home/Slatwall/Shelf/4mm Hooks Spacer/shelf.stl", "Home/Slatwall/Shelf/Cloud/shelf.stl")
    return serve(library), library, source


def open_from_menu(page, url, path):
    page.goto(f"{url}/")
    page.get_by_text("Add", exact=True).click()  # OVR-17
    page.get_by_role("link", name="Add folder").click()
    page.get_by_label("Folder or ZIP archive").fill(str(path))
    page.get_by_role("button", name="Continue").click()


@pytest.fixture
def live_downloads(tmp_path, serve):
    library = tmp_path / "library"
    library.mkdir()
    source = put(tmp_path / "downloads", "Home/clip/model.stl", "Home/Kitchen/Lid rack/model.stl", "hook/model.stl")
    return serve(library), library, source


@pytest.fixture
def live_pets(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Minis/Bundle", id=ID, files=("cat.stl", "dog.stl", "owl.stl", "license.txt", "notes.txt"),
               creator_name="Mini Maker")
    put(tmp_path, "Downloads/Lamp/lamp.stl", "Downloads/Hook/hook.stl")
    return serve(library), library, tmp_path / "Downloads"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    library.mkdir()
    return serve(library)


# --- one folder (ADD-40, DLG-31, CLN-18) --------------------------------------------------------------------

def test_import_folder_end_to_end(page, live_stand, lid_rack):
    """AC-ADD-10 (ADD-40, DLG-31, DEP-12, ADD-47)."""
    url, library = live_stand
    page.goto(url)
    page.get_by_text("Add", exact=True).click()  # OVR-17: in the "Add" menu
    page.get_by_role("link", name="Add folder").click()
    dialog = page.get_by_role("dialog", name="Add folder")  # ADD-40
    dialog.get_by_label("Folder or ZIP archive").fill(str(lid_rack))
    dialog.get_by_role("button", name="Continue").click()
    expect(dialog.get_by_label("Title")).to_have_value("Lid rack")
    expect(dialog.get_by_label("Category", exact=True)).to_have_value("Home / Kitchen")  # DEP-06
    expect(dialog.locator(".import-files")).to_contain_text("lid.stl")
    expect(dialog.locator(".import-files")).to_contain_text("notes.txt")
    expect(dialog.get_by_text("Existing: Home. New: Kitchen.")).to_be_visible()  # DEP-13

    dialog.get_by_label("Category", exact=True).fill("Home")
    expect(dialog.get_by_text("Existing: Home.")).to_be_visible()

    dialog.get_by_role("button", name="Add folder").click()
    expect(page.get_by_role("heading", name="Lid rack")).to_be_visible()
    assert (library / "Home" / "Lid rack" / "lid.stl").exists()
    page.goto(url)
    expect(page.locator(".model-card")).to_have_count(2)


def test_choose_button_fills_path(page, live_stand, lid_rack):
    """ADD-40: the path picker starts at the typed path and fills the folder field."""
    url, _ = live_stand
    page.goto(url + "/models/import-folder")
    page.get_by_label("Folder or ZIP archive").fill(str(lid_rack.parent))
    page.get_by_role("button", name="Choose ...").click()
    dialog = page.locator("dialog.picker")
    expect(dialog.locator(".picker-path")).to_have_text(str(lid_rack.parent))
    dialog.get_by_role("button", name="Lid rack").click()
    expect(dialog.locator(".picker-path")).to_have_text(str(lid_rack))
    dialog.get_by_role("button", name="Choose this folder").click()
    expect(dialog).to_have_count(0)
    expect(page.locator("[data-chosen-folder]")).to_have_text(str(lid_rack))  # ADD-40: continues at once
    expect(page.get_by_label("Title")).to_have_value("Lid rack")


def test_refusal_is_shown(page, live_stand, tmp_path):
    """ADD-46, AC-ADD-14."""
    url, library = live_stand
    page.goto(url + "/models/import-folder")
    page.get_by_label("Folder or ZIP archive").fill(str(library))
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_role("alert")).to_contain_text("inside the library")


def test_choosing_continues_at_once(page, live_shelf_and_downloads):
    """AC-ADD-10, ADD-40, DLG-31: also when another folder is chosen afterwards."""
    url, library, source = live_shelf_and_downloads
    dialog = open_folder(page, url)
    shot(page, "first")
    dialog.get_by_label("Folder or ZIP archive").fill(str(source / "Kitchen"))
    dialog.get_by_role("button", name="Choose ...").click()
    picker = page.locator("dialog.picker")
    picker.get_by_role("button", name="Pot").click()
    expect(picker.locator(".picker-path")).to_have_text(str(source / "Kitchen/Pot"))
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_label("Title")).to_have_value("Pot")
    dialog.get_by_label("Title").fill("My pot")
    dialog.get_by_role("button", name="Choose another ...").click()
    up = picker.get_by_role("button", name="Up", exact=True)  # SET-11: an icon
    expect(up.locator("svg")).to_be_visible()
    expect(up).to_have_text("")
    up.click()
    picker.get_by_role("button", name="Lid rack").click()
    expect(picker.locator(".picker-path")).to_have_text(str(source / "Kitchen/Lid rack"))
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_label("Title")).to_have_value("Lid rack")
    expect(dialog.get_by_label("Category", exact=True)).to_have_value("Kitchen")
    expect(dialog.locator(".import-files")).to_be_hidden()
    shot(page, "one-model")
    dialog.get_by_text("2 files").click()
    expect(dialog.locator(".import-files")).to_be_visible()
    page.keyboard.press(CONFIRM)
    page.wait_for_url(re.compile("/models/[0-9a-f-]+$"))
    expect(page.locator("h1")).to_have_text("Lid rack")
    assert (library / "Kitchen/Lid rack/notes.txt").is_file()


def test_the_hint_follows(page, live_shelf_and_downloads):
    """AC-ADD-11 in "Add folder"."""
    url, library, source = live_shelf_and_downloads
    make_model(library, "Kitchen/Lid rack")
    dialog = open_folder(page, url)
    type_path(dialog, source / "Kitchen/Lid rack")
    hint = dialog.locator("[data-name-hint]")
    expect(hint).to_have_text("The folder will be called “Lid rack (2)”, because “Lid rack” already exists.")
    shot(page, "name-taken")
    dialog.get_by_label("Title").fill("Lid holder")
    expect(hint).to_be_empty()
    dialog.get_by_label("Title").fill("Lid rack")
    expect(hint).to_contain_text("Lid rack (2)")
    dialog.get_by_label("Category", exact=True).fill("Home")
    expect(hint).to_be_empty()


def test_an_unclear_folder(page, live_shelf_and_downloads):
    """AC-ADD-17, DLG-24."""
    url, library, source = live_shelf_and_downloads
    dialog = open_folder(page, url)
    type_path(dialog, source / "Box")
    question = dialog.get_by_role("group", name="What is this folder?")
    expect(question).to_be_visible()
    expect(dialog.locator("[data-name-hint]")).to_be_empty()
    names = question.locator("strong").all_inner_texts()
    assert names == ["None of this is final.", "One model", "Several unrelated models", "A group of related models"]
    hint = dialog.locator(".import-hint")
    lines = "e => { const r = document.createRange(); r.selectNodeContents(e);" \
            " return new Set([...r.getClientRects()].map(b => Math.round(b.bottom))).size; }"
    assert hint.evaluate(lines) == 1  # DLG-39
    expect(dialog.get_by_text("Proposed from")).to_have_count(0)
    shot(page, "unclear")
    dialog.get_by_label("Title", exact=True).fill("Crate")
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_role("alert").first).to_contain_text("Please choose what the folder is.")
    expect(dialog.get_by_label("Title", exact=True)).to_have_value("Crate")
    dialog.get_by_role("radio", name="Several unrelated models").check()
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    assert (library / "Crate/Lid/lid.stl").is_file()


def test_a_list(page, live_shelf_and_downloads):
    """AC-ADD-20."""
    url, _, source = live_shelf_and_downloads
    dialog = open_folder(page, url)
    type_path(dialog, source)
    expect(page.get_by_role("heading", name="folders found")).to_be_visible()
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(re.compile(r"/models/import-folder\?path="))


def test_add_folder_dialog_from_a_group(page, live_shelf_and_downloads):
    """AC-ADD-16: also by way of "Add model"."""
    url, library, source = live_shelf_and_downloads
    page.goto(f"{url}/groups/{SHELF}")
    page.get_by_role("link", name="Add model to this group").click()
    page.get_by_role("link", name="A new model").click()
    page.get_by_role("dialog", name="Add model").get_by_role("link", name="Add folder").click()
    dialog = page.get_by_role("dialog", name="Add folder")
    expect(dialog.locator("[data-fixed-group]")).to_have_text("Shelf (Home)")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{url}/groups/{SHELF}")
    page.get_by_role("link", name="Add model to this group").click()
    page.get_by_role("link", name="A new model").click()
    page.get_by_role("dialog", name="Add model").get_by_role("link", name="Add folder").click()
    type_path(dialog, source / "Kitchen/Pot")
    expect(dialog.get_by_label("Title")).to_have_value("Pot")
    expect(dialog.get_by_label("Category", exact=True)).to_have_count(0)
    shot(page, "group")
    page.keyboard.press(CONFIRM)
    page.wait_for_url(re.compile("/models/[0-9a-f-]+$"))
    assert (library / "Home/Shelf/Pot/pot.stl").is_file()


def test_a_refused_path_on_the_page(page, live_shelf_and_downloads):
    """AC-ADD-14."""
    url, _, source = live_shelf_and_downloads
    dialog = open_folder(page, url)
    type_path(dialog, source / "missing")
    expect(dialog.get_by_role("alert").first).to_be_visible()
    expect(dialog.get_by_label("Folder or ZIP archive")).to_have_value(str(source / "missing"))
    shot(page, "refused")


def test_add_folder_as_a_page(page, live_shelf_and_downloads):
    """DLG-12."""
    url, _, source = live_shelf_and_downloads
    page.goto(f"{url}/models/import-folder")
    page.get_by_label("Folder or ZIP archive").fill(str(source / "Kitchen/Pot"))
    page.keyboard.press(CONFIRM)
    page.get_by_label("Title").fill("Stew pot")
    page.keyboard.press(CONFIRM)
    page.wait_for_url(re.compile("/models/[0-9a-f-]+$"))


def test_the_folder_itself(page, live_unclear):
    """AC-ADD-17."""
    base, library, source = live_unclear
    open_import(page, base, source / "Box")
    expect(page.get_by_role("group", name="What is this folder?")).to_be_visible()
    shot(page, "chosen")
    page.get_by_role("button", name="Add folder").click()
    expect(page.get_by_role("alert")).to_contain_text("Please choose what the folder is.")
    page.get_by_label("Category", exact=True).fill("Home")
    page.get_by_role("radio", name="Several unrelated models").check()
    page.get_by_role("button", name="Add folder").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    assert models(library) == ["Home/Box/Lid", "Home/Box/box"]


def test_import_droid7_as_group(page, live_collection):
    """CLN-18, CLN-10, ADD-24."""
    url, library, source = live_collection
    open_from_menu(page, url, source / "Toys & Gaming" / "Miniatures" / "Droid7")
    page.get_by_role("radio", name="A group of related models").check()  # CLN-18
    expect(page.get_by_text("3 members: Core, Fitted Torso, Gear Set")).to_be_visible()
    page.get_by_role("button", name="Add folder").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    expect(page.get_by_role("status")).to_contain_text("1 group was imported: Droid7 (3 members)")
    group = library / "Toys & Gaming" / "Miniatures" / "Droid7"
    assert json.loads((group / "3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Droid7"
    assert (group / "droid7.3mf").exists()


# --- several folders (ADD-21, CLN-14, GRP-28) ---------------------------------------------------------------

def test_bulk_import(page, live_downloads):
    url, library, source = live_downloads
    page.goto(f"{url}/")
    page.get_by_text("Add", exact=True).click()  # OVR-17 menu
    page.get_by_role("link", name="Add folder").click()
    page.get_by_label("Folder or ZIP archive").fill(str(source))
    page.get_by_role("button", name="Continue").click()  # ADD-48: the list, as there are no files directly in it
    expect(page.get_by_role("heading", name="3 folders found")).to_be_visible()
    page.get_by_label("Import hook").uncheck()  # ADD-21
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()  # polled (ADD-28)
    expect(page.get_by_role("status")).to_contain_text("2 models were imported")
    expect(page.get_by_role("status")).to_contain_text("1 folder was not selected")
    data = json.loads((library / "Home" / "Kitchen" / "Lid rack" / "3dbutler.json").read_text(encoding="utf-8"))
    assert data["keywords"] == ["auto-adopted"]
    assert not (library / "hook").exists()
    page.get_by_role("link", name="To the overview").click()
    expect(page.locator(".model-card")).to_have_count(2)


def test_bulk_import_with_the_keys(page, live_downloads):
    """AC-DLG-13."""
    url, library, source = live_downloads
    page.goto(f"{url}/models/import-folder?path={source}")
    expect(page.get_by_role("button", name="Import selected folders")).to_be_visible()
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    assert (library / "Home" / "Kitchen" / "Lid rack" / SIDECAR).is_file()


def test_import_a_list_piece_by_piece(page, live_unclear):
    """AC-ADD-21 (CLN-14)."""
    base, library, source = live_unclear
    open_import(page, base, source)
    expect(page.get_by_role("heading", name="4 folders found")).to_be_visible()
    expect(page.get_by_text("Models can be split or combined later")).to_have_count(1)
    expect(page.get_by_text("cat, dog")).to_be_hidden()
    page.get_by_label("What Bundle becomes").select_option("Several unrelated models")
    expect(page.get_by_text("cat, dog")).to_be_visible()  # without loading the page again
    page.get_by_label("Import Lamp").uncheck()
    shot(page, "list")
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    expect(page.get_by_role("heading", name="2 folders left")).to_be_visible()
    assert models(library) == ["Bundle/cat", "Bundle/dog", "Dragon"]
    expect(page.get_by_label("Import Lamp")).not_to_be_checked()
    shot(page, "left")
    page.get_by_label("What Box becomes").select_option("Do not import")
    page.get_by_label("Import Lamp").check()
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_text("1 model was imported")).to_be_visible()
    expect(page.get_by_role("button", name="Import selected folders")).to_have_count(0)
    assert models(library) == ["Bundle/cat", "Bundle/dog", "Dragon", "Lamp"]


def test_details_are_taken_over(page, live_unclear):
    """AC-ADD-26, Q-350, Q-351."""
    base, _, source = live_unclear
    make_model(source, "Clamp", title="Table clamp", creator_name="Ann", keywords=["tool"])
    make_model(source, "Elf/STL", creator_name="Ann", license="CC0")
    make_model(source, "Elf/3MF", creator_name="Bob")
    open_import(page, base, source)
    expect(page.get_by_text("Brings 3D Butler details along")).to_have_count(2)
    expect(page.get_by_text("Not taken over: the creator")).to_be_visible()
    shot(page, "details")
    page.get_by_label("Import Box").uncheck()
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_text("2 with their details")).to_be_visible()
    expect(page.get_by_text("Details that were not taken over:")).to_be_visible()
    shot(page, "details-result")
    page.goto(base)
    page.get_by_role("link", name="Table clamp").first.click()
    expect(page.get_by_text("Ann").first).to_be_visible()


def test_import_shelf_as_one_group(page, live_collection):
    """AC-ADD-22 (GRP-28)."""
    url, library, source = live_collection
    open_from_menu(page, url, source / "Home" / "Slatwall" / "Shelf")
    expect(page.get_by_role("heading", name="2 folders found")).to_be_visible()
    page.get_by_text("Options", exact=True).click()  # GRP-28
    page.get_by_label("Import as one group named “Shelf”").check()
    page.get_by_role("button", name="Update list").click()
    expect(page.get_by_label("Title")).to_have_value("Shelf")
    expect(page.get_by_label("Category", exact=True)).to_have_value("Home / Slatwall")  # DEP-06
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_role("status")).to_contain_text("1 group was imported: Shelf (2 members)")
    group = library / "Home" / "Slatwall" / "Shelf"
    assert sorted(p.name for p in group.iterdir() if p.is_dir()) == ["4mm Hooks Spacer", "Cloud"]


def test_options_of_the_list(page, live_pets):
    """DEP-11, ADD-24."""
    base, _, source = live_pets
    page.goto(f"{base}/models/import-folder?path={source}")
    expect(page.get_by_label("Import as one group")).to_be_hidden()
    shot(page, "import")
    page.get_by_text("Options", exact=True).click()
    page.get_by_label("Category", exact=True).fill("Home")
    page.get_by_role("button", name="Update list").click()
    expect(page.get_by_label("Category", exact=True)).to_be_visible()  # in use: open
    page.get_by_label("Import Lamp").uncheck()
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    overview = page.get_by_role("link", name="To the overview")
    expect(overview).to_have_count(1)
    expect(page.get_by_role("link", name="Import another folder")).to_have_count(0)
    assert overview.bounding_box()["y"] > page.locator(".bulk-list").bounding_box()["y"]
    shot(page, "imported")
    name = page.locator("#bulk-status code").first
    assert name.evaluate("e => getComputedStyle(e).fontSize === getComputedStyle(e.parentElement).fontSize")


def test_quit_on_a_page_opened_before_an_import(page, live, tmp_path, monkeypatch):
    """AC-ADD-30: also on a page that was opened before the import."""
    source = tmp_path / "Downloads"
    for name in ("Hook", "Pot"):
        (source / name).mkdir(parents=True)
        (source / name / "model.stl").write_bytes(STL_BYTES)
    go_on, original = threading.Event(), importer.shutil.copyfileobj

    def copy(*args, **kwargs):
        go_on.wait(20)
        original(*args, **kwargs)

    monkeypatch.setattr(importer.shutil, "copyfileobj", copy)
    page.goto(live)
    other = page.context.new_page()
    other.goto(f"{live}/models/import-folder?path={source}")
    other.get_by_role("button", name="Import selected folders").click()
    expect(other.get_by_text("Importing:")).to_be_visible()

    page.get_by_role("button", name="Quit 3D Butler").click()
    box = page.get_by_role("dialog")
    expect(box).to_contain_text("An import is running. Quit anyway?")
    box.get_by_role("button", name="Cancel").click()
    go_on.set()
    expect(other.get_by_role("heading", name="Import finished")).to_be_visible()
    page.get_by_role("button", name="Quit 3D Butler").click()
    expect(page.get_by_role("dialog")).to_contain_text("Quit 3D Butler?")
