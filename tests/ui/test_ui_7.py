"""Step 7 in a real browser: own creations (SPEC-031 AC-3, AC-4, AC-7)."""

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
TRAY = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Desk Tray", id=TRAY, creator_name="Own creation")
    make_model(library, "Home/Hook", creator_name="Maker Max")
    make_model(library, "Home/Clip")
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


def test_filter_and_icon(page, live):
    """AC-4, AC-7: the filter shows only the own creation; its card shows the icon, visible and named."""
    page.goto(f"{live}/?view=grid")
    expect(page.locator(".model-card")).to_have_count(3)
    page.locator(".own-filter").get_by_role("link", name="Own creations").click()
    expect(page.locator(".model-card")).to_have_count(1)
    card = page.locator(".model-card")
    expect(card).to_contain_text("Desk Tray")
    icon = card.get_by_role("img", name="Own creation")
    expect(icon).to_be_visible()
    box = icon.bounding_box()
    assert 10 <= box["width"] <= 24 and 10 <= box["height"] <= 24  # a small icon


def test_creator_suggestion(page, live):
    """AC-3: typing "Own" in the creator field offers "Own creation" (datalist)."""
    page.goto(f"{live}/models/{TRAY}")
    page.get_by_role("button", name="Edit creator of Desk Tray").click()
    creator = page.locator(".field-panel input")
    expect(creator).to_have_attribute("list", "creator-list")
    expect(page.locator("#creator-list option")).to_have_attribute("value", "Own creation")


BASELINE = """icon => {
    const probe = document.createElement('span');
    probe.style.cssText = 'display:inline-block;width:0;height:0;vertical-align:baseline';
    icon.parentElement.insertBefore(probe, icon);
    const baseline = probe.getBoundingClientRect().top;
    probe.remove();
    return {baseline, bottom: icon.getBoundingClientRect().bottom};
}"""


@pytest.mark.parametrize("view", ["grid", "list"])
def test_icon_stays_above_the_baseline(page, live, view):
    """OWN-05 (user, 2026-12-17): the icon does not reach below the letters' baseline."""
    page.goto(f"{live}/?view={view}")
    found = page.locator(f'[data-model-id="{TRAY}"] .own-icon').evaluate(BASELINE)
    assert found["bottom"] <= found["baseline"] + 0.5
