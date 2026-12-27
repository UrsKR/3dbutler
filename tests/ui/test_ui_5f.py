"""Step 5f in a real browser: the move page with its targets, starting a group from a model, a new model
from the group page (SPEC-035 MEM-01, MEM-02, MEM-05; Q-133)."""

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


def test_move_targets_and_new_model_in_group(page, live, tmp_path):
    url, library = live
    hook = make_model(library, "Home/Slatwall/Hook", files=())
    binary_stl(hook / "hook.stl")
    lid = make_model(library, "Home/Kitchen/Lid rack", files=())
    binary_stl(lid / "lid.stl")
    page.goto(url)
    page.get_by_role("button", name=re.compile("Rescan")).click()

    page.get_by_text("Lid rack").first.click()
    page.get_by_role("link", name="Add to a group").click()  # SPEC-048 DEP-17
    page.get_by_label("Title of the new group").fill("Kitchen helpers")  # selects "Create new group and move into it"
    expect(page.get_by_role("radio", name="Create new group and move into it")).to_be_checked()
    page.get_by_role("button", name="Move").click()
    expect(page.get_by_role("heading", name="Kitchen helpers", level=1)).to_be_visible()
    assert (library / "Home/Kitchen/Kitchen helpers/Lid rack/lid.stl").is_file()

    page.goto(url)
    page.get_by_text("Hook", exact=True).click()
    page.get_by_role("link", name="Add to a group").click()
    page.get_by_label("Group", exact=True).select_option(label="Shelf (Home / Slatwall)")
    expect(page.get_by_role("radio", name="Move into existing group")).to_be_checked()
    page.get_by_role("button", name="Move").click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_be_visible()
    assert (library / "Home/Slatwall/Shelf/Hook/hook.stl").is_file()

    page.goto(f"{url}/groups/{GROUP}")
    page.get_by_role("link", name="Add model to this group").click()
    dialog = page.get_by_role("dialog", name="Add model")  # SPEC-061 DLG-20
    expect(dialog.locator("[data-fixed-group]")).to_contain_text("Shelf")
    expect(dialog.get_by_label("Category", exact=True)).to_have_count(0)  # SPEC-061 DLG-23
    dialog.get_by_label("Title").fill("Bin")
    stl = tmp_path / "bin.stl"
    binary_stl(stl)
    dialog.get_by_label("Files").set_input_files(str(stl))
    dialog.get_by_role("button", name="Add model").click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_be_visible()
    assert (library / "Home/Slatwall/Shelf/Bin/bin.stl").is_file()
