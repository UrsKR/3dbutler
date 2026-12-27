"""Step 18b in a real browser: the path field says what saving will do (SPEC-048 DEP-06, DEP-13; AC-5, AC-6)."""

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
RACK = "9a1e0c6e-0000-4000-8000-000000001821"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Kitchen/Pot stand")
    return serve(library), library


def test_details_page_describes_the_path_while_typing(page, live):
    """AC-6 (DEP-07) with the panel of step 18e (DEP-16, DEP-15): a refused path disables the button."""
    url, library = live
    page.goto(f"{url}/models/{RACK}")
    page.get_by_role("button", name="Change category of Lid rack").click()
    field = page.get_by_role("combobox", name="Path")
    status = page.locator("#category-panel-status")
    move = page.get_by_role("button", name="Save", exact=True)
    expect(status).to_have_text("No change")
    field.fill("home / kitchen / Lids")
    expect(status).to_have_text("Move")
    field.fill("Home / Kitchen / Pot stand")
    expect(status).to_have_text("Model folder in path")
    expect(move).to_be_disabled()
    field.fill("Home //Lids")
    expect(status).to_have_text("Empty level")
    expect(move).to_be_disabled()
    field.fill("home / kitchen / Lids")
    expect(move).to_be_enabled()
    move.click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link")).to_have_text(["Home", "Kitchen", "Lids"])
    assert (library / "Home" / "Kitchen" / "Lids" / "Lid rack").is_dir()  # AC-5


def test_new_model_page_describes_the_path(page, live):
    """DEP-06, DEP-13 on New model: new levels are named as new."""
    url, _ = live
    page.goto(f"{url}/models/new")
    page.get_by_role("combobox", name="Category").fill("Garden / Tools")
    expect(page.locator("#category-status")).to_have_text("New: Garden / Tools.")
    expect(page.get_by_role("button", name="Add model")).to_be_enabled()
