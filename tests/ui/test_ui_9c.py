"""Step 9c in a real browser: the confirmation before moving a group's own model files into member folders
(SPEC-043 OWN-01, OWN-06; AC-1, AC-6)."""

import pytest
from conftest import make_group, make_model, snapshot
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
GROUP = "9a1e0c6e-0000-4000-8000-0000000005a1"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    group = make_group(library, "Printing/Filament/Samples", id=GROUP)
    (group / "FilamentTester.scad").write_text("cube(10);", encoding="utf-8")
    make_model(library, "Printing/Filament/Samples/Box", files=("box.stl",))
    make_model(library, "Printing/Filament/Samples/Sample Tiles", files=("card.stl",))
    return serve(library), library, group


def test_cancel_then_confirm(page, live):
    url, library, group = live
    page.goto(f"{url}/groups/{GROUP}/edit")
    link = page.get_by_role("link", name="Move own model files into member folders")
    before = snapshot(library)

    link.click()  # AC-6: cancelling changes nothing
    dialog = page.get_by_role("dialog", name="Move own model files into member folders")
    expect(dialog.get_by_role("row", name="FilamentTester FilamentTester.scad")).to_be_visible()
    dialog.get_by_role("link", name="Cancel").click()
    expect(dialog).to_have_count(0)
    assert snapshot(library) == before

    link.click()  # AC-1
    dialog.get_by_role("button", name="Move files").click()
    expect(page).to_have_url(f"{url}/groups/{GROUP}")
    expect(page.get_by_role("link", name="FilamentTester", exact=True)).to_be_visible()
    assert (group / "FilamentTester" / "FilamentTester.scad").is_file()
