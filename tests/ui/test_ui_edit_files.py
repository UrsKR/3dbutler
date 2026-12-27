""""Edit files" in a real browser (specs/areas/details.md, INE-09, INE-17 to INE-19, INE-26, INE-27)."""

import json

import pytest
from browser import shot
from conftest import STL_BYTES, make_group, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e64"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e65"
CLIP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e66"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live_shelf(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], license="CC BY 4.0")
    make_model(library, "Home/Clip", id=CLIP, files=("Clip.stl", "notes.txt"))
    make_model(library, "Home/Shelf/Cloud", keywords=["wall"])
    make_group(library, "Home/Shelf", id=SHELF)
    (library / "Home/Shelf/screw.stl").write_bytes(b"solid x\nendsolid x\n")
    return serve(library), library


@pytest.fixture
def live_parts(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=ID, files=("a.stl", "b.stl"))
    return serve(library)


@pytest.fixture
def live_hooks(tmp_path, serve):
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


def add_files(page, dialog, *paths):
    with page.expect_file_chooser() as chooser:
        dialog.get_by_role("button", name="Add files").click()
    chooser.value.set_files([str(p) for p in paths])


# --- the dialog (INE-09, INE-17) ----------------------------------------------------------------------------

def test_edit_files(page, live_shelf):
    """INE-09."""
    url, library = live_shelf
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("link", name="Edit files", exact=True).click()
    expect(page.get_by_role("heading", name="Edit files of Hook")).to_be_visible()
    shot(page, "edit-files")
    page.get_by_label("Part name for left.stl").fill("L")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator("dialog")).to_have_count(0)  # saved
    info = json.loads((library / "Home/Hook/3dbutler.json").read_text(encoding="utf-8"))["file_info"]
    assert info == {"left.stl": {"part_name": "L"}}


def test_single_part(page, live_shelf):
    """INE-09: only files, so "Close" and Escape lead back."""
    url, _ = live_shelf
    page.goto(f"{url}/models/{CLIP}/edit")
    expect(page.get_by_role("button", name="Delete notes.txt")).to_be_visible()
    shot(page, "single")
    page.get_by_role("link", name="Close").click()
    expect(page).to_have_url(f"{url}/models/{CLIP}")
    page.goto(f"{url}/models/{CLIP}/edit")
    page.keyboard.press("Escape")
    expect(page).to_have_url(f"{url}/models/{CLIP}")


# --- part names (INE-09, INE-19) ----------------------------------------------------------------------------

def test_unsaved_changes_warning(page, live_parts):
    """DET-13 AC-DET-21: leaving with unsaved changes asks; dismissing keeps the page."""
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.type), d.dismiss()))
    page.goto(f"{live_parts}/models/{ID}/edit")
    page.get_by_label("Part name for a.stl").fill("arm")
    page.get_by_role("link", name="Cancel").click()
    expect(page.get_by_label("Part name for a.stl")).to_have_value("arm")
    assert dialogs == ["beforeunload"]


def test_no_warning_without_changes(page, live_parts):
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.type), d.dismiss()))
    page.goto(f"{live_parts}/models/{ID}/edit")
    page.get_by_role("link", name="Cancel").click()
    expect(page).to_have_url(f"{live_parts}/models/{ID}")
    assert dialogs == []


def test_typed_part_names(page, live_hooks):
    """AC-DET-26, INE-19."""
    url, library = live_hooks
    before = (library / "Home/Hook/3dbutler.json").read_bytes()
    page.on("dialog", lambda question: pytest.fail(f"asked by the browser: {question.type}"))
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    field = edit.get_by_label("Part name for left.stl")
    field.fill("arm")
    page.keyboard.press("Escape")
    expect(edit.locator(".form-status")).to_have_text("Part names were changed. Press Esc again to discard them.")
    shot(page, "changed")
    field.press_sequentially("s")
    expect(edit.locator(".form-status")).to_have_text("")
    edit.get_by_role("button", name="Delete right.stl").click()
    expect(edit.locator(".form-status")).to_have_text("Save or cancel your changes first.")
    expect(field).to_have_value("arms")
    field.press("Escape")
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    page.get_by_role("link", name="Edit files", exact=True).click()
    expect(field).to_have_value("")
    field.fill("x")
    edit.get_by_role("link", name="Cancel").click()
    expect(page.locator("dialog")).to_have_count(0)
    assert (library / "Home/Hook/3dbutler.json").read_bytes() == before


