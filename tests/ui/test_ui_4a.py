"""Step 4a in a real browser: adoption on the rescan icon (ADD-01, ADD-07, ADD-09)."""

import json

import pytest
from conftest import STL_BYTES, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Shelf", id=ID)
    return serve(library), library


def drop(library, rel):
    """A folder put into the library with Finder."""
    directory = library / rel
    directory.mkdir(parents=True)
    (directory / "model.stl").write_bytes(STL_BYTES)
    return directory


def test_rescan_adopts_and_reports(page, live):
    """AC-ADD-01, AC-SRT-19, ADD-09, D-12."""
    url, library = live
    page.goto(f"{url}/")
    hook = drop(library, "Home/Hook")
    drop(library, "Toys")  # model files next to a model (LIB-13); deep folders are adopted since SPEC-048
    make_model(library, "Toys/Bear", id="5d1a7c3e-90b2-4f68-8a14-c7e2d6b05f39")
    page.get_by_role("button", name="Rescan library").click()
    expect(page.get_by_text("1 model was adopted")).to_be_visible()
    expect(page.get_by_text("1 folder could not be adopted")).to_be_visible()
    problems = page.locator("details.problems")
    expect(problems.locator("li", has_text="Toys")).to_be_visible()  # open right after the rescan
    assert json.loads((hook / "3dbutler.json").read_text(encoding="utf-8"))["keywords"] == ["auto-adopted"]
    page.get_by_role("link", name="Show them").click()
    expect(page.locator(".model-card")).to_have_count(1)
    expect(page.locator(".model-card")).to_contain_text("Hook")


def test_rescan_from_details_page_stays_there(page, live):
    """OVR-11 with ADD-09: the same page, with the message."""
    url, library = live
    page.goto(f"{url}/models/{ID}")
    drop(library, "Home/Hook")
    page.get_by_role("button", name="Rescan library").click()
    expect(page).to_have_url(f"{url}/models/{ID}?rescanned=1")
    expect(page.get_by_text("1 model was adopted")).to_be_visible()
