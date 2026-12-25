"""Step 20c in a real browser: sorting unclear folders (SPEC-050 AC-1, AC-2, AC-4, AC-7)."""

import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from conftest import STL_BYTES, make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"20c-{name}.png", full_page=True)


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    for name in ("Box/box.3mf", "Box/Lid/lid.stl", "Crate/crate.3mf", "Crate/Lid/lid.stl", "Crate/Hinge/hinge.stl",
                 "Dragon/STL/dragon.stl", "Dragon/Supported/dragon.stl", "Set/a.stl", "Set/b.stl", "Set/Base/base.stl",
                 "Tin/tin.stl", "Tin/Lid/lid.stl"):
        (library / name).parent.mkdir(parents=True, exist_ok=True)
        (library / name).write_bytes(STL_BYTES)
    make_model(library, "Vase", keywords=["home"])
    make_model(library, "Vase/Insert", keywords=["small"])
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


def test_sort_folders(page, live):
    base, library = live
    page.goto(base)
    page.get_by_role("button", name="Rescan library").click()
    expect(page.get_by_text("not sure about 6 folders.")).to_be_visible()
    shot(page, "overview")
    page.get_by_role("link", name="Tell it what").click()

    expect(page.get_by_text("Folder 1 of 6")).to_be_visible()
    expect(page.locator("input[name=answer]:checked")).to_have_count(0)
    shot(page, "question")
    page.get_by_role("radio", name="One model").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("Box is one model now.")).to_be_visible()

    expect(page.locator(".sort-folder code")).to_have_text("Crate")
    page.get_by_role("link", name="Later").click()
    expect(page.locator(".sort-folder code")).to_have_text("Dragon")
    expect(page.get_by_role("radio", name="One model")).to_be_checked()
    page.get_by_role("button", name="Continue").click()

    expect(page.locator(".sort-folder code")).to_have_text("Set")
    page.get_by_role("radio", name="Several unrelated models").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.locator(".split-model")).to_have_count(2)
    page.get_by_role("link", name="By first word").click()
    expect(page.locator(".split-model")).to_have_count(2)
    shot(page, "split")
    page.get_by_role("link", name="Cancel").click()
    expect(page.locator(".sort-folder code")).to_have_text("Set")
    page.get_by_role("radio", name="Several unrelated models").check()
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("button", name="Split", exact=True).click()
    assert (library / "Set" / "a" / "a.stl").is_file()

    page.get_by_role("link", name="Later").click()  # Tin
    expect(page.locator(".sort-folder code")).to_have_text("Vase")
    shot(page, "inner")
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("The details of this model are lost")).to_contain_text("Insert")
    shot(page, "loss")
    page.get_by_role("button", name="Make it one model").click()
    expect(page.get_by_text("still not sure about 2 folders.")).to_be_visible()
    page.get_by_role("link", name="Start again").click()
    page.get_by_role("radio", name="Ignore and don't ask again").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.locator(".sort-folder code")).to_have_text("Tin")
    page.get_by_role("radio", name="One model").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("knows what all folders are.")).to_be_visible()
    shot(page, "end")
    page.get_by_role("link", name="Settings").click()
    page.get_by_role("button", name="Ask again about Crate").click()
    page.get_by_role("link", name="Tell it what").click()
    expect(page.locator(".sort-folder code")).to_have_text("Crate")
