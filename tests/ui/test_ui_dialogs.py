"""Dialogs and their keys in a real browser (specs/areas/guidance.md, DLG-01 to DLG-17)."""

import re

import pytest
from browser import every_dialog, shot
from conftest import make_group, make_model, put
from playwright.sync_api import expect

from threedbutler.ignoring import ignore_folder
from threedbutler.settings import load_settings

pytestmark = pytest.mark.ui

ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e41"
LAMP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e42"
CONFIRM = "ControlOrMeta+Enter"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ed1"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Vase", id=ID, keywords=["round"])
    make_model(library, "Home/Lamp", id=LAMP, files=("foot.stl", "shade.stl"))
    make_model(library, "Old")
    ignore_folder(library / "Old")
    return serve(library), library, tmp_path / "config"


def open_settings(page):
    page.get_by_role("link", name="Settings").click()
    dialog = page.get_by_role("dialog", name="Settings")
    expect(dialog).to_be_visible()
    return dialog


@pytest.fixture
def chosen_library(tmp_path):
    make_model(tmp_path / "library", "Hook", id=HOOK)
    return tmp_path / "library"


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


# --- opening, saving, refusing (DLG-01 to DLG-04, DLG-14, DLG-15) -------------------------------------------

def test_escape_changes_nothing(page, live):
    """AC-DLG-01."""
    base, _, config = live
    page.goto(f"{base}/?cat=Home&sort=title")
    dialog = open_settings(page)
    shot(page, "settings")
    expect(dialog.get_by_label("Library folder")).to_be_focused()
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
    """AC-DLG-03."""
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
    page.goto(f"{base}/models/{LAMP}/edit")
    page.get_by_label("Part name for foot.stl").fill("Half")
    dialog = open_settings(page)
    dialog.get_by_label("Dark").check()
    page.keyboard.press(CONFIRM)
    expect(dialog).to_have_count(0)
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    expect(page.get_by_label("Part name for foot.stl")).to_have_value("Half")


def test_typed_text_and_the_settings(page, live):
    """AC-DLG-03: a panel with typed text comes first; the search text stays."""
    base, _, _ = live
    page.goto(f"{base}/models/{ID}")
    page.get_by_role("button", name="Edit license of Vase").click()
    panel = page.get_by_role("dialog", name="Edit license of Vase")
    panel.get_by_role("combobox").fill("CC0")
    page.get_by_role("link", name="Settings").click()
    expect(panel.get_by_role("status")).to_have_text("Save or cancel your changes first.")
    expect(page.get_by_role("dialog", name="Settings")).to_have_count(0)
    page.keyboard.press("Escape")
    open_settings(page)

    page.goto(base)
    search = page.get_by_role("searchbox")
    search.fill("vas")
    expect(page.locator(".model-card")).to_have_count(1)
    dialog = open_settings(page)
    dialog.get_by_label("Dark").check()
    page.keyboard.press(CONFIRM)
    expect(dialog).to_have_count(0)
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    expect(search).to_have_value("vas")


def test_another_library(page, live, tmp_path):
    """AC-DLG-04."""
    base, _, _ = live
    make_model(tmp_path / "other", "Hook")
    page.goto(f"{base}/models/{ID}")
    dialog = open_settings(page)
    dialog.get_by_label("Library folder").fill(str(tmp_path / "other"))
    page.keyboard.press(CONFIRM)
    page.wait_for_url(f"{base}/")
    expect(page.locator(".model-card")).to_have_count(1)


def test_a_refusal_stays_in_the_dialog(page, live, tmp_path):
    """AC-DLG-02."""
    base, _, _ = live
    (tmp_path / "file.txt").write_text("x", encoding="utf-8")
    page.goto(base)
    dialog = open_settings(page)
    dialog.get_by_label("Library folder").fill(str(tmp_path / "file.txt"))
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_role("alert").first).to_be_visible()
    expect(dialog.get_by_label("Library folder")).to_have_value(str(tmp_path / "file.txt"))
    shot(page, "refused")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)


def test_ask_again_stays_open(page, live):
    """AC-DLG-05, DLG-04; the page below shows the new state afterwards (DLG-03)."""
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


