"""Step 2c in a real browser: editing (DET-05, DET-13)."""

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=ID, files=("a.stl", "b.stl"))
    return serve(library)


def test_edit_and_save(page, live):
    """DET-05 AC-7 (second half): saving shows the values on the details page, without a warning."""
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.type), d.dismiss()))
    page.goto(f"{live}/models/{ID}")
    for label, value in (("creator", "Maker Max"), ("source links", "https://example.org/x")):  # SPEC-063
        page.get_by_role("button", name=f"Edit {label} of").click()
        page.locator(".field-panel :is(input, textarea)").fill(value)
        page.locator(".field-panel").get_by_role("button", name="Save").click()
        expect(page.locator(".field-panel")).to_have_count(0)
    expect(page).to_have_url(f"{live}/models/{ID}")
    expect(page.get_by_text("Maker Max")).to_be_visible()
    expect(page.get_by_role("link", name="https://example.org/x")).to_be_visible()
    assert dialogs == []


def test_unsaved_changes_warning(page, live):
    """DET-13 AC-8: leaving with unsaved changes asks; dismissing keeps the page."""
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.type), d.dismiss()))
    page.goto(f"{live}/models/{ID}/edit")
    page.get_by_label("Part name for a.stl").fill("arm")
    page.get_by_role("link", name="Cancel").click()
    expect(page.get_by_label("Part name for a.stl")).to_have_value("arm")
    assert dialogs == ["beforeunload"]


def test_no_warning_without_changes(page, live):
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.type), d.dismiss()))
    page.goto(f"{live}/models/{ID}/edit")
    page.get_by_role("link", name="Cancel").click()
    expect(page).to_have_url(f"{live}/models/{ID}")
    assert dialogs == []
