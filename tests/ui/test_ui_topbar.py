"""Top bar in a real browser (SPEC-005 OVR-11, OVR-15)."""

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=ID)
    return serve(library), library


def test_rescan_from_details_page(page, live):
    """AC-OVR-11."""
    url, library = live
    page.goto(f"{url}/models/{ID}")
    (library / "Home" / "Lid rack" / "extra.stl").write_bytes(b"x")
    page.get_by_role("button", name="Rescan library").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    expect(page.locator("table.files")).to_contain_text("extra.stl")


def test_settings_icon(page, live):
    """OVR-15."""
    url, _ = live
    page.goto(url)
    page.get_by_role("link", name="Settings").click()
    expect(page.get_by_role("dialog", name="Settings")).to_be_visible()  # SPEC-061 DLG-01
