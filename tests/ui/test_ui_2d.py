"""Steps 2d and 2e in a real browser: keyword chips (KEY-04) and renaming (KEY-06)."""

import json

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=ID, keywords=["gift", "old"])
    make_model(library, "Home/Desk organizer", keywords=["desk"])
    return serve(library), library


def keywords_of(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))["keywords"]


def test_keyword_chips(page, live):
    """KEY-04: remove a chip, add with Enter, several separated by commas."""
    url, library = live
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("button", name="Edit keywords of Lid rack").click()  # SPEC-063 INE-09: no longer on the edit page
    panel = page.locator(".keyword-panel")
    expect(panel.get_by_text("Home")).to_have_count(0)  # SPEC-062 TRL-12
    panel.get_by_role("button", name="Remove old").click()
    expect(panel.locator(".chip-remove")).to_have_count(1)
    field = panel.get_by_role("combobox")
    field.fill("DESK")
    field.press("Enter")
    expect(panel.locator(".chip-remove")).to_have_count(2)
    field.fill("lamp, shelf")
    field.press("Enter")
    expect(panel.locator(".chip-remove")).to_have_count(4)
    assert keywords_of(library / "Home" / "Kitchen" / "Lid rack") == ["gift", "desk", "lamp", "shelf"]


def test_rename_on_keywords_page(page, live):
    """KEY-06."""
    url, library = live
    page.goto(url)
    page.get_by_role("link", name="All keywords").click()
    page.get_by_role("button", name="Rename gift").click()
    page.get_by_role("dialog", name="Rename gift").get_by_label("New name").fill("present")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_role("status")).to_contain_text("1 model")
    assert keywords_of(library / "Home" / "Kitchen" / "Lid rack") == ["present", "old"]