def test_a_part_name_used_twice(page, live_hooks):
    """The checks while typing work in the dialog; a refused saving keeps the names (INE-19)."""
    url, _ = live_hooks
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    edit.get_by_label("Part name for left.stl").fill("arm")
    edit.get_by_label("Part name for right.stl").fill("arm")
    expect(edit.get_by_label("Part name for right.stl")).to_have_attribute("aria-invalid", "true")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(edit.get_by_role("alert")).to_be_visible()
    page.keyboard.press("Escape")
    expect(edit.locator(".form-status")).to_contain_text("Press Esc again")
    edit.get_by_label("Part name for right.stl").fill("leg")
    expect(edit.get_by_label("Part name for left.stl")).not_to_have_attribute("aria-invalid", "true")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator("dialog")).to_have_count(0)
    expect(page.get_by_role("cell", name="leg", exact=True)).to_be_visible()


# --- adding, deleting, tidying (INE-17, INE-18, INE-26) -----------------------------------------------------

def test_adding_files(page, live_hooks, tmp_path):
    """AC-DET-24: the dialog stays; typed part names are saved first; adding the same file again adds a second one."""
    url, library = live_hooks
    new = tmp_path / "new" / "lid.stl"
    new.parent.mkdir()
    new.write_bytes(STL_BYTES)
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    edit.get_by_label("Part name for left.stl").fill("arm")
    edit.get_by_role("button", name="Add files").click()
    expect(edit.locator(".form-status")).to_have_text("Save or cancel your changes first.")
    edit.get_by_label("Part name for left.stl").fill("")
    add_files(page, edit, new)
    expect(edit.get_by_label("Part name for lid.stl")).to_be_visible()
    add_files(page, edit, new)
    expect(edit.get_by_label("Part name for lid (2).stl")).to_be_visible()
    shot(page, "added")
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    expect(page.locator("table.files")).to_contain_text("lid (2).stl")
    assert sorted(p.name for p in (library / "Home/Hook").glob("*.stl")) == ["left.stl", "lid (2).stl", "lid.stl", "right.stl"]


def test_adding_the_first_file(page, live_hooks, tmp_path):
    """AC-DET-24: a model without files."""
    url, library = live_hooks
    for name in ("left.stl", "right.stl"):
        (library / "Home/Hook" / name).unlink()
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    new = tmp_path / "lid.stl"
    new.write_bytes(STL_BYTES)
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    shot(page, "no-files")
    add_files(page, edit, new)
    expect(edit.get_by_role("cell", name="lid.stl", exact=True)).to_be_visible()
    shot(page, "single")


def test_deleting_a_file_asks_in_its_row(page, live_hooks):
    """AC-DET-25."""
    url, library = live_hooks
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    trash = edit.get_by_role("button", name="Delete left.stl")
    for leave in ("Enter", "Escape"):
        trash.click()
        expect(edit).to_contain_text("Delete left.stl for good? It cannot be restored.")
        expect(edit.get_by_role("row", name="Delete left.stl").get_by_role("button", name="Cancel")).to_be_focused()
        expect(page.locator("dialog")).to_have_count(1)
        shot(page, "delete-file")
        page.keyboard.press(leave)
        expect(trash).to_be_focused()
    assert (library / "Home/Hook/left.stl").is_file()
    trash.click()
    edit.get_by_role("button", name="Delete", exact=True).click()
    expect(edit.get_by_text("left.stl")).to_have_count(0)
    expect(edit.get_by_text("right.stl")).to_be_visible()
    assert not (library / "Home/Hook/left.stl").exists()
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    expect(page.get_by_role("row", name="left.stl")).to_have_count(0)


