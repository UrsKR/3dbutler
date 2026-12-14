"""Step 2b in a real browser: details page (DET-01, DET-04, DET-06, DET-10)."""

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
    make_model(library, "Home/Kitchen/Lid holder", files=("lid.FCStd", "lid.stl", "info.pdf"),
               description="Line 1\nLine 2", source_urls=["https://www.printables.com/model/1"])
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


def test_details_page(page, live):
    """DET-01, DET-04, DET-10, DET-06."""
    page.goto(live)
    page.locator(".model-card").first.click()
    expect(page.get_by_role("heading", name="Lid holder", level=1)).to_be_visible()
    expect(page.get_by_role("heading", name="CAD files")).to_be_visible()
    expect(page.get_by_role("heading", name="Printable files")).to_be_visible()
    expect(page.get_by_role("heading", name="Other files")).to_be_visible()

    description = page.locator(".description")
    assert description.inner_text() == "Line 1\nLine 2"
    assert description.evaluate("e => getComputedStyle(e).whiteSpace") in ("pre-wrap", "pre-line")

    link = page.get_by_role("link", name="https://www.printables.com/model/1")
    expect(link).to_have_attribute("target", "_blank")

    page.locator(".location").get_by_role("link", name="Kitchen").click()
    expect(page.locator(".model-card")).to_have_count(1)
