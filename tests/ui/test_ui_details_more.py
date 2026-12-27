"""Collapsed record fields in a real browser (SPEC-006 DET-02a, AC-10)."""

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=ID, creator_name="Maker Max")
    return serve(library)


def test_more_information_on_demand(page, live):
    """AC-10."""
    page.goto(f"{live}/models/{ID}")
    info = page.locator(".details")
    expect(info.get_by_text("Maker Max")).to_be_visible()
    for name in ("Thumbnail file", "Added", "Changed", "ID"):
        expect(info.get_by_text(name, exact=True)).to_be_hidden()
    page.get_by_text("More information").click()
    for name in ("Thumbnail file", "Added", "Changed", "ID"):
        expect(info.get_by_text(name, exact=True)).to_be_visible()
    page.reload()
    expect(info.get_by_text("Added", exact=True)).to_be_hidden()
