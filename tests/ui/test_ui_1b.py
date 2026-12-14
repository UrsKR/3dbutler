"""Step 1b in a real browser: OVR-07, OVR-08, OVR-14, SET-09 to SET-13."""

import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", files=("clip.FCStd", "clip.stl"))
    make_model(library, "Home/Battery holder", files=("battery.3mf",))
    make_model(library, "NFC Project", files=("case.FCStd",))
    config = tmp_path / "config"
    save_settings(config, Settings(library, None, 8765))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def visible_titles(page):
    return sorted(page.locator(".model-card .title, .model-row .title").all_inner_texts())


def test_list_view_keeps_search_and_survives_reload(page, live):
    """OVR-07 AC-5."""
    page.goto(live)
    page.get_by_role("searchbox").press_sequentially("clip")
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    page.get_by_role("link", name="List").click()
    page.wait_for_selector(".model-row")
    assert visible_titles(page) == ["Cable Clip"]
    assert page.get_by_role("searchbox").input_value() == "clip"
    page.goto(live)
    page.wait_for_selector(".model-row")
    assert page.locator(".model-card").count() == 0


def test_file_type_filter(page, live):
    """OVR-08."""
    page.goto(live)
    page.locator("nav.filetype-filter").get_by_role("link", name="FCStd").click()
    page.wait_for_function("document.querySelectorAll('.model-card').length === 2")
    assert visible_titles(page) == ["Cable Clip", "NFC Project"]


def test_without_category(page, live):
    """OVR-14."""
    page.goto(live)
    page.locator("nav.categories").get_by_role("link", name="Without category").click()
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert visible_titles(page) == ["NFC Project"]


def test_without_subcategory(page, live):
    """OVR-14."""
    page.goto(live)
    page.locator("nav.categories").get_by_role("link", name="Without subcategory").click()
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert visible_titles(page) == ["Battery holder"]


@pytest.fixture
def folders(tmp_path):
    base = tmp_path / "disk"
    (base / "Models").mkdir(parents=True)
    (base / ".secret").mkdir()
    (base / "notes.txt").write_text("x")
    apps = tmp_path / "Applications"
    (apps / "Creality Print.app").mkdir(parents=True)
    return base, apps


def test_pick_library_directory(page, live, folders):
    """SET-09 AC-4, SET-11 AC-6, SET-13/14 AC-7."""
    base, _ = folders
    page.goto(live + "/settings")
    field = page.get_by_label("Library directory")
    field.fill(str(base))
    page.locator('[data-pick="directory"]').click()
    dialog = page.locator("dialog.picker")
    dialog.wait_for()
    expect(dialog.locator(".picker-path")).to_have_text(str(base))
    expect(dialog.locator(".picker-entry")).to_have_text(["Models"])
    dialog.get_by_label("Show hidden folders").check()
    dialog.locator(".picker-entry", has_text=".secret").wait_for()
    dialog.locator(".picker-entry", has_text="Models").click()
    expect(dialog.locator(".picker-path")).to_have_text(str(base / "Models"))
    dialog.get_by_role("button", name="Choose this folder").click()
    assert field.input_value() == str(base / "Models")
    page.wait_for_timeout(300)  # let the validation request finish
    expect(page.locator('.field-error[data-for="library_root"]')).to_have_text("")


def test_cancel_leaves_field_unchanged(page, live, folders):
    """SET-12 AC-4."""
    base, _ = folders
    page.goto(live + "/settings")
    field = page.get_by_label("Library directory")
    field.fill(str(base))
    page.locator('[data-pick="directory"]').click()
    page.locator("dialog.picker").get_by_role("button", name="Cancel").click()
    assert field.input_value() == str(base)
    assert not page.locator("dialog.picker").is_visible()


def test_pick_slicer_application(page, live, folders):
    """SET-10 AC-5 (macOS bundle semantics are tested in the backend; here: the flow)."""
    _, apps = folders
    page.goto(live + "/settings")
    field = page.get_by_label("Slicer (optional)")
    field.fill(str(apps))
    page.locator('[data-pick="application"]').click()
    dialog = page.locator("dialog.picker")
    dialog.wait_for()
    dialog.locator(".picker-entry", has_text="Creality Print.app").click()
    expect(dialog.get_by_role("button", name="Choose", exact=True)).to_be_enabled()
    dialog.get_by_role("button", name="Choose", exact=True).click()
    assert field.input_value() == str(apps / "Creality Print.app")


def test_typed_path_is_validated_immediately(page, live, tmp_path):
    """SET-07."""
    page.goto(live + "/settings")
    field = page.get_by_label("Slicer (optional)")
    field.fill(str(tmp_path / "missing.app"))
    field.blur()
    page.locator(".field-error", has_text="does not exist").wait_for()


# --- step 1c -----------------------------------------------------------------------------

def test_missing_library_path_shows_notice(page, live, tmp_path):
    """SET-16."""
    page.goto(live + "/settings")
    field = page.get_by_label("Library directory")
    field.fill(str(tmp_path / "new" / "3D Models"))
    field.blur()
    page.locator(".field-notice", has_text="will be created").wait_for()


def test_picker_new_folder(page, live, folders):
    """SET-18 AC-11."""
    base, _ = folders
    page.goto(live + "/settings")
    page.get_by_label("Library directory").fill(str(base))
    page.locator('[data-pick="directory"]').click()
    dialog = page.locator("dialog.picker")
    dialog.wait_for()
    page.once("dialog", lambda prompt: prompt.accept("Fresh"))
    dialog.get_by_role("button", name="New folder").click()
    expect(dialog.locator(".picker-path")).to_have_text(str(base / "Fresh"))
    assert (base / "Fresh").is_dir()