def test_tidying_leads_back(page, live_hooks):
    """INE-17."""
    url, library = live_hooks
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    edit.get_by_label("Part name for left.stl").fill("L")
    edit.get_by_label("Part name for right.stl").fill("R")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator("dialog")).to_have_count(0)
    page.get_by_role("link", name="Edit files", exact=True).click()
    edit.get_by_role("link", name="Tidy file names").click()
    tidy = page.get_by_role("dialog", name="Tidy file names of Hook")
    expect(tidy).to_contain_text("Hook - L.stl")
    page.keyboard.press("Escape")
    expect(edit).to_be_visible()
    edit.get_by_role("link", name="Tidy file names").click()
    tidy.get_by_role("button", name="Tidy file names").click()
    expect(page.locator("dialog")).to_have_count(0)
    assert (library / "Home/Hook/Hook - L.stl").is_file()


# --- long names and many files (INE-17, INE-27) -------------------------------------------------------------

def test_many_files_in_the_dialog(page, live_hooks):
    """INE-17: "Save" stays in view."""
    url, library = live_hooks
    for number in range(80):
        (library / f"Home/Hook/part {number:02}.stl").write_bytes(b"solid x\nendsolid x\n")
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    expect(edit.get_by_role("button", name="Save")).to_be_in_viewport(ratio=1)
    edit.get_by_label("Part name for right.stl").scroll_into_view_if_needed()
    expect(edit.get_by_role("button", name="Save")).to_be_in_viewport(ratio=1)
    edit.get_by_label("Part name for right.stl").fill("r")
    page.keyboard.press("Escape")
    expect(edit.locator(".form-status")).to_be_in_viewport(ratio=1)
    shot(page, "many")


def test_very_long_names(page, live_hooks):
    """AC-DET-27: nothing is outside the dialog, also in a small window."""
    url, library = live_hooks
    name = "x" * 196 + ".stl"
    (library / "Home/Hook" / name).write_bytes(STL_BYTES)
    record = library / "Home/Hook/3dbutler.json"
    data = json.loads(record.read_text(encoding="utf-8"))
    data["file_info"] = {name: {"part_name": "y" * 150}, "left.stl": {"part_name": "L"}, "right.stl": {"part_name": "R"}}
    record.write_text(json.dumps(data), encoding="utf-8")
    (library / "Home/Shelf" / name).write_bytes(STL_BYTES)
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()

    def inside(dialog):
        assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth")
        outer = dialog.bounding_box()
        for control in dialog.locator("button:visible, a:visible, input:visible").all():
            box = control.bounding_box()
            assert box["x"] >= outer["x"] and box["x"] + box["width"] <= outer["x"] + outer["width"]

    for width in (1280, 500):
        page.set_viewport_size({"width": width, "height": 720})
        edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
        inside(edit)
        edit.get_by_role("button", name=f"Delete {name}").click()
        expect(edit.get_by_role("button", name="Delete", exact=True)).to_be_in_viewport(ratio=1)
        expect(edit.get_by_role("row", name=f"Delete {name}").get_by_role("button", name="Cancel")).to_be_in_viewport(ratio=1)
        inside(edit)
        shot(page, f"long-{width}")
        page.keyboard.press("Escape")
        edit.get_by_role("link", name="Tidy file names").click()
        tidy = page.get_by_role("dialog", name="Tidy file names of Hook")
        expect(tidy).to_be_visible()
        inside(tidy)
        shot(page, f"long-tidy-{width}")
        edit = edit_files(page, f"{url}/groups/{SHELF}", "Shelf")
        inside(edit)
        edit.get_by_role("link", name="Move own model files into member folders").click()
        move = page.get_by_role("dialog", name="Move own model files into member folders")
        expect(move).to_be_visible()
        inside(move)
        shot(page, f"long-move-{width}")


# --- the grouping (APR-06) ----------------------------------------------------------------------------------

def test_grouping_dialog(page, live_hooks):
    """APR-06, for a look by hand."""
    url, _ = live_hooks
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("link", name="Add to a group").click()
    expect(page.get_by_role("dialog", name="Group Hook")).to_be_visible()
    shot(page, "grouping")
