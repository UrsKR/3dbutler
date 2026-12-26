"""Step 25c in a real browser: "Edit files" and deleting at the title (SPEC-063 INE-04, INE-09 to INE-11)."""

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
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e64"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e65"
CLIP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e66"


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"25c-{name}.png")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], license="CC BY 4.0")
    make_model(library, "Home/Clip", id=CLIP, files=("Clip.stl", "notes.txt"))
    make_model(library, "Home/Shelf/Cloud", keywords=["wall"])
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (library / "Home/Shelf/3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    (library / "Home/Shelf/screw.stl").write_bytes(b"solid x\nendsolid x\n")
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


def test_edit_files(page, live):
    """AC-8."""
    url, library = live
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("link", name="Edit files", exact=True).click()
    expect(page.get_by_role("heading", name="Edit files of Hook")).to_be_visible()
    shot(page, "edit-files")
    page.get_by_label("Part name for left.stl").fill("L")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator("dialog")).to_have_count(0)  # saved
    info = json.loads((library / "Home/Hook/3dbutler.json").read_text(encoding="utf-8"))["file_info"]
    assert info == {"left.stl": {"part_name": "L"}}


def test_single_part(page, live):
    """INE-09: only files, so "Close" and Escape lead back."""
    url, _ = live
    page.goto(f"{url}/models/{CLIP}/edit")
    expect(page.get_by_role("button", name="Delete notes.txt")).to_be_visible()
    shot(page, "single")
    page.get_by_role("link", name="Close").click()
    expect(page).to_have_url(f"{url}/models/{CLIP}")
    page.goto(f"{url}/models/{CLIP}/edit")
    page.keyboard.press("Escape")
    expect(page).to_have_url(f"{url}/models/{CLIP}")


def test_the_pen_at_the_title(page, live):
    """INE-04, INE-20: always there, blue under the pointer; nothing moves."""
    url, _ = live
    page.goto(f"{url}/models/{HOOK}")
    title = page.get_by_role("button", name="Rename Hook")
    icons = page.locator(".title-row a.icon-link")
    before = icons.first.bounding_box()
    color = "e => getComputedStyle(e).color"
    muted = title.locator("svg").evaluate(color)
    title.hover()
    assert title.locator("svg").evaluate(color) != muted
    assert icons.first.bounding_box() == before
    shot(page, "title")


@pytest.mark.parametrize(("address", "title", "noun", "confirm"), [
    (f"models/{HOOK}", "Hook", "model", "Delete model and files"),
    (f"groups/{SHELF}", "Shelf", "group", "Delete group, members and files")])
def test_deleting(page, live, address, title, noun, confirm):
    """AC-10."""
    url, library = live
    page.goto(f"{url}/{address}")
    trash = page.get_by_role("link", name=f"Delete {noun}")
    trash.hover()
    shot(page, f"delete-{noun}")
    expect(trash).to_have_css("color", page.evaluate("""() => {
        const probe = document.createElement("i"); probe.style.color = "var(--error)"; document.body.append(probe);
        const color = getComputedStyle(probe).color; probe.remove(); return color; }"""))
    trash.click()
    dialog = page.get_by_role("dialog", name=f"Delete {title}")
    dialog.get_by_role("link", name="Cancel").click()
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{url}/{address}")
    assert (library / "Home" / title).is_dir()
    trash.click()
    dialog.get_by_role("button", name=confirm).click()
    expect(page.get_by_role("status")).to_contain_text(title)
    assert not (library / "Home" / title).exists()
