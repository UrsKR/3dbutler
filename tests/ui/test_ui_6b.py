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
SDFL_ID = "1b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=ID, license="CC BY-NC 4.0")
    make_model(library, "Home/Clip", id=SDFL_ID, creator_name="Ann", license="Standard Digital File License",
               source_urls=["https://makerworld.com/en/models/1"])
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
    """AC-3: the details page and the license field with a recognised license make no request outside the machine."""
    hosts = set()
    page.on("request", lambda request: hosts.add(urlparse(request.url).hostname))
    page.goto(f"{live}/models/{ID}")
    expect(page.get_by_role("link", name="CC BY-NC 4.0")).to_have_attribute(
        "href", "https://creativecommons.org/licenses/by-nc/4.0/")
    # AC-10, AC-13: the bundled button is loaded and drawn
    button = page.locator("img.license-button")
    expect(button).to_be_visible()
    assert button.evaluate("img => img.complete && img.naturalWidth > 0")
    # AC-14: right of the Creator and License values; the License row is no taller than the Creator row
    creator = page.locator("dt", has_text="Creator").bounding_box()
    license_label = page.locator("dt", has_text="License").bounding_box()
    box = button.bounding_box()
    license_value = page.get_by_role("link", name="CC BY-NC 4.0").bounding_box()
    assert abs(license_label["height"] - creator["height"]) < 1
    assert box["x"] > license_value["x"] + license_value["width"]
    values = page.locator("dd.beside-badge")
    right = max(values.nth(i).evaluate("dd => { const r = document.createRange(); r.selectNodeContents(dd);"
                                       " return r.getBoundingClientRect().right; }") for i in range(2))
    assert box["x"] - right < 30  # directly after the longer value (column gap 1.5rem)
    assert box["y"] < license_label["y"] and box["y"] + box["height"] > license_label["y"]  # spans both rows
    page.get_by_role("button", name="Edit license of").click()
    page.locator(".field-panel input").fill("CC BY")
    assert hosts == {"127.0.0.1"}


def test_note_below_the_button(page, live):
    """AC-14 (LCS-14): the note runs below the button and does not push it to the right."""
    page.goto(f"{live}/models/{SDFL_ID}")
    button = page.locator("img.license-button").bounding_box()
    name = page.locator("dd.beside-badge", has_text="Standard Digital File License").evaluate(
        "dd => { const r = document.createRange(); r.selectNodeContents(dd); return r.getBoundingClientRect().right; }")
    note = page.get_by_text("Terms set by the foundry").bounding_box()
    assert 0 < button["x"] - name < 30
    assert note["y"] >= button["y"] + button["height"]
