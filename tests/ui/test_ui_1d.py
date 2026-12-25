"""Step 1d in a real browser: import folder (SPEC-004 ADD-40 to ADD-47)."""

import socket
import threading
import time

import pytest
import uvicorn
from conftest import STL_BYTES, make_model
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
    make_model(library, "Home/Battery stand", files=("battery.3mf",))
    config = tmp_path / "config"
    save_settings(config, Settings(library, 8765))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture
def source(tmp_path):
    folder = tmp_path / "Downloads" / "Home" / "Kitchen" / "Lid rack"  # Downloads ends the proposal (DEP-12)
    folder.mkdir(parents=True)
    (folder / "lid.stl").write_bytes(STL_BYTES)
    (folder / "notes.txt").write_text("x")
    return folder


def test_import_folder_end_to_end(page, live, source):
    """ADD-40 to ADD-42, ADD-45, ADD-47, AC-9, AC-10."""
    url, library = live
    page.goto(url)
    page.get_by_text("Add", exact=True).click()  # SPEC-005 OVR-17: in the "Add" menu
    page.get_by_role("link", name="Add folder").click()
    dialog = page.get_by_role("dialog", name="Add folder")  # SPEC-061 DLG-30
    dialog.get_by_label("Folder", exact=True).fill(str(source))
    dialog.get_by_role("button", name="Continue").click()
    expect(dialog.get_by_label("Title")).to_have_value("Lid rack")
    expect(dialog.get_by_label("Category", exact=True)).to_have_value("Home / Kitchen")  # SPEC-048 DEP-06
    expect(dialog.locator(".import-files")).to_contain_text("lid.stl")
    expect(dialog.locator(".import-files")).to_contain_text("notes.txt")
    expect(dialog.get_by_text("Existing: Home. New: Kitchen.")).to_be_visible()  # DEP-13

    dialog.get_by_label("Category", exact=True).fill("Home")
    expect(dialog.locator(".import-target")).to_contain_text(str(library / "Home" / "Lid rack"))

    dialog.get_by_role("button", name="Add folder").click()
    expect(page.get_by_role("heading", name="Lid rack")).to_be_visible()
    assert (library / "Home" / "Lid rack" / "lid.stl").exists()
    page.goto(url)
    expect(page.locator(".model-card")).to_have_count(2)


def test_choose_button_fills_path(page, live, source):
    """ADD-40: the path picker starts at the typed path and fills the folder field."""
    url, _ = live
    page.goto(url + "/models/import-folder")
    page.get_by_label("Folder", exact=True).fill(str(source.parent))
    page.get_by_role("button", name="Choose ...").click()
    dialog = page.locator("dialog.picker")
    expect(dialog.locator(".picker-path")).to_have_text(str(source.parent))
    dialog.get_by_role("button", name="Lid rack").click()
    expect(dialog.locator(".picker-path")).to_have_text(str(source))
    dialog.get_by_role("button", name="Choose this folder").click()
    expect(dialog).to_have_count(0)
    expect(page.locator("[data-chosen-folder]")).to_have_text(str(source))  # SPEC-061 DLG-30: continues at once
    expect(page.get_by_label("Title")).to_have_value("Lid rack")


def test_refusal_is_shown(page, live, tmp_path):
    """ADD-46, AC-13."""
    url, library = live
    page.goto(url + "/models/import-folder")
    page.get_by_label("Folder", exact=True).fill(str(library))
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_role("alert")).to_contain_text("inside the library")
