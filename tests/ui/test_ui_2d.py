"""Steps 2d and 2e in a real browser: keyword chips (KEY-04) and renaming (KEY-06)."""

import json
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
    make_model(library, "Home/Kitchen/Lid holder", id=ID, keywords=["gift", "old"])
    make_model(library, "Home/Desk organizer", keywords=["desk"])
    config = tmp_path / "config"
    save_settings(config, Settings(library, None, 8765))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def keywords_of(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))["keywords"]


def test_keyword_chips(page, live):
    """KEY-04: remove a chip, add with Enter and with a comma, text left over is saved too."""
    url, library = live
    page.goto(f"{url}/models/{ID}/edit")
    chips = page.locator(".keyword-editor")
    expect(chips.locator(".chip.category")).to_have_text("Home")
    expect(chips.locator(".chip.category button")).to_have_count(0)
    chips.get_by_role("button", name="Remove old").click()
    field = page.get_by_label("Add keywords")
    field.fill("DESK")
    field.press("Enter")
    expect(chips.locator(".chip.keyword")).to_have_count(2)
    expect(page).to_have_url(f"{url}/models/{ID}/edit")  # Enter does not submit the form
    field.press_sequentially("lamp,")
    expect(chips.locator(".chip.keyword")).to_have_count(3)
    field.fill("shelf")
    page.get_by_role("button", name="Save").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    assert keywords_of(library / "Home" / "Kitchen" / "Lid holder") == ["gift", "desk", "lamp", "shelf"]


def test_rename_on_keywords_page(page, live):
    """KEY-06."""
    url, library = live
    page.goto(url)
    page.get_by_role("link", name="All keywords").click()
    row = page.locator("tr", has_text="gift")
    row.get_by_label("New name for gift").fill("present")
    row.get_by_role("button", name="Rename").click()
    expect(page.get_by_role("status")).to_contain_text("1 model")
    assert keywords_of(library / "Home" / "Kitchen" / "Lid holder") == ["present", "old"]