def test_delete_and_forget(page, live):
    """AC-DLG-08, AC-LIB-18, DLG-10, TRS-05."""
    base, library, _ = live
    page.goto(f"{base}/models/{ID}")
    page.get_by_role("link", name="Delete model").click()
    dialog = page.get_by_role("dialog", name="Delete Vase")
    expect(dialog.get_by_role("link", name="Cancel", exact=True)).to_be_focused()
    shot(page, "delete")
    page.keyboard.press("Enter")
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{base}/models/{ID}")
    page.get_by_role("link", name="Delete model").click()
    dialog.get_by_role("button", name="Forget this model").click()
    expect(page.get_by_text("is ignored now")).to_be_visible()
    shot(page, "forgotten")
    assert (library / "Home/Vase/3dbutler.json").is_file()
    dialog = open_settings(page)
    dialog.get_by_role("button", name="Ask again about Home/Vase").click()
    expect(dialog.get_by_role("button", name="Ask again about Old")).to_be_visible()
    expect(dialog.get_by_role("button", name="Ask again about Home/Vase")).to_have_count(0)
    page.goto(f"{base}/models/{ID}")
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


def test_history_in_a_dialog(page, live):
    page.goto(live[0])
    page.locator("footer").get_by_role("link", name="What's new").click()
    dialog = page.get_by_role("dialog", name="What's new")
    expect(dialog.get_by_role("heading", name="3D Butler 1.0.0")).to_be_visible()
    shot(page, "history")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)


def test_the_page_itself(page, live):
    """AC-DLG-11."""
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


def test_opening_a_dialog_without_an_answer(page, serve, chosen_library):
    """AC-DLG-07."""
    url = serve(chosen_library)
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


# --- keys (DLG-05 to DLG-11) --------------------------------------------------------------------------------

def test_only_the_topmost_closes(page, live):
    """AC-DLG-12 (DLG-06), INE-05."""
    base, library, _ = live
    page.goto(base)
    dialog = open_settings(page)
    field = dialog.get_by_label("Library folder")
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


@pytest.mark.parametrize(("platform", "key", "spoken"), [("MacIntel", "⌘↩", "Meta+Enter"),
                                                         ("Win32", "Ctrl+Enter", "Control+Enter"),
                                                         ("Linux x86_64", "Ctrl+Enter", "Control+Enter")])
def test_the_buttons_show_their_keys(page, live, platform, key, spoken):
    """AC-DLG-14, DLG-08: shown, and not part of the name."""
    page.add_init_script(f"Object.defineProperty(navigator, 'platform', {{get: () => '{platform}'}})")
    page.goto(live[0])
    dialog = open_settings(page)
    save = dialog.get_by_role("button", name="Save", exact=True)
    expect(save.locator("kbd")).to_have_text(key)
    expect(save).to_have_attribute("aria-keyshortcuts", spoken)
    expect(dialog.get_by_role("link", name="Cancel", exact=True).locator("kbd")).to_have_text("Esc")


def test_confirmations_and_panels(page, live):
    """DLG-07, DLG-10, INE-05."""
    base, library, _ = live
    page.goto(f"{base}/keywords")
    page.get_by_role("button", name=re.compile("^Remove .* from all models$")).click()
    box = page.locator("dialog.app-dialog")
    expect(box.get_by_role("button", name="Cancel", exact=True)).to_be_focused()
    shot(page, "confirm")
    page.keyboard.press("Enter")  # Cancel
    expect(box).to_have_count(0)
    expect(page.get_by_role("button", name="Rename round")).to_be_visible()
    page.get_by_role("button", name=re.compile("^Remove .* from all models$")).click()
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("button", name="Rename round")).to_have_count(0)

    page.goto(f"{base}/models/{ID}")
    page.get_by_role("button", name="Change category of Vase").click()
    page.get_by_label("Path").fill("Garden")
    shot(page, "panel")
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("link", name="Garden")).to_be_visible()
    assert (library / "Garden" / "Vase").is_dir()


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


def test_keys_on_the_edit_page(page, live):
    """AC-DET-21, AC-DET-26, DLG-05, DLG-11."""
    base, _, _ = live
    asked = []
    page.on("dialog", lambda d: (asked.append(d.type), d.dismiss()))
    page.goto(f"{base}/models/{LAMP}/edit")
    shot(page, "edit")
    field = page.get_by_label("Part name for foot.stl")
    field.fill("Foot")
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    assert asked == ["beforeunload"]
    expect(page).to_have_url(f"{base}/models/{LAMP}/edit")
    field.press(CONFIRM)
    expect(page).to_have_url(f"{base}/models/{LAMP}")
    expect(page.get_by_role("cell", name="Foot", exact=True)).to_be_visible()
    page.goto(f"{base}/models/{LAMP}/edit")
    page.keyboard.press("Escape")
    expect(page).to_have_url(f"{base}/models/{LAMP}")


