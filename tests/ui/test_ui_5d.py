"""Step 5d in a real browser: editing, renaming and deleting a group, choosing its thumbnail (SPEC-014 GRP-14,
GRP-16, GRP-18; AC-13, AC-14)."""

import re

import pytest
from conftest import make_group, make_model
from meshes import binary_stl
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
GROUP = "9a1e0c6e-0000-4000-8000-0000000005e1"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Slatwall/Shelf", id=GROUP)
    cloud = make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=(), creator_name="Maker")
    binary_stl(cloud / "cloud.stl")
    big = make_model(library, "Home/Slatwall/Shelf/Big", files=())
    binary_stl(big / "big.stl", size=30)
    return serve(library), library


def test_edit_rename_thumbnail_and_delete(page, live):
    url, library = live
    page.goto(f"{url}/groups/{GROUP}")
    page.get_by_role("button", name="Edit description of Shelf").focus()
    page.keyboard.press("Enter")
    page.locator(".field-panel textarea").fill("Hooks and a cloud.")
    page.locator(".field-panel").get_by_role("button", name="Save").click()
    expect(page.locator(".field-panel")).to_have_count(0)
    page.get_by_role("button", name="Rename Shelf").click()
    page.locator(".field-panel input").fill("Slatwall Shelf")
    page.keyboard.press("Enter")
    expect(page.locator(".rename-table")).to_contain_text("Folder Slatwall Shelf")  # AC-13: preview first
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
    assert not (library / "Home").exists()  # AC-14, LIB-19
