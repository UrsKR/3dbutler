"""Step 22a in a real browser: the first start with the dialog and the sample model (SPEC-052)."""

import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
HEADING = "How your library is organized"


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"22a-{name}.png")


@pytest.fixture
def live(tmp_path):
    """No settings yet."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    app = create_app(tmp_path / "config", cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def test_first_start(page, live, tmp_path):
    """AC-1, AC-4, AC-5."""
    page.goto(live)
    shot(page, "setup")
    page.get_by_label("Library directory").fill(str(tmp_path / "Models"))
    page.get_by_role("button", name="Save").click()
    box = page.get_by_role("complementary", name=HEADING)
    expect(box).to_contain_text("We added a sample model, 3DBenchy")
    expect(box.get_by_role("button", name="Close")).to_be_in_viewport(ratio=1)
    lit = "e => getComputedStyle(e).boxShadow !== 'none'"
    places = page.locator(".categories, .keyword-filter")
    assert all(place.evaluate(lit) for place in places.all())
    shot(page, "box")
    page.locator(".keyword-filter").get_by_role("link", name="sample").click()  # the page can be used, the box stays
    expect(page).to_have_url(f"{live}/?kw=sample")
    expect(box).to_be_visible()
    page.keyboard.press("Escape")
    expect(box).to_be_hidden()
    assert not any(place.evaluate(lit) for place in places.all())
    page.goto(live)
    expect(page.locator(".model-card")).to_have_count(1)
    expect(box).to_be_hidden()
    page.get_by_role("link", name="3DBenchy").first.click()
    expect(page.locator(".viewer")).to_have_attribute("data-state", "ready", timeout=20000)
    expect(page.locator(".dimensions")).to_contain_text("60 × 31 × 48 mm")


def test_from_the_footer(page, live, tmp_path):
    """AC-2, AC-6."""
    make_model(tmp_path / "Models", "Home/Hook")
    page.goto(live)
    box = page.get_by_role("complementary", name=HEADING)
    page.get_by_label("Library directory").fill(str(tmp_path / "Models"))
    page.get_by_role("button", name="Save").click()
    expect(box).not_to_contain_text("3DBenchy")
    box.get_by_role("button", name="Close").click()
    page.goto(f"{live}/?q=hook")
    page.set_viewport_size({"width": 420, "height": 420})
    page.get_by_role("link", name="How this page works").click()
    expect(box).to_be_visible()
    assert page.evaluate("scrollY") == 0
    assert box.evaluate("d => d.scrollWidth <= d.clientWidth")
    bar = page.locator(".topbar").bounding_box()
    assert box.bounding_box()["y"] >= bar["y"] + bar["height"]
    expect(box.get_by_role("button", name="Close")).to_be_in_viewport(ratio=1)
    shot(page, "narrow")
    box.get_by_role("button", name="Close").click()
    expect(box).to_be_hidden()
    expect(page).to_have_url(f"{live}/?q=hook")
