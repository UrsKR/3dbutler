"""Editing the details in a real browser (specs/areas/details.md, DET-05, INE-06, INE-08)."""

import json

import pytest
from browser import shot
from conftest import make_group, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e54"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e55"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e56"
TRAY = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live_parts(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=ID, files=("a.stl", "b.stl"))
    return serve(library)


@pytest.fixture
def live_wall(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Slatwall/Shelf", id=SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Hook", id=HOOK, keywords=["wall", "metal"], files=("a.stl", "b.stl"), license="CC BY 4.0")
    return serve(library), library


def label(page, field, title="Hook"):
    return page.get_by_role("button", name=f"Edit {field} of {title}")


def panel(page, field, title="Hook"):
    return page.get_by_role("dialog", name=f"Edit {field} of {title}")


def stored(library, folder="Home/Slatwall/Hook", name="3dbutler.json"):
    return json.loads((library / folder / name).read_text(encoding="utf-8"))


@pytest.fixture
def live_own(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Desk Tray", id=TRAY, creator_name="Own creation")
    make_model(library, "Home/Hook", creator_name="Maker Max")
    make_model(library, "Home/Clip")
    return serve(library)


@pytest.fixture
def live_hook(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK)
    return lambda: serve(library), library


@pytest.fixture
def live_wall_files(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Slatwall/Shelf", id=SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Hook", id=HOOK, keywords=["wall", "metal"], files=("Hook.stl", "Hook.3mf"), license="CC BY 4.0")
    return serve(library), library


def rename(page, title="Hook"):
    return page.get_by_role("button", name=f"Rename {title}")


def rename_panel(page, title="Hook"):
    return page.get_by_role("dialog", name=f"Rename {title}")


def preview(page):
    return page.locator("dialog.page-dialog")


# --- the fields (DET-05, DET-05b) ---------------------------------------------------------------------------

def test_edit_and_save(page, live_parts):
    """DET-05: saving shows the values on the details page, without a warning."""
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.type), d.dismiss()))
    page.goto(f"{live_parts}/models/{ID}")
    for label, value in (("creator", "Maker Max"), ("source links", "https://example.org/x")):
        page.get_by_role("button", name=f"Edit {label} of").click()
        page.locator(".field-panel :is(input, textarea)").fill(value)
        page.locator(".field-panel").get_by_role("button", name="Save").click()
        expect(page.locator(".field-panel")).to_have_count(0)
    expect(page).to_have_url(f"{live_parts}/models/{ID}")
    expect(page.get_by_text("Maker Max")).to_be_visible()
    expect(page.get_by_role("link", name="https://example.org/x")).to_be_visible()
    assert dialogs == []


def test_wrong_source_link(page, live_wall):
    """AC-EDT-05."""
    url, library = live_wall
    page.goto(f"{url}/models/{HOOK}")
    label(page, "source links").click()
    field = panel(page, "source links").get_by_label("Source links")
    field.fill("https://example.org/x")
    field.press("Enter")
    field.press_sequentially("ftp://example.org/x")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(panel(page, "source links").get_by_role("status")).to_contain_text("ftp://example.org/x")
    shot(page, "wrong-link")
    expect(field).to_have_value("https://example.org/x\nftp://example.org/x")
    assert "source_urls" not in stored(library)
    field.fill("https://example.org/x")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.get_by_role("link", name="https://example.org/x")).to_be_visible()


