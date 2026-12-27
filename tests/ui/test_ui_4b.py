"""Step 4b in a real browser: bulk import (SPEC-004 ADD-20 to ADD-24, ADD-27, ADD-28; Q-119 option B)."""

import json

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


def test_bulk_import(page, live):
    url, library, source = live
    page.goto(f"{url}/")
    page.get_by_text("Add", exact=True).click()  # OVR-17 menu
    page.get_by_role("link", name="Add folder").click()
    page.get_by_label("Folder", exact=True).fill(str(source))
    page.get_by_role("button", name="Continue").click()  # ADD-48: the list, as there are no files directly in it
    expect(page.get_by_role("heading", name="3 folders found")).to_be_visible()
    page.get_by_label("Import hook").uncheck()  # ADD-22
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()  # polled (ADD-28)
    expect(page.get_by_role("status")).to_contain_text("2 models were imported")
    expect(page.get_by_role("status")).to_contain_text("1 folder was not selected")
    data = json.loads((library / "Home" / "Kitchen" / "Lid rack" / "3dbutler.json").read_text(encoding="utf-8"))
    assert data["keywords"] == ["auto-adopted"]
    assert not (library / "hook").exists()
    page.get_by_role("link", name="To the overview").click()
    expect(page.locator(".model-card")).to_have_count(2)


def test_import_menu_keyboard(page, live):
    """SPEC-005 AC-9 (OVR-17): opens, offers both entries, closes with Escape and with a click outside."""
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
    expect(page.get_by_role("dialog", name="Add model")).to_be_visible()  # SPEC-061 DLG-20
