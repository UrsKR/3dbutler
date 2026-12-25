"""Steps 20e and 20f in a real browser: "What is this folder?" and details in "Add folder" (SPEC-050 CLN-10, CLN-14,
CLN-15, CLN-17, CLN-18)."""

import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from conftest import SIDECAR, STL_BYTES, make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"20e-{name}.png", full_page=True)


def models(root):
    return sorted(p.parent.relative_to(root).as_posix() for p in root.rglob(SIDECAR))


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    library.mkdir()
    source = tmp_path / "Downloads"
    for name in ("Dragon/STL/d.stl", "Dragon/Supported/d.stl", "Box/box.3mf", "Box/Lid/lid.stl", "Bundle/cat.stl",
                 "Bundle/dog.stl", "Bundle/readme.txt", "Lamp/lamp.stl"):
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_bytes(STL_BYTES)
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
    yield f"http://127.0.0.1:{port}", library, source
    server.should_exit = True
    thread.join(timeout=5)


def open_import(page, base, path):
    page.goto(f"{base}/models/import-folder")
    page.get_by_label("Folder", exact=True).fill(str(path))
    page.get_by_role("button", name="Continue").click()


def test_piece_by_piece(page, live):
    """AC-10."""
    base, library, source = live
    open_import(page, base, source)
    expect(page.get_by_role("heading", name="4 folders found")).to_be_visible()
    expect(page.get_by_text("Models can be split or combined later")).to_have_count(1)
    expect(page.get_by_text("cat, dog")).to_be_hidden()
    page.get_by_label("What Bundle becomes").select_option("Several unrelated models")
    expect(page.get_by_text("cat, dog")).to_be_visible()  # without loading the page again
    page.get_by_label("Import Lamp").uncheck()
    shot(page, "list")
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    expect(page.get_by_role("heading", name="2 folders left")).to_be_visible()
    assert models(library) == ["Bundle/cat", "Bundle/dog", "Dragon"]
    expect(page.get_by_label("Import Lamp")).not_to_be_checked()
    shot(page, "left")
    page.get_by_label("What Box becomes").select_option("Do not import")
    page.get_by_label("Import Lamp").check()
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_text("1 model was imported")).to_be_visible()
    expect(page.get_by_role("button", name="Import selected folders")).to_have_count(0)
    assert models(library) == ["Bundle/cat", "Bundle/dog", "Dragon", "Lamp"]


def test_the_folder_itself(page, live):
    """AC-11."""
    base, library, source = live
    open_import(page, base, source / "Box")
    expect(page.get_by_role("group", name="What is this folder?")).to_be_visible()
    shot(page, "chosen")
    page.get_by_role("button", name="Add folder").click()
    expect(page.get_by_role("alert")).to_contain_text("Please choose what the folder is.")
    page.get_by_label("Category", exact=True).fill("Home")
    page.get_by_role("radio", name="Several unrelated models").check()
    page.get_by_role("button", name="Add folder").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    assert models(library) == ["Home/Box/Lid", "Home/Box/box"]


def test_details_are_taken_over(page, live):
    """AC-14, Q-350, Q-351."""
    base, _, source = live
    make_model(source, "Clamp", title="Table clamp", creator_name="Ann", keywords=["tool"])
    make_model(source, "Elf/STL", creator_name="Ann", license="CC0")
    make_model(source, "Elf/3MF", creator_name="Bob")
    open_import(page, base, source)
    expect(page.get_by_text("Brings 3D Butler details along")).to_have_count(2)
    expect(page.get_by_text("Not taken over: the creator")).to_be_visible()
    shot(page, "details")
    page.get_by_label("Import Box").uncheck()
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_text("2 with their details")).to_be_visible()
    expect(page.get_by_text("Details that were not taken over:")).to_be_visible()
    shot(page, "details-result")
    page.goto(base)
    page.get_by_role("link", name="Table clamp").first.click()
    expect(page.get_by_text("Ann").first).to_be_visible()
