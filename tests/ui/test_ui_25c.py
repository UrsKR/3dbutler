"""Step 25c in a real browser: "Edit files" and deleting at the title (SPEC-063 INE-04, INE-09 to INE-11)."""

import json

import pytest
from browser import shot
from conftest import make_group, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e64"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e65"
CLIP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e66"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], license="CC BY 4.0")
    make_model(library, "Home/Clip", id=CLIP, files=("Clip.stl", "notes.txt"))
    make_model(library, "Home/Shelf/Cloud", keywords=["wall"])
    make_group(library, "Home/Shelf", id=SHELF)
    (library / "Home/Shelf/screw.stl").write_bytes(b"solid x\nendsolid x\n")
    return serve(library), library


def test_edit_files(page, live):
    """AC-8."""
    url, library = live
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("link", name="Edit files", exact=True).click()
    expect(page.get_by_role("heading", name="Edit files of Hook")).to_be_visible()
    shot(page, "edit-files")
    page.get_by_label("Part name for left.stl").fill("L")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator("dialog")).to_have_count(0)  # saved
    info = json.loads((library / "Home/Hook/3dbutler.json").read_text(encoding="utf-8"))["file_info"]
    assert info == {"left.stl": {"part_name": "L"}}


def test_single_part(page, live):
    """INE-09: only files, so "Close" and Escape lead back."""
    url, _ = live
    page.goto(f"{url}/models/{CLIP}/edit")
    expect(page.get_by_role("button", name="Delete notes.txt")).to_be_visible()
    shot(page, "single")
    page.get_by_role("link", name="Close").click()
    expect(page).to_have_url(f"{url}/models/{CLIP}")
    page.goto(f"{url}/models/{CLIP}/edit")
    page.keyboard.press("Escape")
    expect(page).to_have_url(f"{url}/models/{CLIP}")


def test_the_pen_at_the_title(page, live):
    """INE-04, INE-20: always there, blue under the pointer; nothing moves."""
    url, _ = live
    page.goto(f"{url}/models/{HOOK}")
    title = page.get_by_role("button", name="Rename Hook")
    icons = page.locator(".title-row a.icon-link")
    before = icons.first.bounding_box()
    color = "e => getComputedStyle(e).color"
    muted = title.locator("svg").evaluate(color)
    title.hover()
    assert title.locator("svg").evaluate(color) != muted
    assert icons.first.bounding_box() == before
    shot(page, "title")


@pytest.mark.parametrize(("address", "title", "noun", "confirm"), [
    (f"models/{HOOK}", "Hook", "model", "Delete model and files"),
    (f"groups/{SHELF}", "Shelf", "group", "Delete group, members and files")])
def test_deleting(page, live, address, title, noun, confirm):
    """AC-10."""
    url, library = live
    page.goto(f"{url}/{address}")
    trash = page.get_by_role("link", name=f"Delete {noun}")
    trash.hover()
    shot(page, f"delete-{noun}")
    expect(trash).to_have_css("color", page.evaluate("""() => {
        const probe = document.createElement("i"); probe.style.color = "var(--error)"; document.body.append(probe);
        const color = getComputedStyle(probe).color; probe.remove(); return color; }"""))
    trash.click()
    dialog = page.get_by_role("dialog", name=f"Delete {title}")
    dialog.get_by_role("link", name="Cancel").click()
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{url}/{address}")
    assert (library / "Home" / title).is_dir()
    trash.click()
    dialog.get_by_role("button", name=confirm).click()
    expect(page.get_by_role("status")).to_contain_text(title)
    assert not (library / "Home" / title).exists()
