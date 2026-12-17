"""Step 6b in a real browser: the license link opens nothing by itself (SPEC-036 AC-3, LCS-02; buttons AC-10, AC-13)."""

import socket
import threading
import time
from urllib.parse import urlparse

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=ID, license="CC BY-NC 4.0")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config, cache_dir=tmp_path / "cache"), host="127.0.0.1",
                                           port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def test_license_link_without_requests(page, live):
    """AC-3: the details and edit pages with a recognised license make no request outside the machine."""
    hosts = set()
    page.on("request", lambda request: hosts.add(urlparse(request.url).hostname))
    page.goto(f"{live}/models/{ID}")
    expect(page.get_by_role("link", name="CC BY-NC 4.0")).to_have_attribute(
        "href", "https://creativecommons.org/licenses/by-nc/4.0/")
    # AC-10, AC-13: the bundled button is loaded and drawn
    button = page.locator("img.license-button")
    expect(button).to_be_visible()
    assert button.evaluate("img => img.complete && img.naturalWidth > 0")
    page.goto(f"{live}/models/{ID}/edit")
    page.locator("#license").fill("CC BY")
    assert hosts == {"127.0.0.1"}
