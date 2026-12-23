"""Step 18b in a real browser: the path field says what saving will do (SPEC-048 DEP-06, DEP-13; AC-5, AC-6)."""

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
RACK = "9a1e0c6e-0000-4000-8000-000000001821"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=RACK)
    make_model(library, "Home/Kitchen/Pot stand")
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


def test_move_page_describes_the_path_while_typing(page, live):
    """AC-6 (DEP-07, DEP-13): existing levels in their spelling; a refused path disables the button."""
    url, library = live
    page.goto(f"{url}/models/{RACK}/move")
    field = page.get_by_role("combobox", name="Category")
    status = page.locator("#category-status")
    move = page.get_by_role("button", name="Move", exact=True)
    expect(status).to_have_text("Existing: Home / Kitchen.")
    field.fill("home / kitchen / Lids")
    expect(status).to_have_text("Existing: Home / Kitchen. New: Lids.")
    field.fill("Home / Kitchen / Pot stand")
    expect(status).to_have_text("Home / Kitchen / Pot stand is a model folder, not a category.")
    expect(move).to_be_disabled()
    field.fill("Home //Lids")
    expect(status).to_contain_text("empty level")
    expect(move).to_be_disabled()
    field.fill("home / kitchen / Lids")
    expect(move).to_be_enabled()
    move.click()
    expect(page.locator(".location")).to_contain_text("Home / Kitchen / Lids")
    assert (library / "Home" / "Kitchen" / "Lids" / "Lid rack").is_dir()  # AC-5


def test_new_model_page_describes_the_path(page, live):
    """DEP-06, DEP-13 on New model: new levels are named as new."""
    url, _ = live
    page.goto(f"{url}/models/new")
    page.get_by_role("combobox", name="Category").fill("Garden / Tools")
    expect(page.locator("#category-status")).to_have_text("New: Garden / Tools.")
    expect(page.get_by_role("button", name="Create model")).to_be_enabled()
