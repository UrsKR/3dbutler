""""What's new" in a real browser (specs/areas/guidance.md, NEW-01 to NEW-06)."""

import re

import pytest
from conftest import make_model
from playwright.sync_api import expect

import threedbutler
from threedbutler.settings import load_settings

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e13"
TITLE = f"What's new in 3D Butler {threedbutler.__version__}"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ed1"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=ID)
    return serve(library, last_seen_version="1.0.0"), tmp_path / "config"


@pytest.fixture
def chosen_library(tmp_path):
    make_model(tmp_path / "library", "Hook", id=HOOK)
    return tmp_path / "library"


def test_dialog_once_after_an_update(page, live):
    """AC-DLG-28: a modal dialog; closing it keeps the page and it does not come back."""
    url, config = live
    page.goto(f"{url}/models/{ID}")
    dialog = page.get_by_role("dialog", name=TITLE)
    expect(dialog).to_be_visible()
    assert dialog.evaluate("d => d.matches(':modal')")
    dialog.get_by_role("button", name="Close").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    expect(page.get_by_role("dialog", name=TITLE)).to_have_count(0)
    assert load_settings(config).last_seen_version == threedbutler.__version__
    page.goto(url)
    expect(page.get_by_role("dialog", name=TITLE)).to_have_count(0)


def test_escape_counts_as_closing(page, live):
    url, config = live
    page.goto(url)
    expect(page.get_by_role("dialog", name=TITLE)).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog", name=TITLE)).to_have_count(0)
    page.wait_for_load_state()
    assert load_settings(config).last_seen_version == threedbutler.__version__


def test_history_from_the_settings_page(page, live):
    """AC-DLG-30: from the footer (user, 2026-12-23)."""
    url, _ = live
    page.goto(f"{url}/whats-new")  # no dialog on the history itself
    expect(page.get_by_role("dialog", name=TITLE)).to_have_count(0)
    page.goto(f"{url}/settings")
    page.get_by_role("dialog", name=TITLE).get_by_role("button", name="Close").click()
    page.locator("footer").get_by_role("link", name="What's new").click()
    expect(page.get_by_role("dialog", name="What's new", exact=True)).to_be_visible()  # DLG-01
    expect(page.get_by_role("heading", name="3D Butler 1.0.0")).to_be_visible()


def test_the_newest_changes_first(page, serve, chosen_library):
    """AC-DLG-09."""
    page.set_viewport_size({"width": 900, "height": 500})
    page.goto(serve(chosen_library, last_seen_version="1.0.0"))
    dialog = page.get_by_role("dialog", name=re.compile("What's new"))
    expect(dialog.get_by_role("heading", level=2)).to_be_in_viewport(ratio=1)
    expect(dialog.get_by_role("heading", level=3).first).to_be_in_viewport(ratio=1)
    close = dialog.get_by_role("button", name="Close")
    expect(close).to_be_in_viewport(ratio=1)
    expect(close).to_be_focused()
    dialog.evaluate("d => d.scrollTo(0, d.scrollHeight)")
    last = dialog.locator("li").last.bounding_box()
    assert last["y"] + last["height"] <= close.bounding_box()["y"]
