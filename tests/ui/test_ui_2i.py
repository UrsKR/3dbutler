"""Step 2i in a real browser: renaming with preview (SPEC-001 LIB-14, LIB-14a; SPEC-006 DET-05a; D-1)."""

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
    make_model(library, "Home/Lid rack", id=ID, files=("lid.FCStd", "lid.stl"))
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def test_rename_with_preview(page, live):
    """AC-20, AC-15, AC-6."""
    url, library = live
    page.goto(f"{url}/models/{ID}/edit")
    page.get_by_label("Title", exact=True).fill("Pot Lid Rack")
    page.get_by_role("button", name="Save").click()
    preview = page.locator(".rename-preview")
    expect(preview).to_contain_text("Pot Lid Rack.FCStd")
    expect(preview).to_contain_text("CAD documents")
    assert (library / "Home" / "Lid rack").is_dir()
    preview.get_by_role("button", name="Rename and save").click()  # D-1: the button right below the table
    expect(page).to_have_url(f"{url}/models/{ID}")
    expect(page.get_by_role("heading", name="Pot Lid Rack")).to_be_visible()
    assert sorted(p.name for p in (library / "Home" / "Pot Lid Rack").iterdir()) == [
        "3dbutler.json", "Pot Lid Rack.FCStd", "Pot Lid Rack.stl"]


def test_leaving_after_preview_asks(page, live):
    """D-1, DET-13: the typed title is not saved yet."""
    url, _ = live
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.type), d.dismiss()))
    page.goto(f"{url}/models/{ID}/edit")
    page.get_by_label("Title", exact=True).fill("Pot Lid Rack")
    page.get_by_role("button", name="Save").click()
    expect(page.locator(".rename-preview")).to_be_visible()
    page.get_by_role("link", name="Cancel").click()
    expect(page.get_by_label("Title", exact=True)).to_have_value("Pot Lid Rack")
    assert dialogs == ["beforeunload"]
