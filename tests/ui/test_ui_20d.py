"""Step 20d in a real browser: combining models and the list in the settings (SPEC-050 CLN-06, CLN-12, CLN-13)."""

import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"20d-{name}.png", full_page=True)


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Dragon/STL", files=("dragon.stl", "wing.stl"), creator_name="Ann", keywords=["red"],
               file_info={"wing.stl": {"part_name": "Wing"}}, license="CC0")
    make_model(library, "Dragon/Supported", files=("dragon.stl",), creator_name="Bob", keywords=["big"])
    make_model(library, "Elf/3MF")
    make_model(library, "Elf/STL")
    make_model(library, "Robot/Left arm")
    make_model(library, "Robot/Right arm")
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
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def test_combine_and_keep_separate(page, live):
    base, library = live
    page.goto(base)
    page.get_by_role("link", name="Sort folders").click()
    expect(page.get_by_role("heading", name="Do these belong together?")).to_be_visible()
    shot(page, "question")
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_role("heading", name="Combine into one model")).to_be_visible()
    shot(page, "combine")
    page.get_by_role("button", name="Combine").click()  # the browser asks for the creator first
    expect(page.get_by_role("heading", name="Combine into one model")).to_be_visible()
    page.get_by_role("radio", name="Bob").check()
    page.get_by_role("button", name="Combine").click()
    expect(page.get_by_text("Dragon is one model now.")).to_be_visible()
    assert read_sidecar(library / "Dragon").creator_name == "Bob"

    page.get_by_role("radio", name="Keep them separate").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("The models in Elf stay separate. You can change this in the settings.")).to_be_visible()
    page.get_by_role("link", name="Settings").click()
    expect(page.get_by_role("heading", name="Models kept separate")).to_be_visible()
    shot(page, "settings")
    page.get_by_role("button", name="Ask again about Elf").click()
    expect(page.get_by_role("heading", name="Models kept separate")).to_have_count(0)
    expect(page.get_by_text("1 folder needs an answer.")).to_be_visible()


def test_combine_by_hand(page, live):
    base, library = live
    page.goto(base)
    expect(page.get_by_role("link", name="Combine into one model")).to_have_count(0)
    page.get_by_role("link", name="Robot").first.click()
    link = page.get_by_role("link", name="Combine into one model")
    expect(link).to_be_visible()
    shot(page, "overview")
    link.click()
    page.get_by_role("link", name="Cancel").click()
    link.click()
    page.get_by_role("button", name="Combine").click()
    expect(page.get_by_role("heading", name="Robot", exact=True)).to_be_visible()
    shot(page, "model")
    assert (library / "Robot" / "Left arm" / "model.stl").is_file()
