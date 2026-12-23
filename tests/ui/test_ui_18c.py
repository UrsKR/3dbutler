"""Step 18c in a real browser: renaming and moving a level (SPEC-048 DEP-08, DEP-09, DEP-13; AC-7, AC-8, AC-11)."""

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
RACK = "9a1e0c6e-0000-4000-8000-000000001841"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Drawers/Handle", id=RACK)
    make_model(library, "Home/Kitchen/Drawers/Knob")
    make_model(library, "Home/Kitchen/Lid rack")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def test_rename_or_move_a_third_level(page, live):
    """AC-11 (DEP-13), AC-7, DEP-09: the page says what will happen; inside itself is refused before saving."""
    url, library = live
    page.goto(f"{url}/?view=grid&cat=Home%2FKitchen%2FDrawers")
    page.get_by_role("link", name="Rename or move Home / Kitchen / Drawers").click()
    field = page.get_by_role("combobox", name="Path")
    status = page.locator("#new_path-status")
    save = page.get_by_role("button", name="Save")
    expect(field).to_have_value("Home / Kitchen / Drawers")
    expect(status).to_have_text("No change.")
    field.fill("Home / Kitchen / Drawer parts")
    expect(status).to_have_text("Renames Drawers to Drawer parts.")
    field.fill("Home / Kitchen / Drawers / Inner")
    expect(status).to_have_text("A level cannot be moved into itself.")
    expect(save).to_be_disabled()
    field.fill("Home / Drawers")
    expect(status).to_have_text("Moves Drawers with 2 models into Home.")
    expect(save).to_be_enabled()
    save.click()
    expect(page.locator(".result-count")).to_contain_text("2 models in Home / Drawers")
    assert (library / "Home" / "Drawers" / "Handle").is_dir()
    assert not (library / "Home" / "Kitchen" / "Drawers").exists()
