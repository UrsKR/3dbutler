"""Step 23a in a real browser: the settings as a dialog, Esc and Cmd/Ctrl+Enter (SPEC-061 AC-1 to AC-5, AC-8, AC-9)."""

import os
import re
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.ignoring import ignore_folder
from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e41"
CONFIRM = "ControlOrMeta+Enter"


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"23a-{name}.png")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Vase", id=ID, keywords=["round"])
    make_model(library, "Home/Lamp")
    make_model(library, "Old")
    ignore_folder(library / "Old")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(config, cache_dir=tmp_path / "cache"), host="127.0.0.1",
                                           port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library, config
    server.should_exit = True
    thread.join(timeout=5)


def open_settings(page):
    page.get_by_role("link", name="Settings").click()
    dialog = page.get_by_role("dialog", name="Settings")
    expect(dialog).to_be_visible()
    return dialog


def test_escape_changes_nothing(page, live):
    """AC-1."""
    base, _, config = live
    page.goto(f"{base}/?cat=Home&sort=title")
    dialog = open_settings(page)
    shot(page, "settings")
    expect(dialog.get_by_label("Library directory")).to_be_focused()
    dialog.get_by_label("Dark").check()
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{base}/?cat=Home&sort=title")
    expect(page.get_by_role("link", name="Settings")).to_be_focused()
    assert load_settings(config).appearance != "dark"
    dialog = open_settings(page)  # a second time, and with the button
    dialog.get_by_role("link", name="Cancel").click()
    expect(dialog).to_have_count(0)


def test_save_with_the_keyboard(page, live):
    """AC-2."""
    base, _, config = live
    page.goto(f"{base}/models/{ID}")
    dialog = open_settings(page)
    dialog.get_by_label("Dark").check()
    page.keyboard.press(CONFIRM)
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{base}/models/{ID}")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    assert load_settings(config).appearance == "dark"
    shot(page, "dark")


def test_unsaved_input_below_stays(page, live):
    """DLG-01: also the edit page below keeps what was typed."""
    base, _, _ = live
    page.goto(f"{base}/models/{ID}/edit")
    page.get_by_label("Description").fill("Half a sentence")
    dialog = open_settings(page)
    dialog.get_by_label("Dark").check()
    page.keyboard.press(CONFIRM)
    expect(dialog).to_have_count(0)
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    expect(page.get_by_label("Description")).to_have_value("Half a sentence")


def test_another_library(page, live, tmp_path):
    """AC-3."""
    base, _, _ = live
    make_model(tmp_path / "other", "Hook")
    page.goto(f"{base}/models/{ID}")
    dialog = open_settings(page)
    dialog.get_by_label("Library directory").fill(str(tmp_path / "other"))
    page.keyboard.press(CONFIRM)
    page.wait_for_url(f"{base}/")
    expect(page.locator(".model-card")).to_have_count(1)


def test_a_refusal_stays_in_the_dialog(page, live, tmp_path):
    """AC-4."""
    base, _, _ = live
    (tmp_path / "file.txt").write_text("x", encoding="utf-8")
    page.goto(base)
    dialog = open_settings(page)
    dialog.get_by_label("Library directory").fill(str(tmp_path / "file.txt"))
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_role("alert").first).to_be_visible()
    expect(dialog.get_by_label("Library directory")).to_have_value(str(tmp_path / "file.txt"))
    shot(page, "refused")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)


def test_only_the_topmost_closes(page, live):
    """AC-5, DLG-06, DLG-09."""
    base, library, _ = live
    page.goto(base)
    dialog = open_settings(page)
    field = dialog.get_by_label("Library directory")
    for key, value in (("Escape", str(library)), (CONFIRM, str(library.parent))):
        dialog.get_by_role("button", name="Choose ...").click()
        picker = page.locator("dialog.picker")
        expect(picker.locator(".picker-path")).to_have_text(str(library))
        if key == CONFIRM:
            picker.get_by_role("button", name="Up").click()
            expect(picker.locator(".picker-path")).to_have_text(str(library.parent))
            shot(page, "picker")
        page.keyboard.press(key)
        expect(picker).to_have_count(0)
        expect(dialog).to_be_visible()
        expect(field).to_have_value(value)


def test_ask_again_stays_open(page, live):
    """DLG-04; the page below shows the new state afterwards (DLG-03)."""
    base, _, _ = live
    page.goto(base)
    expect(page.get_by_role("link", name="Old")).to_have_count(0)
    dialog = open_settings(page)
    dialog.get_by_role("button", name="Ask again about Old").click()
    expect(dialog.get_by_text("Ignored files and folders")).to_have_count(0)
    expect(dialog).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(page.get_by_role("link", name="Old").first).to_be_visible()


