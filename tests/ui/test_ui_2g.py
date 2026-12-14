"""Step 2g in a real browser: part names (SPEC-027 PRT-03, PRT-08, PRT-09)."""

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
    make_model(library, "Paper Tray", id=ID, files=("a.FCStd", "a.stl", "old.stl"),
               file_info={"a.FCStd": {"part_name": "a"}, "old.stl": {"part_name": "old"}})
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


def test_note_and_duplicates_while_typing(page, live):
    """AC-5, AC-6: the note and the duplicate marks follow the input without reloading."""
    url, library = live
    page.goto(f"{url}/models/{ID}/edit")
    note = page.locator(".rule-zero")
    expect(note).to_have_text("1 CAD or printable file has no part name yet. Renaming the model names files "
                              "by part name only when all have one.")
    field = page.get_by_label("Part name for a.stl")
    field.fill("OLD")
    expect(note).to_have_text("Every CAD and printable file has a part name, so renaming the model "
                              "will use the pattern “Paper Tray - part name”.")
    expect(field).to_have_attribute("aria-invalid", "true")
    expect(page.get_by_label("Part name for old.stl")).to_have_attribute("aria-invalid", "true")
    expect(page.locator('tr[data-file="a.stl"] .part-error')).to_contain_text("old.stl")
    field.fill("b")
    expect(field).not_to_have_attribute("aria-invalid", "true")
    page.get_by_role("button", name="Save").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    info = json.loads((library / "Paper Tray" / "3dbutler.json").read_text(encoding="utf-8"))["file_info"]
    assert info["a.stl"] == {"part_name": "b"}


def test_group_by_part(page, live):
    """AC-8."""
    url, _ = live
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("link", name="Part", exact=True).click()
    expect(page.locator(".group-row")).to_have_text(["a · 1", "old · 1", "Without part name · 1"])
    page.get_by_role("link", name="Type", exact=True).click()
    expect(page.locator(".group-row")).to_have_text(["CAD files · 1", "Printable files · 2"])
