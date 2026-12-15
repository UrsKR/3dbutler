"""Collapsed record fields in a real browser (SPEC-006 DET-02a, AC-10)."""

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
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Lid holder", id=ID, creator_name="Maker Max")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def test_more_information_on_demand(page, live):
    """AC-10."""
    page.goto(f"{live}/models/{ID}")
    info = page.locator(".record-info")
    expect(info.get_by_text("Maker Max")).to_be_visible()
    for name in ("Metadata fetched", "Thumbnail file", "Added", "Changed", "ID"):
        expect(info.get_by_text(name, exact=True)).to_be_hidden()
    page.get_by_text("More information").click()
    for name in ("Metadata fetched", "Thumbnail file", "Added", "Changed", "ID"):
        expect(info.get_by_text(name, exact=True)).to_be_visible()
    page.reload()
    expect(info.get_by_text("Added", exact=True)).to_be_hidden()
