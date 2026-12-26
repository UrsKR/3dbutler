"""Step 23c in a real browser: "Add folder" as a dialog (SPEC-061 AC-30 to AC-36)."""

import json
import os
import re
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
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e45"
CONFIRM = "ControlOrMeta+Enter"


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"23c-{name}.png")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    group = library / "Home" / "Shelf"
    group.mkdir(parents=True)
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (group / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    make_model(library, "Home/Shelf/Hook")
    source = tmp_path / "Downloads"
    for rel in ("Kitchen/Lid rack/lid.stl", "Kitchen/Lid rack/notes.txt", "Kitchen/Pot/pot.stl",
                "Box/box.stl", "Box/Lid/lid.stl"):
        (source / rel).parent.mkdir(parents=True, exist_ok=True)
        (source / rel).write_bytes(STL_BYTES)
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


def open_folder(page, url):
    page.goto(url)
    page.get_by_text("Add", exact=True).click()
    page.get_by_role("link", name="Add folder").click()
    dialog = page.get_by_role("dialog", name="Add folder")
    expect(dialog).to_be_visible()
    return dialog


def type_path(dialog, path):
    dialog.get_by_label("Folder", exact=True).fill(str(path))
    dialog.page.keyboard.press(CONFIRM)


def test_choosing_continues_at_once(page, live):
    """AC-30, DLG-30, DLG-31: also when another folder is chosen afterwards."""
    url, library, source = live
    dialog = open_folder(page, url)
    shot(page, "first")
    dialog.get_by_label("Folder", exact=True).fill(str(source / "Kitchen"))
    dialog.get_by_role("button", name="Choose ...").click()
    picker = page.locator("dialog.picker")
    picker.get_by_role("button", name="Pot").click()
    expect(picker.locator(".picker-path")).to_have_text(str(source / "Kitchen/Pot"))
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_label("Title")).to_have_value("Pot")
    dialog.get_by_label("Title").fill("My pot")
    dialog.get_by_role("button", name="Choose another ...").click()
    picker.get_by_role("button", name="Up", exact=True).click()
    picker.get_by_role("button", name="Lid rack").click()
    expect(picker.locator(".picker-path")).to_have_text(str(source / "Kitchen/Lid rack"))
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_label("Title")).to_have_value("Lid rack")
    expect(dialog.get_by_label("Category", exact=True)).to_have_value("Kitchen")
    expect(dialog.locator(".import-files")).to_be_hidden()
    shot(page, "one-model")
    dialog.get_by_text("2 files").click()
    expect(dialog.locator(".import-files")).to_be_visible()
    page.keyboard.press(CONFIRM)
    page.wait_for_url(re.compile("/models/[0-9a-f-]+$"))
    expect(page.locator("h1")).to_have_text("Lid rack")
    assert (library / "Kitchen/Lid rack/notes.txt").is_file()


def test_the_hint_follows(page, live):
    """AC-31 in "Add folder"."""
    url, library, source = live
    make_model(library, "Kitchen/Lid rack")
    dialog = open_folder(page, url)
    type_path(dialog, source / "Kitchen/Lid rack")
    hint = dialog.locator("[data-name-hint]")
    expect(hint).to_have_text("The folder will be called “Lid rack (2)”, because “Lid rack” already exists.")
    shot(page, "name-taken")
    dialog.get_by_label("Title").fill("Lid holder")
    expect(hint).to_be_empty()
    dialog.get_by_label("Title").fill("Lid rack")
    expect(hint).to_contain_text("Lid rack (2)")
    dialog.get_by_label("Category", exact=True).fill("Home")
    expect(hint).to_be_empty()


