"""Step 2j in a real browser: renaming a category (SPEC-017 CAT-06, D-6)."""

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Garden/Hose clip")
    return serve(library), library


def test_rename_subcategory(page, live):
    """AC-10."""
    url, library = live
    page.goto(url)
    categories = page.locator("nav.categories")
    categories.get_by_role("link", name="Kitchen").click()
    page.get_by_role("button", name="Rename or move Home / Kitchen").click()  # SPEC-048 DEP-08, DEP-14
    page.get_by_label("Path").fill("Home / Cooking")
    page.get_by_role("button", name="Save").click()
    expect(page.locator(".result-count")).to_contain_text("in Home / Cooking")
    expect(categories).to_contain_text("Cooking")
    expect(categories).not_to_contain_text("Kitchen")
    assert (library / "Home" / "Cooking" / "Lid rack").is_dir()


def test_refusal(page, live):
    """AC-11."""
    url, library = live
    page.goto(url + "/?cat=Home")
    page.get_by_role("button", name="Rename or move Home").click()
    make_model(library, "Garden/Kitchen/Rake")  # SPEC-048 DEP-22: a merge is refused on a name clash
    page.get_by_label("Path").fill("garden")
    expect(page.locator(".category-panel .panel-status")).to_have_text("Name clash: Kitchen")
    expect(page.get_by_role("button", name="Save")).to_be_disabled()
    assert (library / "Home").is_dir()
