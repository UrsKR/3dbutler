"""The "Add" menu in a real browser (OVR-17)."""

import pytest
from conftest import put
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    library.mkdir()
    source = put(tmp_path / "downloads", "Home/clip/model.stl", "Home/Kitchen/Lid rack/model.stl", "hook/model.stl")
    return serve(library), library, source


def test_import_menu_keyboard(page, live):
    """AC-OVR-13 (OVR-17): opens, offers both entries, closes with Escape and with a click outside."""
    url, _, _ = live
    page.goto(f"{url}/")
    new_model = page.get_by_role("link", name="Add model")
    expect(new_model).to_be_hidden()
    page.get_by_text("Add", exact=True).focus()
    page.keyboard.press("Enter")
    expect(new_model).to_be_visible()
    expect(page.get_by_role("link", name="Add folder")).to_be_visible()
    page.keyboard.press("Escape")
    expect(new_model).to_be_hidden()
    page.get_by_text("Add", exact=True).click()
    page.locator("h2").first.click()  # outside the menu
    expect(new_model).to_be_hidden()
    page.get_by_text("Add", exact=True).click()
    new_model.click()
    expect(page.get_by_role("dialog", name="Add model")).to_be_visible()  # DLG-20