def test_the_hint_in_add_model(page, live):
    """AC-31 in "Add model": also for a title proposed from the files."""
    url, library, source = live
    make_model(library, "lid")
    page.goto(url)
    page.get_by_text("Add", exact=True).click()
    page.get_by_role("link", name="Add model").click()
    dialog = page.get_by_role("dialog", name="Add model")
    dialog.get_by_label("Files", exact=True).set_input_files(source / "Kitchen/Lid rack/lid.stl")
    hint = dialog.locator("[data-name-hint]")
    expect(hint).to_have_text("The folder will be called “lid (2)”, because “lid” already exists.")
    shot(page, "name-taken-model")
    dialog.get_by_label("Category", exact=True).fill("Home")
    expect(hint).to_be_empty()


def test_an_unclear_folder(page, live):
    """AC-32, DLG-36."""
    url, library, source = live
    dialog = open_folder(page, url)
    type_path(dialog, source / "Box")
    question = dialog.get_by_role("group", name="What is this folder?")
    expect(question).to_be_visible()
    expect(dialog.locator("[data-name-hint]")).to_be_empty()
    names = question.locator("strong").all_inner_texts()
    assert names == ["None of this is final.", "One model", "Several unrelated models", "A group of related models"]
    hint = dialog.locator(".import-hint")
    lines = "e => { const r = document.createRange(); r.selectNodeContents(e);" \
            " return new Set([...r.getClientRects()].map(b => Math.round(b.bottom))).size; }"
    assert hint.evaluate(lines) == 1  # DLG-39
    expect(dialog.get_by_text("Proposed from")).to_have_count(0)
    shot(page, "unclear")
    dialog.get_by_label("Title", exact=True).fill("Crate")
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_role("alert").first).to_contain_text("Please choose what the folder is.")
    expect(dialog.get_by_label("Title", exact=True)).to_have_value("Crate")
    dialog.get_by_role("radio", name="Several unrelated models").check()
    page.keyboard.press(CONFIRM)
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    assert (library / "Crate/Lid/lid.stl").is_file()


def test_a_list(page, live):
    """AC-33."""
    url, _, source = live
    dialog = open_folder(page, url)
    type_path(dialog, source)
    expect(page.get_by_role("heading", name="folders found")).to_be_visible()
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(re.compile(r"/models/import-folder\?path="))


def test_from_a_group(page, live):
    """AC-34, AC-36: also by way of "Add model"."""
    url, library, source = live
    page.goto(f"{url}/groups/{SHELF}")
    page.get_by_role("link", name="Add model to this group").click()
    page.get_by_role("dialog", name="Add model").get_by_role("link", name="Add folder").click()
    dialog = page.get_by_role("dialog", name="Add folder")
    expect(dialog.locator("[data-fixed-group]")).to_have_text("Shelf (Home)")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{url}/groups/{SHELF}")
    page.get_by_role("link", name="Add model to this group").click()
    page.get_by_role("dialog", name="Add model").get_by_role("link", name="Add folder").click()
    type_path(dialog, source / "Kitchen/Pot")
    expect(dialog.get_by_label("Title")).to_have_value("Pot")
    expect(dialog.get_by_label("Category", exact=True)).to_have_count(0)
    shot(page, "group")
    page.keyboard.press(CONFIRM)
    page.wait_for_url(re.compile("/models/[0-9a-f-]+$"))
    assert (library / "Home/Shelf/Pot/pot.stl").is_file()


def test_a_refused_path(page, live):
    """AC-35."""
    url, _, source = live
    dialog = open_folder(page, url)
    type_path(dialog, source / "missing")
    expect(dialog.get_by_role("alert").first).to_be_visible()
    expect(dialog.get_by_label("Folder", exact=True)).to_have_value(str(source / "missing"))
    shot(page, "refused")


def test_as_a_page(page, live):
    """DLG-12."""
    url, _, source = live
    page.goto(f"{url}/models/import-folder")
    page.get_by_label("Folder", exact=True).fill(str(source / "Kitchen/Pot"))
    page.keyboard.press(CONFIRM)
    page.get_by_label("Title").fill("Stew pot")
    page.keyboard.press(CONFIRM)
    page.wait_for_url(re.compile("/models/[0-9a-f-]+$"))