def test_a_description(page, live_wall):
    """INE-12, AC-EDT-04: added, kept on a click outside, saved with line breaks."""
    url, library = live_wall
    page.goto(f"{url}/models/{HOOK}")
    hint = page.get_by_text("Add description")
    page.mouse.move(5, 5)
    expect(hint).to_be_hidden()
    page.locator("h1").hover()
    expect(hint).to_be_visible()
    shot(page, "add-description")
    hint.click()
    field = panel(page, "description").get_by_label("Description")
    expect(panel(page, "description").get_by_role("button", name="Save")).to_be_in_viewport(ratio=1)
    field.fill("Holds")
    field.press("Enter")
    field.press_sequentially("things.")
    shot(page, "description")
    page.locator(".details-main").click(position={"x": 400, "y": 5})
    page.get_by_role("button", name="Change category of Hook").click()
    expect(panel(page, "description").get_by_role("status")).to_have_text("Save or cancel your changes first.")
    expect(page.get_by_role("dialog")).to_have_count(1)
    expect(field).to_have_value("Holds\nthings.")
    questions = []
    page.once("dialog", lambda question: (questions.append(question.type), question.dismiss()))
    page.get_by_role("link", name="Overview").click()
    expect(field).to_be_visible()
    assert questions == ["beforeunload"]
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator(".description")).to_have_text("Holds\nthings.")
    expect(page.get_by_role("heading", name="Description")).to_be_visible()
    page.get_by_role("heading", name="Description").hover()
    expect(label(page, "description").locator("svg")).to_be_visible()
    shot(page, "with-description")
    label(page, "description").click()
    expect(field).to_have_value("Holds\nthings.")
    field.fill("")
    page.get_by_role("button", name="Save").click()
    expect(page.locator(".description")).to_have_count(0)
    assert stored(library)["description"] == ""


def test_editing_the_description_of_a_group(page, live_wall):
    """DET-05."""
    url, library = live_wall
    page.goto(f"{url}/groups/{SHELF}")
    page.locator("h1").hover()
    page.get_by_text("Add description").click()
    panel(page, "description", "Shelf").get_by_label("Description").fill("Hooks and a cloud.")
    shot(page, "group-panel")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator(".description")).to_have_text("Hooks and a cloud.")
    shot(page, "group")
    assert stored(library, "Home/Slatwall/Shelf", "3dbutler-group.json")["description"] == "Hooks and a cloud."


def test_creator_suggestion(page, live_own):
    """AC-DET-17: typing "Own" in the creator field offers "Own creation" (datalist)."""
    page.goto(f"{live_own}/models/{TRAY}")
    page.get_by_role("button", name="Edit creator of Desk Tray").click()
    creator = page.locator(".field-panel input")
    expect(creator).to_have_attribute("list", "creator-list")
    expect(page.locator("#creator-list option")).to_have_attribute("value", "Own creation")


def test_keywords_change_the_time_shown(page, live_hook):
    """AC-DET-03: without loading the page again, and "More information" stays open."""
    start, _ = live_hook
    page.goto(f"{start()}/models/{HOOK}")
    more = page.locator(".more-info")
    more.locator("summary").click()
    expect(more).to_contain_text("2026-01-01")
    page.evaluate("window.sameDocument = true")
    page.get_by_role("button", name="Edit keywords of Hook").click()
    page.get_by_role("combobox", name="Add keywords").fill("wall")
    page.keyboard.press("Enter")
    expect(more.locator("[data-changed]")).not_to_contain_text("2026-01-01")
    expect(more.locator("[data-changed]")).to_be_visible()
    assert page.evaluate("window.sameDocument")


# --- a new title (INE-08) -----------------------------------------------------------------------------------

def test_renaming(page, live_wall_files):
    """AC-DET-18."""
    url, library = live_wall_files
    questions = []
    page.on("dialog", lambda question: (questions.append(question.type), question.accept()))
    page.goto(f"{url}/models/{HOOK}")
    expect(page.get_by_role("heading", name="Hook", exact=True)).to_be_visible()
    rename(page).hover()
    shot(page, "hover")
    rename(page).click()
    field = rename_panel(page).get_by_label("Title")
    expect(field).to_have_value("Hook")
    shot(page, "panel")
    field.fill("Wall hook")
    field.press("Enter")
    expect(preview(page)).to_contain_text("Wall hook.stl")
    shot(page, "preview")
    page.keyboard.press("Escape")  # back to the typed name
    expect(preview(page)).to_have_count(0)
    expect(field).to_have_value("Wall hook")
    expect(field).to_be_focused()
    assert (library / "Home/Slatwall/Hook/Hook.stl").is_file()
    rename_panel(page).get_by_role("button", name="Save").click()
    preview(page).get_by_role("link", name="Cancel").click()
    expect(preview(page)).to_have_count(0)
    expect(field).to_have_value("Wall hook")
    page.keyboard.press("Enter")
    preview(page).get_by_role("button", name="Rename and save").click()
    expect(page.locator("main h1")).to_have_text("Wall hook")
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(page).to_have_url(f"{url}/models/{HOOK}")
    assert (library / "Home/Slatwall/Wall hook/Wall hook.stl").is_file() and questions == []


