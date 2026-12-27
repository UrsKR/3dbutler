"""Dialogs in a real browser (specs/areas/guidance.md): the corrections of version 1.4.9 (Q-463 to Q-466)."""

import re

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ed1"
CONFIRM = "ControlOrMeta+Enter"


@pytest.fixture
def library(tmp_path):
    make_model(tmp_path / "library", "Hook", id=HOOK)
    return tmp_path / "library"


def test_the_newest_changes_first(page, serve, library):
    """AC-DLG-09."""
    page.set_viewport_size({"width": 900, "height": 500})
    page.goto(serve(library, last_seen_version="1.0.0"))
    dialog = page.get_by_role("dialog", name=re.compile("What's new"))
    expect(dialog.get_by_role("heading", level=2)).to_be_in_viewport(ratio=1)
    expect(dialog.get_by_role("heading", level=3).first).to_be_in_viewport(ratio=1)
    close = dialog.get_by_role("button", name="Close")
    expect(close).to_be_in_viewport(ratio=1)
    expect(close).to_be_focused()
    dialog.evaluate("d => d.scrollTo(0, d.scrollHeight)")
    last = dialog.locator("li").last.bounding_box()
    assert last["y"] + last["height"] <= close.bounding_box()["y"]


@pytest.fixture
def browser_dialogs(page):
    asked = []
    page.on("dialog", lambda d: (asked.append(d.message), d.dismiss()))
    return asked


def folder_browser(page, url):
    page.goto(url)
    page.get_by_role("link", name="Settings").click()
    page.get_by_role("button", name="Choose ...").click()
    dialog = page.get_by_role("dialog", name="Choose a folder")
    expect(dialog.locator(".picker-path")).not_to_be_empty()
    return dialog


def test_a_new_folder(page, serve, library, browser_dialogs):
    """AC-DLG-06."""
    dialog = folder_browser(page, serve(library))
    dialog.get_by_role("button", name="New folder").click()
    name = dialog.get_by_label("Name of the new folder")
    expect(name).to_be_focused()
    expect(dialog.get_by_role("button", name="Choose this folder")).to_be_hidden()
    name.fill("Hook")
    name.press("Enter")
    expect(dialog.get_by_role("alert")).to_contain_text("already exists")
    expect(name).to_have_value("Hook")
    name.fill("Lamps")
    name.press("Enter")
    expect(dialog.locator(".picker-path")).to_have_text(str(library / "Lamps"))
    expect(name).to_have_count(0)
    expect(dialog.get_by_role("alert")).to_be_empty()
    assert (library / "Lamps").is_dir() and browser_dialogs == []
    page.keyboard.press(CONFIRM)
    expect(page.get_by_label("Library folder")).to_have_value(str(library / "Lamps"))


@pytest.mark.parametrize("way", ["Escape", "Cancel"])
def test_no_new_folder_after_all(page, serve, library, browser_dialogs, way):
    """AC-DLG-06, DLG-06."""
    dialog = folder_browser(page, serve(library))
    dialog.get_by_role("button", name="New folder").click()
    name = dialog.get_by_label("Name of the new folder")
    name.fill("Lamps")
    page.keyboard.press("Escape") if way == "Escape" else dialog.get_by_role("button", name="Cancel").click()
    expect(name).to_have_count(0)
    expect(dialog).to_be_visible()
    expect(dialog.get_by_role("button", name="New folder")).to_be_focused()
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(page.get_by_role("dialog", name="Settings")).to_be_visible()
    assert not (library / "Lamps").exists() and browser_dialogs == []


def test_create_with_the_keys(page, serve, library):
    """DLG-07."""
    dialog = folder_browser(page, serve(library))
    dialog.get_by_role("button", name="New folder").click()
    dialog.get_by_label("Name of the new folder").fill("Lamps")
    page.keyboard.press(CONFIRM)
    expect(dialog.locator(".picker-path")).to_have_text(str(library / "Lamps"))


def test_opening_a_dialog_without_an_answer(page, serve, library):
    """AC-DLG-07."""
    url = serve(library)
    page.goto(f"{url}/models/{HOOK}")
    page.route("**/settings", lambda route: route.abort())
    page.get_by_role("link", name="Settings").click()
    expect(page.get_by_role("dialog", name="3D Butler")).to_contain_text(
        "The page could not be shown: 3D Butler did not answer.")
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(page).to_have_url(f"{url}/models/{HOOK}")
    page.unroute("**/settings")
    page.get_by_role("link", name="Settings").click()
    expect(page.get_by_role("dialog", name="Settings")).to_be_visible()


def test_keys_on_first_start(page, serve, tmp_path):
    """AC-DLG-13."""
    page.goto(serve())
    save = page.get_by_role("button", name="Save")
    expect(save.locator("kbd")).to_have_count(1)
    page.get_by_label("Library folder").fill(str(tmp_path / "Models"))
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("heading", name="How your library is organized")).to_be_visible()


def test_a_question_starts_at_its_beginning(page, serve, library):
    """DLG-10: in a low window, too; the focus is on "Cancel" at the end."""
    page.set_viewport_size({"width": 600, "height": 260})
    page.goto(f"{serve(library)}/models/{HOOK}")
    page.get_by_role("link", name="Delete model").click()
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_role("link", name="Cancel")).to_be_focused()
    expect(dialog.get_by_role("heading", level=1)).to_be_in_viewport(ratio=1)
    expect(dialog.get_by_role("link", name="Cancel")).to_be_in_viewport(ratio=1)
