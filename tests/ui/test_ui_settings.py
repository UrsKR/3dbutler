"""Choosing the library folder in a real browser (specs/areas/settings.md, SET-07 to SET-18)."""

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui



@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", files=("clip.FCStd", "clip.stl"))
    make_model(library, "Home/Battery stand", files=("battery.3mf",))
    make_model(library, "Node Panel", files=("case.FCStd",))
    return serve(library)


@pytest.fixture
def folders(tmp_path):
    base = tmp_path / "disk"
    (base / "Models").mkdir(parents=True)
    (base / ".secret").mkdir()
    (base / "notes.txt").write_text("x")
    return base, None


def test_pick_library_directory(page, live, folders):
    """AC-SET-11, AC-SET-12 (SET-09, SET-11, SET-14)."""
    base, _ = folders
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder")
    field.fill(str(base))
    page.locator('[data-pick="directory"]').click()
    dialog = page.locator("dialog.picker")
    dialog.wait_for()
    expect(dialog.locator(".picker-path")).to_have_text(str(base))
    expect(dialog.locator(".picker-entry")).to_have_text(["Models"])
    dialog.get_by_label("Show hidden folders").check()
    dialog.locator(".picker-entry", has_text=".secret").wait_for()
    dialog.locator(".picker-entry", has_text="Models").click()
    expect(dialog.locator(".picker-path")).to_have_text(str(base / "Models"))
    dialog.get_by_role("button", name="Choose this folder").click()
    assert field.input_value() == str(base / "Models")
    page.wait_for_timeout(300)  # let the validation request finish
    expect(page.locator('.field-error[data-for="library_root"]')).to_have_text("")


def test_cancel_leaves_field_unchanged(page, live, folders):
    """AC-SET-11 (SET-09)."""
    base, _ = folders
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder")
    field.fill(str(base))
    page.locator('[data-pick="directory"]').click()
    page.locator("dialog.picker").get_by_role("button", name="Cancel").click()
    assert field.input_value() == str(base)
    assert not page.locator("dialog.picker").is_visible()


def test_typed_path_is_validated_immediately(page, live, tmp_path):
    """SET-07."""
    (tmp_path / "file.txt").write_text("x")
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder")
    field.fill(str(tmp_path / "file.txt"))
    field.blur()
    page.locator(".field-error", has_text="not a folder").wait_for()


# --- folders that are created (SET-15, SET-18) --------------------------------------------------------------

def test_missing_library_path_shows_notice(page, live, tmp_path):
    """SET-15."""
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder")
    field.fill(str(tmp_path / "new" / "3D Models"))
    field.blur()
    page.locator(".field-notice", has_text="will be created").wait_for()


def test_a_folder_created_while_choosing(page, live, folders):
    """SET-18."""
    base, _ = folders
    page.goto(live + "/settings")
    page.get_by_label("Library folder").fill(str(base))
    page.locator('[data-pick="directory"]').click()
    dialog = page.locator("dialog.picker")
    dialog.wait_for()
    dialog.get_by_role("button", name="New folder").click()
    dialog.get_by_label("Name of the new folder").fill("Fresh")
    dialog.get_by_role("button", name="Create").click()
    expect(dialog.locator(".picker-path")).to_have_text(str(base / "Fresh"))
    assert (base / "Fresh").is_dir()