def test_with_the_keyboard(page, live_wall_files):
    url, library = live_wall_files
    page.goto(f"{url}/groups/{SHELF}")
    rename(page, "Shelf").focus()
    page.keyboard.press("Enter")
    rename_panel(page, "Shelf").get_by_label("Title").fill("Rack")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(preview(page)).to_contain_text("Folder Rack")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator("main h1")).to_have_text("Rack")
    assert (library / "Home/Slatwall/Rack/Cloud/model.stl").is_file()


def test_without_a_preview(page, live_wall_files):
    """INE-08: an empty name is refused; a title that changes no folder or file name is saved at once."""
    url, _ = live_wall_files
    page.goto(f"{url}/models/{HOOK}")
    rename(page).click()
    field = rename_panel(page).get_by_label("Title")
    field.fill("")
    field.press("Enter")
    expect(rename_panel(page).get_by_role("status")).to_contain_text("needs a title")
    field.fill("Hook.")
    field.press("Enter")
    expect(page.locator("main h1")).to_have_text("Hook.")
    expect(page.get_by_role("dialog")).to_have_count(0)


def test_a_conflict_in_the_dialog(page, live_wall_files):
    """AC-DET-19."""
    url, library = live_wall_files
    (library / "Home/Slatwall/Taken").mkdir()
    page.goto(f"{url}/models/{HOOK}")
    rename(page).click()
    rename_panel(page).get_by_label("Title").fill("Taken")
    page.keyboard.press("Enter")
    expect(preview(page).get_by_role("alert")).to_contain_text("already exists")
    expect(preview(page).get_by_role("button", name="Rename and save")).to_have_count(0)
    shot(page, "conflict")


def test_renaming_many_files(page, live_wall_files):
    """AC-DET-20, INE-16."""
    url, library = live_wall_files
    folder = library / "Home/Slatwall/Hook"
    for number in range(298):
        (folder / f"Hook - part {number:03}.stl").write_bytes(b"solid x\nendsolid x\n")
    (folder / "bracket.stl").write_bytes(b"solid x\nendsolid x\n")
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    page.goto(f"{url}/models/{HOOK}")
    rename(page).click()
    rename_panel(page).get_by_label("Title").fill("Wall hook")
    page.keyboard.press("Enter")
    files = preview(page).get_by_text("300 files to rename, 1 unchanged")
    expect(files).to_be_in_viewport()
    save = preview(page).get_by_role("button", name="Rename and save")
    expect(save).to_be_in_viewport(ratio=1)
    expect(preview(page).get_by_role("link", name="Cancel")).to_be_focused()
    shot(page, "many")
    last = preview(page).get_by_text("Wall hook - part 297.stl")
    expect(last).not_to_be_in_viewport()
    last.scroll_into_view_if_needed()
    expect(last).to_be_in_viewport()
    expect(save).to_be_in_viewport(ratio=1)
    files.click()
    expect(last).to_be_hidden()
    expect(preview(page).get_by_text("Folder Wall hook")).to_be_visible()
    shot(page, "many-collapsed")
    save.click()
    expect(page.locator("main h1")).to_have_text("Wall hook")
    names = {p.name for p in (library / "Home/Slatwall/Wall hook").iterdir()}
    assert len(names) == 302 and "Wall hook - part 297.stl" in names and "bracket.stl" in names
