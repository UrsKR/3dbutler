"""Step 25b in a real browser: the name edited in place (SPEC-063 INE-08, AC-5 to AC-7)."""

import json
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
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e54"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e55"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e56"


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"25b-{name}.png")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    group = library / "Home" / "Slatwall" / "Shelf"
    group.mkdir(parents=True)
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (group / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Hook", id=HOOK, keywords=["wall", "metal"], files=("Hook.stl", "Hook.3mf"), license="CC BY 4.0")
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


def rename(page, title="Hook"):
    return page.get_by_role("button", name=f"Rename {title}")


def panel(page, title="Hook"):
    return page.get_by_role("dialog", name=f"Rename {title}")


def preview(page):
    return page.locator("dialog.page-dialog")


def test_renaming(page, live):
    """AC-5."""
    url, library = live
    questions = []
    page.on("dialog", lambda question: (questions.append(question.type), question.accept()))
    page.goto(f"{url}/models/{HOOK}")
    expect(page.get_by_role("heading", name="Hook", exact=True)).to_be_visible()
    rename(page).hover()
    shot(page, "hover")
    rename(page).click()
    field = panel(page).get_by_label("Title")
    expect(field).to_have_value("Hook")
    shot(page, "panel")
    field.fill("Wall hook")
    field.press("Enter")
    expect(preview(page)).to_contain_text("Wall hook.stl")
    shot(page, "preview")
    page.keyboard.press("Escape")  # back to the typed name
    expect(preview(page)).to_have_count(0)
    expect(field).to_have_value("Wall hook")
    expect(field).to_be_focused()
    assert (library / "Home/Slatwall/Hook/Hook.stl").is_file()
    panel(page).get_by_role("button", name="Save").click()
    preview(page).get_by_role("link", name="Cancel").click()
    expect(preview(page)).to_have_count(0)
    expect(field).to_have_value("Wall hook")
    page.keyboard.press("Enter")
    preview(page).get_by_role("button", name="Rename and save").click()
    expect(page.locator("main h1")).to_have_text("Wall hook")
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(page).to_have_url(f"{url}/models/{HOOK}")
    assert (library / "Home/Slatwall/Wall hook/Wall hook.stl").is_file() and questions == []


def test_with_the_keyboard(page, live):
    url, library = live
    page.goto(f"{url}/groups/{SHELF}")
    rename(page, "Shelf").focus()
    page.keyboard.press("Enter")
    panel(page, "Shelf").get_by_label("Title").fill("Rack")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(preview(page)).to_contain_text("Folder Rack")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator("main h1")).to_have_text("Rack")
    assert (library / "Home/Slatwall/Rack/Cloud/model.stl").is_file()


def test_without_a_preview(page, live):
    """INE-08: an empty name is refused; a title that changes no folder or file name is saved at once."""
    url, _ = live
    page.goto(f"{url}/models/{HOOK}")
    rename(page).click()
    field = panel(page).get_by_label("Title")
    field.fill("")
    field.press("Enter")
    expect(panel(page).get_by_role("status")).to_contain_text("needs a title")
    field.fill("Hook.")
    field.press("Enter")
    expect(page.locator("main h1")).to_have_text("Hook.")
    expect(page.get_by_role("dialog")).to_have_count(0)


def test_a_conflict(page, live):
    """AC-6."""
    url, library = live
    (library / "Home/Slatwall/Taken").mkdir()
    page.goto(f"{url}/models/{HOOK}")
    rename(page).click()
    panel(page).get_by_label("Title").fill("Taken")
    page.keyboard.press("Enter")
    expect(preview(page).get_by_role("alert")).to_contain_text("already exists")
    expect(preview(page).get_by_role("button", name="Rename and save")).to_have_count(0)
    shot(page, "conflict")


def test_many_files(page, live):
    """AC-14, INE-16."""
    url, library = live
    folder = library / "Home/Slatwall/Hook"
    for number in range(298):
        (folder / f"Hook - part {number:03}.stl").write_bytes(b"solid x\nendsolid x\n")
    (folder / "bracket.stl").write_bytes(b"solid x\nendsolid x\n")
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    page.goto(f"{url}/models/{HOOK}")
    rename(page).click()
    panel(page).get_by_label("Title").fill("Wall hook")
    page.keyboard.press("Enter")
    files = preview(page).get_by_text("300 files to rename, 1 unchanged")
    expect(files).to_be_in_viewport()
    save = preview(page).get_by_role("button", name="Rename and save")
    expect(save).to_be_in_viewport(ratio=1)
    expect(preview(page).get_by_role("link", name="Cancel")).to_be_focused()
    shot(page, "many")
    last = preview(page).get_by_text("Wall hook - part 297.stl")
    expect(last).not_to_be_in_viewport()
    last.scroll_into_view_if_needed()
    expect(last).to_be_in_viewport()
    expect(save).to_be_in_viewport(ratio=1)
    files.click()
    expect(last).to_be_hidden()
    expect(preview(page).get_by_text("Folder Wall hook")).to_be_visible()
    shot(page, "many-collapsed")
    save.click()
    expect(page.locator("main h1")).to_have_text("Wall hook")
    names = {p.name for p in (library / "Home/Slatwall/Wall hook").iterdir()}
    assert len(names) == 302 and "Wall hook - part 297.stl" in names and "bracket.stl" in names
