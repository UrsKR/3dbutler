"""Groups in a real browser (specs/areas/groups.md)."""

import re

import pytest
from browser import shot
from conftest import make_group, make_model, put, snapshot
from meshes import binary_stl
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

GROUP = "9a1e0c6e-0000-4000-8000-0000000005e1"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000018f1"
HOOK = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b18f1"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e54"
LOOSE = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e57"
DEEP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e58"
LONG = [f"{name} with a rather long name" for name in ("Household", "Kitchen", "Drawers", "Dividers", "Cutlery", "Forks")]
KIT = "9a1e0c6e-0000-4000-8000-000000000b01"


@pytest.fixture
def live_shelf(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Slatwall/Shelf", id=GROUP)
    cloud = make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=(), creator_name="Maker")
    binary_stl(cloud / "cloud.stl")
    big = make_model(library, "Home/Slatwall/Shelf/Big", files=())
    binary_stl(big / "big.stl", size=30)
    return serve(library)


@pytest.fixture
def live_slatwall(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Slatwall/Hook", id=HOOK)
    make_group(library, "Home/Slatwall/Shelf", id=G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Shelf/Peg", keywords=["gift"])
    make_model(library, "Loose")
    make_model(library, "Garden/Hose clip")
    return serve(library), library


@pytest.fixture
def live_trail(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Slatwall/Shelf", id=SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Hook", id=HOOK, keywords=["wall", "metal"], files=("a.stl", "b.stl"))
    make_model(library, "Loose", id=LOOSE)
    make_model(library, "/".join([*LONG, "Fork tray"]), id=DEEP)
    return serve(library), library


@pytest.fixture
def live_group(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Slatwall/Shelf", id=GROUP)
    cloud = make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=(), creator_name="Maker")
    binary_stl(cloud / "cloud.stl")
    big = make_model(library, "Home/Slatwall/Shelf/Big", files=())
    binary_stl(big / "big.stl", size=30)
    return serve(library), library


@pytest.fixture
def live_kit(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kit/Clip", files=("c1.stl", "c2.stl"),
               file_info={"c1.stl": {"part_name": "arm"}, "c2.stl": {"part_name": "foot"}})
    kit = make_group(library, "Home/Kit", id=KIT, file_info={"x1.stl": {"part_name": "frame"}})
    put(kit, "x1.stl")
    return serve(library), kit


@pytest.fixture
def live_samples(tmp_path, serve):
    library = tmp_path / "library"
    group = make_group(library, "Printing/Filament/Samples", id=GROUP)
    (group / "FilamentTester.scad").write_text("cube(10);", encoding="utf-8")
    make_model(library, "Printing/Filament/Samples/Box", files=("box.stl",))
    make_model(library, "Printing/Filament/Samples/Sample Tiles", files=("card.stl",))
    return serve(library), library, group


@pytest.fixture
def live_own_files(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["gift", "wall"],
               description="Two hooks.\nPrint both.")
    make_model(library, "Home/Shelf/Cloud", keywords=["gift"])
    make_group(library, "Home/Shelf", id=SHELF)
    for name in ("screw.stl", "bolt.stl"):
        (library / "Home/Shelf" / name).write_bytes(b"solid x\nendsolid x\n")
    return serve(library), library


def edit_files(page, address, title):
    page.goto(address)
    page.get_by_role("link", name="Edit files", exact=True).click()
    dialog = page.get_by_role("dialog", name=f"Edit files of {title}")
    expect(dialog).to_be_visible()
    return dialog


# --- showing groups (GRP-04, GRP-13, GRP-15) ----------------------------------------------------------------

def test_group_card_thumbnail_and_pages(page, live_shelf):
    """AC-GRP-01, AC-PRV-16 (rendered from the first member's STL), AC-GRP-04, GRP-15."""
    page.goto(live_shelf)
    card = page.locator(f'[data-model-id="{GROUP}"]')
    expect(card).to_contain_text("Group · 2 members")
    expect(page.locator(".model-card")).to_have_count(1)
    expect(card.locator("img")).to_have_attribute("src", re.compile(rf"/thumbnails/{GROUP}/[0-9a-f]{{32}}\.png$"),
                                                  timeout=15000)
    card.get_by_role("link", name="Shelf").click()
    expect(page.get_by_role("heading", name="Shelf", level=1)).to_be_visible()
    expect(page.locator(".viewer")).to_have_attribute("data-state", "ready", timeout=15000)
    expect(page.locator(".viewer .dimensions")).to_contain_text("30")  # Big/big.stl, the first member file
    page.get_by_role("link", name="Preview cloud.stl").click()
    expect(page.locator(".viewer .dimensions")).to_contain_text("20", timeout=15000)
    page.get_by_role("link", name="Cloud", exact=True).click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_be_visible()
    expect(page.get_by_role("link", name="Change group")).to_have_count(1)  # MEM-03; MEM-08
    page.get_by_role("link", name="Shelf").click()
    expect(page).to_have_url(f"{live_shelf}/groups/{GROUP}")


def test_category_and_keywords_of_a_group(page, live_slatwall):
    """AC-CAT-14 (DEP-16, GRP-17), AC-GRP-05 (GRP-13, INE-21)."""
    url, library = live_slatwall
    page.goto(f"{url}/groups/{G_SHELF}")
    expect(page.get_by_role("link", name="Add to a group")).to_have_count(0)
    keywords = page.locator(".model-keywords .group-keywords")
    expect(keywords).to_have_attribute(
        "title", "Keywords of a group come from its members; edit them on the members' pages.")
    expect(keywords.locator(".chip")).to_have_text(["wall", "gift"])
    expect(page.locator(".model-keywords .category-path")).to_have_text("Home / Slatwall")
    pen = page.get_by_role("button", name="Change category of Shelf")
    pen.click()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(pen).to_be_focused()
    pen.click()
    page.get_by_role("combobox", name="Path").fill("Workshop")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link").first).to_have_text("Workshop")
    assert (library / "Workshop" / "Shelf" / "Cloud").is_dir()


@pytest.mark.parametrize("view", ["grid", "list"])
def test_the_group_mark_leads_to_the_group(page, live_trail, view):
    """GRP-04."""
    url, _ = live_trail
    page.goto(f"{url}/?view={view}")
    shot(page, f"group-mark-{view}")
    page.get_by_text("Group · 1 member").click()
    expect(page).to_have_url(f"{url}/groups/{SHELF}")


def test_the_group_chip_is_as_wide_as_its_text(page, live_shelf):
    """AC-DLG-18."""
    page.goto(live_shelf)
    chip = page.locator(".model-card .group-mark")
    text, room = chip.evaluate("""n => {
        const range = document.createRange(); range.selectNodeContents(n);
        const style = getComputedStyle(n), edges = ["paddingLeft", "paddingRight", "borderLeftWidth", "borderRightWidth"];
        const around = edges.reduce((sum, edge) => sum + parseFloat(style[edge]), 0);
        return [range.getBoundingClientRect().width, n.getBoundingClientRect().width - around]; }""")
    assert abs(room - text) < 2


# --- forming and changing groups (MEM-01 to MEM-08) ---------------------------------------------------------

def test_grouping_page(page, live_slatwall):
    """AC-GRP-19 (MEM-08)."""
    url, _ = live_slatwall
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("link", name="Add to a group").click()
    expect(page.get_by_role("heading", name="Group Hook", level=1)).to_be_visible()
    expect(page.get_by_role("radio")).to_have_count(2)


def test_move_targets_and_new_model_in_group(page, live_group, tmp_path):
    url, library = live_group
    hook = make_model(library, "Home/Slatwall/Hook", files=())
    binary_stl(hook / "hook.stl")
    lid = make_model(library, "Home/Kitchen/Lid rack", files=())
    binary_stl(lid / "lid.stl")
    page.goto(url)
    page.get_by_role("button", name=re.compile("Rescan")).click()

    page.get_by_text("Lid rack").first.click()
    page.get_by_role("link", name="Add to a group").click()  # MEM-08
    page.get_by_label("Title of the new group").fill("Kitchen helpers")  # selects "Create new group and move into it"
    expect(page.get_by_role("radio", name="Create new group and move into it")).to_be_checked()
    page.get_by_role("button", name="Move").click()
    expect(page.get_by_role("heading", name="Kitchen helpers", level=1)).to_be_visible()
    assert (library / "Home/Kitchen/Kitchen helpers/Lid rack/lid.stl").is_file()

    page.goto(url)
    page.get_by_text("Hook", exact=True).click()
    page.get_by_role("link", name="Add to a group").click()
    page.get_by_label("Group", exact=True).select_option(label="Shelf (Home / Slatwall)")
    expect(page.get_by_role("radio", name="Move into existing group")).to_be_checked()
    page.get_by_role("button", name="Move").click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_be_visible()
    assert (library / "Home/Slatwall/Shelf/Hook/hook.stl").is_file()

    page.goto(f"{url}/groups/{GROUP}")
    page.get_by_role("link", name="Add model to this group").click()
    page.get_by_role("link", name="A new model").click()
    dialog = page.get_by_role("dialog", name="Add model")  # DLG-20
    expect(dialog.locator("[data-fixed-group]")).to_contain_text("Shelf")
    expect(dialog.get_by_label("Category", exact=True)).to_have_count(0)  # DLG-23
    dialog.get_by_label("Title").fill("Bin")
    stl = tmp_path / "bin.stl"
    binary_stl(stl)
    dialog.get_by_label("Files").set_input_files(str(stl))
    dialog.get_by_role("button", name="Add model").click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_be_visible()
    assert (library / "Home/Slatwall/Shelf/Bin/bin.stl").is_file()


# --- a model of the library (MEM-09 to MEM-16) --------------------------------------------------------------

def open_add(page, address):
    page.goto(address)
    page.get_by_role("link", name="Add model to this group").click()
    dialog = page.locator("dialog.page-dialog")
    expect(dialog.get_by_role("heading", name="Add model to “Shelf”")).to_be_visible()
    return dialog


def from_library(page, address):
    dialog = open_add(page, address)
    dialog.get_by_role("link", name="A model from the library").click()
    expect(dialog.get_by_role("searchbox")).to_be_focused()
    return dialog


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_choose_a_model_of_the_library(page, live_slatwall, scheme):
    """AC-GRP-28, AC-GRP-29, AC-GRP-30, AC-GRP-32 (MEM-09, MEM-11 to MEM-14)."""
    page.emulate_media(color_scheme=scheme)
    url, library = live_slatwall
    dialog = open_add(page, f"{url}/groups/{G_SHELF}")
    shot(page, f"add-choice-{scheme}")
    page.keyboard.press("Enter")  # the first choice has the focus
    add = dialog.get_by_role("button", name="Add to group")
    expect(dialog.get_by_role("radio")).to_have_count(3)
    expect(add).to_be_disabled()
    dialog.get_by_text("Hook", exact=True).click()
    expect(add).to_be_enabled()
    shot(page, f"add-library-{scheme}")
    dialog.get_by_role("searchbox").fill("garden")
    expect(dialog.get_by_role("radio")).to_have_count(1)
    expect(dialog.get_by_role("radio", name="Hose clip")).not_to_be_checked()
    expect(add).to_be_disabled()
    dialog.get_by_role("searchbox").fill("zzz")
    expect(dialog.get_by_text("No models match.")).to_be_visible()
    dialog.get_by_role("searchbox").fill("ho")
    dialog.get_by_role("radio", name="Hook").check()
    dialog.get_by_role("searchbox").fill("hook")
    expect(dialog.get_by_role("radio")).to_have_count(1)
    expect(dialog.get_by_role("radio", name="Hook")).to_be_checked()  # it still matches
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator(".member", has_text="Hook")).to_be_visible()
    expect(page).to_have_url(f"{url}/groups/{G_SHELF}")
    expect(dialog).to_have_count(0)
    assert (library / "Home/Slatwall/Shelf/Hook/model.stl").is_file()


def test_enter_in_the_search_keeps_the_choice(page, live_slatwall):
    """MEM-12: Enter does no more than typing."""
    dialog = from_library(page, f"{live_slatwall[0]}/groups/{G_SHELF}")
    dialog.get_by_role("radio", name="Loose").check()
    dialog.get_by_role("searchbox").press("Enter")
    page.wait_for_timeout(300)
    expect(dialog.get_by_role("radio", name="Loose")).to_be_checked()
    expect(dialog.get_by_role("radio")).to_have_count(3)


def test_a_refusal_stays_in_the_dialog(page, live_slatwall):
    """AC-GRP-31 (MEM-13)."""
    url, library = live_slatwall
    put(library, "Home/Slatwall/Shelf/hook/note.txt")
    dialog = from_library(page, f"{url}/groups/{G_SHELF}")
    dialog.get_by_role("radio", name="Hook").check()
    dialog.get_by_role("button", name="Add to group").click()
    expect(dialog.get_by_role("alert")).to_contain_text("already exists. Nothing was moved.")
    expect(dialog.get_by_role("radio", name="Hook")).to_be_checked()
    expect(dialog.get_by_role("button", name="Add to group")).to_be_enabled()
    assert (library / "Home/Slatwall/Hook/model.stl").is_file()


def test_back_and_escape(page, live_slatwall):
    """AC-GRP-35 (MEM-16)."""
    url, library = live_slatwall
    before = snapshot(library)
    dialog = from_library(page, f"{url}/groups/{G_SHELF}")
    dialog.get_by_role("link", name="Back").click()
    dialog.get_by_role("link", name="A new model").click()
    expect(dialog.get_by_role("heading", name="Add model", exact=True)).to_be_visible()
    shot(page, "add-new")
    dialog.get_by_role("link", name="Add folder").click()
    expect(dialog.get_by_role("heading", name="Add folder / archive", exact=True)).to_be_visible()
    dialog.get_by_role("link", name="Back").click()
    expect(dialog.get_by_role("link", name="A model from the library")).to_be_visible()
    dialog.get_by_role("link", name="A model from the library").click()
    expect(dialog.get_by_role("searchbox")).to_be_focused()
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{url}/groups/{G_SHELF}")
    assert snapshot(library) == before


def test_missing_thumbnails_are_made_in_the_list(page, tmp_path, serve):
    """MEM-11, PRV-04."""
    library = tmp_path / "library"
    make_group(library, "Shelf", id=G_SHELF)
    make_model(library, "Shelf/Peg")
    binary_stl(make_model(library, "Cube", files=()) / "cube.stl")
    dialog = from_library(page, f"{serve(library)}/groups/{G_SHELF}")
    expect(dialog.locator("img.thumbnail")).to_have_attribute("src", re.compile(r"^/thumbnails/.*\.png"), timeout=15000)


def test_the_list_as_a_page(page, live_slatwall):
    """DLG-12."""
    url, library = live_slatwall
    page.goto(f"{url}/groups/{G_SHELF}/add/library")
    page.get_by_role("searchbox").fill("loose")
    expect(page.get_by_role("radio")).to_have_count(1)
    page.get_by_role("radio", name="Loose").check()
    page.get_by_role("button", name="Add to group").click()
    expect(page.locator(".member", has_text="Loose")).to_be_visible()
    assert (library / "Home/Slatwall/Shelf/Loose/model.stl").is_file()


# --- own files (GRP-16, GRP-32 to GRP-36) -------------------------------------------------------------------

def test_edit_rename_thumbnail_and_delete(page, live_group):
    url, library = live_group
    page.goto(f"{url}/groups/{GROUP}")
    page.get_by_role("button", name="Edit description of Shelf").focus()
    page.keyboard.press("Enter")
    page.locator(".field-panel textarea").fill("Hooks and a cloud.")
    page.locator(".field-panel").get_by_role("button", name="Save").click()
    expect(page.locator(".field-panel")).to_have_count(0)
    page.get_by_role("button", name="Rename Shelf").click()
    page.locator(".field-panel input").fill("Slatwall Shelf")
    page.keyboard.press("Enter")
    expect(page.locator(".rename-table")).to_contain_text("Folder Slatwall Shelf")  # AC-GRP-11: preview first
    page.get_by_role("button", name="Rename and save").click()
    expect(page.get_by_role("heading", name="Slatwall Shelf", level=1)).to_be_visible()
    expect(page.locator(".description")).to_have_text("Hooks and a cloud.")
    assert (library / "Home/Slatwall/Slatwall Shelf/Cloud/cloud.stl").is_file()

    page.get_by_role("link", name="Preview cloud.stl").click()
    expect(page.locator(".viewer")).to_have_attribute("data-name", "Cloud/cloud.stl")
    page.get_by_role("button", name="Use Cloud/cloud.stl as thumbnail").click()
    expect(page.get_by_role("button", name=re.compile("Choose the thumbnail automatically"))).to_be_visible()
    page.goto(url)
    expect(page.locator(f'[data-model-id="{GROUP}"] img')).to_have_attribute(
        "src", re.compile(rf"/thumbnails/{GROUP}/[0-9a-f]{{32}}\.png$"), timeout=15000)

    page.goto(f"{url}/groups/{GROUP}")
    page.get_by_role("link", name="Delete group").click()
    expect(page.get_by_text("2 members, 2 files of the group and its members")).to_be_visible()
    page.get_by_role("button", name="Delete group, members and files").click()
    expect(page.get_by_role("status")).to_contain_text("was deleted with its files")
    assert not (library / "Home").exists()  # TRS-02, LIB-19


def test_tidy_name_of_an_own_file_asks_first(page, live_kit):
    """AC-GRP-27: only the group's own file has the action; then it becomes a member named after its part (Q-411)."""
    url, kit = live_kit
    page.goto(f"{url}/groups/{KIT}")
    button = page.get_by_role("button", name="Tidy name of")
    expect(button).to_have_count(1)
    button.click()
    box = page.get_by_role("dialog")
    expect(box).to_contain_text("Rename x1.stl to Kit - frame.stl?")
    box.get_by_role("button", name="Cancel").click()
    assert (kit / "x1.stl").is_file()
    button.click()
    box.get_by_role("button", name="Rename").click()
    expect(page.get_by_role("cell", name="Kit - frame.stl", exact=True)).to_be_visible()
    assert (kit / "Kit - frame.stl").is_file()

    page.get_by_role("link", name="Edit files").first.click()
    page.get_by_role("link", name="Move own model files into member folders").click()
    expect(page.locator(".move-plan")).to_contain_text("frame")
    page.get_by_role("button", name="Move files").click()
    expect(page.get_by_role("heading", name="Members · 2")).to_be_visible()
    assert (kit / "frame" / "Kit - frame.stl").is_file()


def test_moving_own_files_asks_first(page, live_samples):
    url, library, group = live_samples
    page.goto(f"{url}/groups/{GROUP}/edit")
    link = page.get_by_role("link", name="Move own model files into member folders")
    before = snapshot(library)

    link.click()  # AC-GRP-24: cancelling changes nothing
    dialog = page.get_by_role("dialog", name="Move own model files into member folders")
    expect(dialog.get_by_role("row", name="FilamentTester FilamentTester.scad")).to_be_visible()
    dialog.get_by_role("link", name="Cancel").click()
    expect(dialog).to_have_count(0)
    assert snapshot(library) == before

    link.click()  # AC-GRP-22
    dialog.get_by_role("button", name="Move files").click()
    expect(page).to_have_url(f"{url}/groups/{GROUP}")
    expect(page.get_by_role("link", name="FilamentTester", exact=True)).to_be_visible()
    assert (group / "FilamentTester" / "FilamentTester.scad").is_file()


def test_moving_into_member_folders(page, live_own_files):
    """AC-DET-23: one dialog all the time."""
    url, library = live_own_files
    edit = edit_files(page, f"{url}/groups/{SHELF}", "Shelf")
    shot(page, "group-files")
    for leave in (lambda d: d.get_by_role("link", name="Cancel").click(), lambda d: page.keyboard.press("Escape")):
        edit.get_by_role("link", name="Move own model files into member folders").click()
        move = page.get_by_role("dialog", name="Move own model files into member folders")
        expect(move.get_by_role("cell", name="screw.stl")).to_be_visible()
        expect(page.locator("dialog[open]")).to_have_count(1)
        expect(move.get_by_role("link", name="Cancel")).to_be_focused()
        shot(page, "move")
        leave(move)
        expect(edit.get_by_label("Part name for screw.stl")).to_be_visible()
    assert (library / "Home/Shelf/screw.stl").is_file()
    edit.get_by_role("link", name="Move own model files into member folders").click()
    move.get_by_role("button", name="Move files").click()
    expect(page.locator("dialog")).to_have_count(0)
    expect(page.get_by_role("link", name="screw", exact=True)).to_be_visible()
    expect(page).to_have_url(f"{url}/groups/{SHELF}")
    assert (library / "Home/Shelf/bolt/bolt.stl").is_file()
