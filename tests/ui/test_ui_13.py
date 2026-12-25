"""What's new in a real browser (SPEC-055 NEW-01, NEW-02, NEW-06; AC-1, AC-5)."""

import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

import threedbutler
from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e13"
TITLE = f"What's new in 3D Butler {threedbutler.__version__}"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=ID)
    config = tmp_path / "config"
    save_settings(config, Settings(library, last_seen_version="1.0.0"))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", config
    server.should_exit = True
    thread.join(timeout=5)


def test_dialog_once_after_an_update(page, live):
    """AC-1: a modal dialog; closing it keeps the page and it does not come back."""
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
    """AC-5: from the footer (user, 2026-12-23)."""
    url, _ = live
    page.goto(f"{url}/whats-new")  # no dialog on the history itself
    expect(page.get_by_role("dialog", name=TITLE)).to_have_count(0)
    page.goto(f"{url}/settings")
    page.get_by_role("dialog", name=TITLE).get_by_role("button", name="Close").click()
    page.locator("footer").get_by_role("link", name="What's new").click()
    expect(page.get_by_role("dialog", name="What's new", exact=True)).to_be_visible()  # SPEC-061 DLG-01
    expect(page.get_by_role("heading", name="3D Butler 1.0.0")).to_be_visible()
