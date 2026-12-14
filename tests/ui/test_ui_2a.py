"""Step 2a in a real browser: filters keep a typed search (OVR-04, P-02, AC-2a)."""

import re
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
    make_model(library, "Home/Study/Cable Clip", files=("clip.FCStd", "clip.stl"), keywords=["desk"])
    make_model(library, "Home/Paper Clip", files=("paper.3mf",), keywords=["desk"])
    make_model(library, "Home/Battery holder", files=("battery.3mf",), keywords=["desk"])
    make_model(library, "Garden Clip", files=("garden.stl",))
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


def titles(page):
    return sorted(page.locator(".model-card .title, .model-row .title").all_inner_texts())


def type_search(page, text):
    page.get_by_role("searchbox").press_sequentially(text)
    expect(page).to_have_url(re.compile(r"q=" + text))


def test_category_keeps_typed_search(page, live):
    """AC-2a."""
    page.goto(live)
    type_search(page, "clip")
    page.locator("nav.categories").get_by_role("link", name=re.compile(r"^Home")).click()
    expect(page.locator(".model-card")).to_have_count(2)
    assert titles(page) == ["Cable Clip", "Paper Clip"]
    expect(page.get_by_role("searchbox")).to_have_value("clip")


def test_keyword_keeps_typed_search(page, live):
    page.goto(live)
    type_search(page, "paper")
    page.locator("nav.keyword-filter").get_by_role("link", name=re.compile(r"^desk")).click()
    expect(page.locator(".model-card")).to_have_count(1)
    expect(page.get_by_role("searchbox")).to_have_value("paper")


def test_file_type_keeps_typed_search(page, live):
    page.goto(live)
    type_search(page, "clip")
    page.locator("nav.filetype-filter").get_by_role("link", name=re.compile(r"^STL")).click()
    expect(page.locator(".model-card")).to_have_count(2)
    assert titles(page) == ["Cable Clip", "Garden Clip"]
    expect(page.get_by_role("searchbox")).to_have_value("clip")


def test_cleared_search_is_not_restored(page, live):
    """Clearing the field and then filtering shows all models of the category."""
    page.goto(live + "/?q=clip")
    page.get_by_role("searchbox").fill("")
    page.locator("nav.categories").get_by_role("link", name=re.compile(r"^Home")).click()
    expect(page.locator(".model-card")).to_have_count(3)
    expect(page.get_by_role("searchbox")).to_have_value("")