@pytest.mark.parametrize(("platform", "key", "spoken"), [("MacIntel", "⌘↩", "Meta+Enter"),
                                                         ("Win32", "Ctrl+Enter", "Control+Enter"),
                                                         ("Linux x86_64", "Ctrl+Enter", "Control+Enter")])
def test_the_buttons_show_their_keys(page, live, platform, key, spoken):
    """AC-8, DLG-08: shown, and not part of the name."""
    page.add_init_script(f"Object.defineProperty(navigator, 'platform', {{get: () => '{platform}'}})")
    page.goto(live[0])
    dialog = open_settings(page)
    save = dialog.get_by_role("button", name="Save", exact=True)
    expect(save.locator("kbd")).to_have_text(key)
    expect(save).to_have_attribute("aria-keyshortcuts", spoken)
    expect(dialog.get_by_role("link", name="Cancel", exact=True).locator("kbd")).to_have_text("Esc")


def test_confirmations_and_panels(page, live):
    """DLG-07, DLG-09, DLG-10."""
    base, library, _ = live
    page.goto(f"{base}/keywords")
    page.get_by_role("button", name="Remove from all models").click()
    box = page.locator("dialog.app-dialog")
    expect(box.get_by_role("button", name="Cancel", exact=True)).to_be_focused()
    shot(page, "confirm")
    page.keyboard.press("Enter")  # Cancel
    expect(box).to_have_count(0)
    expect(page.get_by_role("link", name="round")).to_be_visible()
    page.get_by_role("button", name="Remove from all models").click()
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("link", name="round")).to_have_count(0)

    page.goto(f"{base}/models/{ID}")
    page.get_by_role("button", name="Change category of Vase").click()
    page.get_by_label("Path").fill("Garden")
    shot(page, "panel")
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("link", name="Garden")).to_be_visible()
    assert (library / "Garden" / "Vase").is_dir()


def test_the_page_itself(page, live):
    """AC-9."""
    base, _, _ = live
    page.goto(f"{base}/settings")
    expect(page.get_by_role("heading", name="Settings", exact=True)).to_be_visible()
    expect(page.get_by_role("dialog")).to_have_count(0)
    page.get_by_role("link", name="Settings").click()  # it is there already
    expect(page.get_by_role("dialog")).to_have_count(0)
    page.get_by_label("Dark").check()
    page.keyboard.press(CONFIRM)
    page.wait_for_url(re.compile(r"/$"))
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")


# --- part 2: the other dialogs and the shortcuts on pages -------------------------------------------------------

def test_delete_and_forget(page, live):
    """AC-6, AC-10, DLG-10, DLG-13."""
    base, library, _ = live
    page.goto(f"{base}/models/{ID}/edit")
    page.get_by_role("link", name="Delete model").click()
    dialog = page.get_by_role("dialog", name="Delete Vase")
    expect(dialog.get_by_role("link", name="Cancel", exact=True)).to_be_focused()
    shot(page, "delete")
    page.keyboard.press("Enter")
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{base}/models/{ID}/edit")
    page.get_by_role("link", name="Delete model").click()
    dialog.get_by_role("button", name="Forget this model").click()
    expect(page.get_by_text("is ignored now")).to_be_visible()
    shot(page, "forgotten")
    assert (library / "Home/Vase/3dbutler.json").is_file()
    dialog = open_settings(page)
    dialog.get_by_role("button", name="Ask again about Home/Vase").click()
    expect(dialog.get_by_role("button", name="Ask again about Old")).to_be_visible()
    expect(dialog.get_by_role("button", name="Ask again about Home/Vase")).to_have_count(0)
    page.goto(f"{base}/models/{ID}/edit")
    page.get_by_role("link", name="Delete model").click()
    expect(page.get_by_role("dialog", name="Delete Vase")).to_be_visible()
    page.keyboard.press(CONFIRM)
    expect(page).to_have_url(f"{base}/?deleted=Vase")
    assert not (library / "Home/Vase").exists()


def test_new_group_in_a_dialog(page, live):
    base, library, _ = live
    page.goto(f"{base}/models/{ID}")
    page.get_by_role("link", name="Add to a group").click()
    dialog = page.get_by_role("dialog", name="Group Vase")
    expect(dialog.get_by_role("radio", name="Create new group and move into it")).to_be_checked()
    dialog.get_by_label("Title of the new group").fill("")
    shot(page, "group")
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_role("alert")).to_be_visible()
    dialog.get_by_label("Title of the new group").fill("Vases")
    page.keyboard.press(CONFIRM)
    page.wait_for_url(re.compile("/groups/"))
    assert (library / "Home/Vases/Vase").is_dir()


