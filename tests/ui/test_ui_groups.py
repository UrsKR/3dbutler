"""Groups in a real browser (specs/areas/groups.md): the corrections of version 1.4.1."""

import pytest
from conftest import make_group, make_model, put
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
KIT = "9a1e0c6e-0000-4000-8000-000000000b01"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kit/Clip", files=("c1.stl", "c2.stl"),
               file_info={"c1.stl": {"part_name": "arm"}, "c2.stl": {"part_name": "foot"}})
    kit = make_group(library, "Home/Kit", id=KIT, file_info={"x1.stl": {"part_name": "frame"}})
    put(kit, "x1.stl")
    return serve(library), kit


def test_tidy_name_of_an_own_file_asks_first(page, live):
    """AC-GRP-27: only the group's own file has the action; then it becomes a member named after its part (Q-411)."""
    url, kit = live
    page.goto(f"{url}/groups/{KIT}")
    button = page.get_by_role("button", name="Tidy name of")
    expect(button).to_have_count(1)
    button.click()
    box = page.get_by_role("dialog")
    expect(box).to_contain_text("Rename x1.stl to Kit - frame.stl?")
    box.get_by_role("button", name="Cancel").click()
    assert (kit / "x1.stl").is_file()
    button.click()
    box.get_by_role("button", name="Rename").click()
    expect(page.get_by_role("cell", name="Kit - frame.stl", exact=True)).to_be_visible()
    assert (kit / "Kit - frame.stl").is_file()

    page.get_by_role("link", name="Edit files").first.click()
    page.get_by_role("link", name="Move own model files into member folders").click()
    expect(page.locator(".move-plan")).to_contain_text("frame")
    page.get_by_role("button", name="Move files").click()
    expect(page.get_by_role("heading", name="Members · 2")).to_be_visible()
    assert (kit / "frame" / "Kit - frame.stl").is_file()
