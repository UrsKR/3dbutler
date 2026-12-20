"""Step 10a in a real browser: "Open in browser" only in the own window (SPEC-039 WIN-06, Q-214).

The window itself is pywebview's; here a page imitates it by defining `window.pywebview` as pywebview does.
"""

import socket
import threading
import time

import pytest
import uvicorn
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
    library.mkdir()
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def test_hidden_in_the_browser(page, live):
    page.goto(f"{live}/settings")
    expect(page.get_by_role("link", name="Open in browser")).to_be_hidden()


def test_shown_in_the_window(page, live):
    page.add_init_script("window.pywebview = {};")
    page.goto(f"{live}/settings")
    link = page.get_by_role("link", name="Open in browser")
    expect(link).to_be_visible()
    expect(link).to_have_attribute("target", "_blank")
    expect(link).to_have_attribute("href", f"{live}/settings")


def test_shown_after_pywebview_is_ready(page, live):
    page.goto(f"{live}/settings")
    page.evaluate("window.pywebview = {}; window.dispatchEvent(new Event('pywebviewready'))")
    expect(page.get_by_role("link", name="Open in browser")).to_be_visible()