def test_tidy_in_a_dialog(page, live):
    base, library, _ = live
    (library / "Home/Vase/model.stl").rename(library / "Home/Vase/old_name.stl")
    page.goto(f"{base}/models/{ID}/edit")
    page.get_by_role("button", name="Rescan library").click()
    page.get_by_role("link", name="Tidy file names").click()
    expect(page.get_by_role("dialog", name="Tidy file names of Vase")).to_be_visible()
    shot(page, "tidy")
    page.keyboard.press(CONFIRM)
    expect(page).to_have_url(f"{base}/models/{ID}")
    assert (library / "Home/Vase/Vase.stl").is_file()


def test_losing_details_in_a_dialog(page, live):
    base, library, _ = live
    make_model(library, "Home/Vase/Insert", keywords=["small"])
    page.goto(f"{base}/sort")
    page.get_by_role("button", name="Rescan library").click()
    page.goto(f"{base}/sort?at=Home/Vase")
    page.get_by_role("radio", name="One model").check()
    page.keyboard.press(CONFIRM)
    dialog = page.get_by_role("dialog", name="Make Vase one model?")
    expect(dialog).to_be_visible()
    shot(page, "loss")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(page.get_by_role("radio", name="One model")).to_be_checked()
    page.keyboard.press(CONFIRM)
    expect(dialog).to_be_visible()
    page.keyboard.press(CONFIRM)
    expect(page.get_by_text("Vase is one model now.")).to_be_visible()
    assert not (library / "Home/Vase/Insert/3dbutler.json").exists()


def test_a_quick_second_try(page, live):
    """The dialog opens again even before the browser has reported that it was closed."""
    base, library, _ = live
    make_model(library, "Home/Vase/Insert", keywords=["small"])
    page.goto(f"{base}/sort")
    page.get_by_role("button", name="Rescan library").click()
    page.goto(f"{base}/sort?at=Home/Vase")
    page.get_by_role("radio", name="One model").check()
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("dialog", name="Make Vase one model?")).to_be_visible()
    page.evaluate("""() => {
        document.querySelector(".page-dialog [data-cancel]").click();
        document.querySelector("main button.primary").click();
    }""")
    expect(page.get_by_role("dialog", name="Make Vase one model?")).to_be_visible()


def test_history_in_a_dialog(page, live):
    page.goto(live[0])
    page.locator("footer").get_by_role("link", name="What's new").click()
    dialog = page.get_by_role("dialog", name="What's new")
    expect(dialog.get_by_role("heading", name="3D Butler 1.0.0")).to_be_visible()
    shot(page, "history")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)


def test_keys_on_the_edit_page(page, live):
    """AC-7, DLG-05, DLG-06, DLG-11."""
    base, _, _ = live
    asked = []
    page.on("dialog", lambda d: (asked.append(d.type), d.dismiss()))
    page.goto(f"{base}/models/{ID}/edit")
    shot(page, "edit")
    page.get_by_label("Creator").fill("Ann")
    page.keyboard.press("Escape")  # leaves the field with its suggestions first
    page.wait_for_timeout(200)
    assert asked == []
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    assert asked == ["beforeunload"]
    expect(page).to_have_url(f"{base}/models/{ID}/edit")
    page.get_by_label("Description").press(CONFIRM)
    expect(page).to_have_url(f"{base}/models/{ID}")
    expect(page.get_by_text("Ann")).to_be_visible()
    page.goto(f"{base}/models/{ID}/edit")
    page.keyboard.press("Escape")
    expect(page).to_have_url(f"{base}/models/{ID}")


def test_enter_in_the_import_form_still_imports(page, live, tmp_path):
    """The order of the buttons on the screen does not change what plain Enter does."""
    base = live[0]
    make_model(tmp_path / "Downloads", "Clip", files=("clip.stl",))
    page.goto(f"{base}/models/import-folder?path={tmp_path / 'Downloads' / 'Clip'}")
    shot(page, "import")
    cancel, main, update = (page.locator(".decide").get_by_text(t).bounding_box()["x"]
                            for t in ("Cancel", "Import", "Update preview"))
    assert update < cancel < main
    page.get_by_label("Title").press("Enter")
    page.wait_for_url(re.compile("/models/[0-9a-f-]+$"))
