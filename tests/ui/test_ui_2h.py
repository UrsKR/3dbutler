"""Step 2h in a real browser: moving a model (SPEC-017 CAT-04, CAT-05; DET-14)."""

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
    make_model(library, "Home/Kitchen/Lid rack", id=ID)
    make_model(library, "Garden/Hose clip")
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


def test_move_model(page, live):
    """SPEC-017 AC-3, AC-6."""
    url, library = live
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("button", name="Change category of Lid rack").click()  # SPEC-048 DEP-16
    page.get_by_label("Path", exact=True).fill("garden / Tools")  # SPEC-048 DEP-06
    page.get_by_role("button", name="Save").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    expect(page.get_by_role("navigation", name="Location").get_by_role("link")).to_have_text(["Garden", "Tools"])
    assert (library / "Garden" / "Tools" / "Lid rack").is_dir()
    assert not (library / "Home").exists()
    page.goto(url)
    expect(page.locator(".categories")).not_to_contain_text("Home")