def test_enter_in_the_import_form_still_imports(page, live, tmp_path):
    """The order of the buttons on the screen does not change what plain Enter does."""
    base = live[0]
    make_model(tmp_path / "Downloads", "Clip", files=("clip.stl",))
    page.goto(f"{base}/models/import-folder?path={tmp_path / 'Downloads' / 'Clip'}")
    shot(page, "import")
    cancel, main = (page.locator(".decide").get_by_text(t).bounding_box()["x"] for t in ("Cancel", "Add folder"))
    assert cancel < main
    page.get_by_label("Title").press("Enter")
    page.wait_for_url(re.compile("/models/[0-9a-f-]+$"))


def test_keys_on_first_start(page, serve, tmp_path):
    """AC-DLG-13."""
    page.goto(serve())
    save = page.get_by_role("button", name="Save")
    expect(save.locator("kbd")).to_have_count(1)
    page.get_by_role("radio", name="A new or empty folder").check()
    page.get_by_label("Library folder", exact=True).fill(str(tmp_path / "Models"))
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("dialog", name="Add folder")).to_be_visible()


def test_a_question_starts_at_its_beginning(page, serve, chosen_library):
    """DLG-10: in a low window, too; the focus is on "Cancel" at the end."""
    page.set_viewport_size({"width": 600, "height": 260})
    page.goto(f"{serve(chosen_library)}/models/{HOOK}")
    page.get_by_role("link", name="Delete model").click()
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_role("link", name="Cancel")).to_be_focused()
    expect(dialog.get_by_role("heading", level=1)).to_be_in_viewport(ratio=1)
    expect(dialog.get_by_role("link", name="Cancel")).to_be_in_viewport(ratio=1)


def test_every_dialog_fits_into_a_narrow_window(page, live):
    """AC-DLG-10."""
    base, library, _ = live
    make_group(library, "Home/Shelf", id=HOOK)
    make_model(library, "Home/Shelf/Cloud")
    put(library, "Home/Shelf/screw.stl", "loose.stl")
    (library / "Empty").mkdir()
    page.set_viewport_size({"width": 420, "height": 700})
    page.goto(base)
    page.get_by_role("button", name="Rescan library").click()
    names = []
    for name, dialog in every_dialog(page, base, ("/", f"/models/{ID}", f"/groups/{HOOK}", f"/models/{LAMP}/edit",
                                                  f"/groups/{HOOK}/edit", "/keywords")):
        names.append(name)
        assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth"), name
        box = dialog.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 420, name
        for main in dialog.locator("button.primary:visible").all():
            expect(main).to_be_in_viewport(ratio=1)
    assert len(names) >= 18


# --- the folder browser (DLG-14, AC-DLG-06) -----------------------------------------------------------------

def test_a_new_folder(page, serve, chosen_library, browser_dialogs):
    """AC-DLG-06."""
    dialog = folder_browser(page, serve(chosen_library))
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
    expect(dialog.locator(".picker-path")).to_have_text(str(chosen_library / "Lamps"))
    expect(name).to_have_count(0)
    expect(dialog.get_by_role("alert")).to_be_empty()
    assert (chosen_library / "Lamps").is_dir() and browser_dialogs == []
    page.keyboard.press(CONFIRM)
    expect(page.get_by_label("Library folder")).to_have_value(str(chosen_library / "Lamps"))


@pytest.mark.parametrize("way", ["Escape", "Cancel"])
def test_no_new_folder_after_all(page, serve, chosen_library, browser_dialogs, way):
    """AC-DLG-06, DLG-06."""
    dialog = folder_browser(page, serve(chosen_library))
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
    assert not (chosen_library / "Lamps").exists() and browser_dialogs == []


def test_create_with_the_keys(page, serve, chosen_library):
    """DLG-07."""
    dialog = folder_browser(page, serve(chosen_library))
    dialog.get_by_role("button", name="New folder").click()
    dialog.get_by_label("Name of the new folder").fill("Lamps")
    page.keyboard.press(CONFIRM)
    expect(dialog.locator(".picker-path")).to_have_text(str(chosen_library / "Lamps"))
