"""What the view says if a file cannot be shown (specs/areas/previews.md): version 1.4.8 (Q-458, Q-459)."""

import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from meshes import binary_stl
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8eb1"
NO_OBJECTS = "the file contains no objects"
NOT_STL = "it is not a readable STL file"


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    directory = make_model(library, "Hook", id=HOOK, files=())
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(config, cache_dir=tmp_path / "cache"), host="127.0.0.1",
                                           port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", directory
    server.should_exit = True
    thread.join(timeout=5)


def message(page):
    expect(page.locator(".viewer")).to_have_attribute("data-state", "error", timeout=15000)
    return page.locator(".viewer-status")


@pytest.mark.parametrize(("content", "reason"), [
    (b"", NOT_STL), (b"This is no model at all, but a text. " * 5, NOT_STL), (b"x" * 80 + b"\2\0\0\0" + b"\0" * 60, NOT_STL),
    (b"x" * 80 + b"\0\0\0\0", NO_OBJECTS), (b"solid nothing\nendsolid nothing\n" + b" " * 80, NO_OBJECTS)])
def test_the_reason_in_plain_words(page, live, content, reason):
    """AC-PRV-10: for STL files; the card keeps the neutral picture."""
    url, directory = live
    (directory / "t.stl").write_bytes(content)
    page.goto(f"{url}/models/{HOOK}")
    expect(message(page)).to_have_text(f"t.stl could not be shown: {reason}.")
    with page.expect_console_message(lambda m: "no thumbnail for" in m.text):
        page.goto(url)
    expect(page.locator(".thumbnail")).to_have_class("thumbnail placeholder")


def test_without_3d_in_the_browser(page, live):
    """AC-PRV-11."""
    url, directory = live
    binary_stl(directory / "cube.stl")
    page.add_init_script("""const original = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function (kind, ...rest) {
          return kind.startsWith("webgl") ? null : original.call(this, kind, ...rest); };""")
    page.goto(f"{url}/models/{HOOK}")
    expect(message(page)).to_have_text("cube.stl could not be shown: this browser cannot show 3D views.")


def test_without_an_answer(page, live):
    """IMG-06: 3D Butler was quit meanwhile."""
    url, directory = live
    binary_stl(directory / "cube.stl")
    page.route("**/files/cube.stl", lambda route: route.abort())
    page.goto(f"{url}/models/{HOOK}")
    expect(message(page)).to_have_text("cube.stl could not be shown: 3D Butler did not answer.")


def test_a_damaged_image(page, live):
    url, directory = live
    (directory / "p.png").write_bytes(b"no image")
    page.goto(f"{url}/models/{HOOK}")
    expect(page.locator(".viewer-status")).to_have_text("p.png could not be shown: it is not a readable image.")
