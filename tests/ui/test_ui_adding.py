"""Adding and importing in a real browser (specs/areas/adding.md): the corrections of version 1.4.3."""

import socket
import threading
import time

import pytest
import uvicorn
from conftest import STL_BYTES
from playwright.sync_api import expect

from threedbutler import importer
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    library.mkdir()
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
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def test_quit_asks_differently_during_an_import(page, live, tmp_path, monkeypatch):
    """AC-ADD-30: also on a page that was opened before the import."""
    source = tmp_path / "Downloads"
    for name in ("Hook", "Pot"):
        (source / name).mkdir(parents=True)
        (source / name / "model.stl").write_bytes(STL_BYTES)
    go_on, original = threading.Event(), importer.shutil.copyfileobj

    def copy(*args, **kwargs):
        go_on.wait(20)
        original(*args, **kwargs)

    monkeypatch.setattr(importer.shutil, "copyfileobj", copy)
    page.goto(live)
    other = page.context.new_page()
    other.goto(f"{live}/models/import-folder?path={source}")
    other.get_by_role("button", name="Import selected folders").click()
    expect(other.get_by_text("Importing:")).to_be_visible()

    page.get_by_role("button", name="Quit 3D Butler").click()
    box = page.get_by_role("dialog")
    expect(box).to_contain_text("An import is running. Quit anyway?")
    box.get_by_role("button", name="Cancel").click()
    go_on.set()
    expect(other.get_by_role("heading", name="Import finished")).to_be_visible()
    page.get_by_role("button", name="Quit 3D Butler").click()
    expect(page.get_by_role("dialog")).to_contain_text("Quit 3D Butler?")


def test_files_of_3d_butler_are_refused_and_the_input_stays(page, live):
    """AC-ADD-32."""
    page.goto(live)
    page.goto(f"{live}/models/new")
    page.locator("input[type=file]").set_input_files([
        {"name": "clip.stl", "mimeType": "model/stl", "buffer": STL_BYTES},
        {"name": "3dbutler-ignore.json", "mimeType": "application/json", "buffer": b"{}"}])
    page.get_by_role("button", name="Add model").last.click()
    expect(page.get_by_role("alert").first).to_contain_text("3dbutler-ignore.json")
    expect(page.locator("#title")).to_have_value("clip")
