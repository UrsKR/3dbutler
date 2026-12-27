"""Step 2b in a real browser: details page (DET-01, DET-04, DET-06, DET-10)."""

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", files=("lid.FCStd", "lid.stl", "info.pdf"),
               description="Line 1\nLine 2", source_urls=["https://www.printables.com/model/1"])
    return serve(library)


def test_details_page(page, live):
    """DET-01, DET-04, DET-10, DET-06."""
    page.goto(live)
    page.locator(".model-card").first.click()
    expect(page.get_by_role("heading", name="Lid rack", level=1)).to_be_visible()
    expect(page.locator(".group-row")).to_have_text(["CAD files · 1", "Printable files · 1", "Other files · 1"])

    description = page.locator(".description")
    assert description.inner_text() == "Line 1\nLine 2"
    assert description.evaluate("e => getComputedStyle(e).whiteSpace") in ("pre-wrap", "pre-line")

    link = page.get_by_role("link", name="https://www.printables.com/model/1")
    expect(link).to_have_attribute("target", "_blank")

    page.get_by_role("navigation", name="Location").get_by_role("link", name="Kitchen").click()
    expect(page.locator(".model-card")).to_have_count(1)
