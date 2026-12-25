"""Step 20b in a real browser: files in sub-folders of a model (SPEC-059 AC-1, AC-4, AC-8)."""

import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from conftest import make_model
from meshes import binary_stl
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e22"


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"20b-{name}.png", full_page=True)


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    folder = make_model(library, "Minis/Knight", id=ID, files=())
    for name in ("knight.stl", "STL/sword.stl", "STL/shield.stl", "Supported/Large/knight.stl"):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        binary_stl(folder / name)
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
    yield f"http://127.0.0.1:{port}", folder
    server.should_exit = True
    thread.join(timeout=5)


def test_rescan_show_and_edit(page, live):
    base, folder = live
    page.goto(base)
    page.get_by_role("button", name="Rescan library").click()
    expect(page.get_by_text("1 model gained the files of its sub-folders: Knight.")).to_be_visible()
    shot(page, "rescan")

    page.goto(f"{base}/models/{ID}")
    row = page.get_by_role("row").filter(has=page.get_by_title("Supported/Large/knight.stl", exact=True))
    expect(row).to_contain_text("Supported / Large")
    with page.expect_response(lambda r: r.url.endswith("/files/Supported/Large/knight.stl")) as response:
        page.goto(f"{base}/models/{ID}?preview=Supported/Large/knight.stl")
    assert response.value.ok
    expect(page.locator("canvas").first).to_be_visible()
    shot(page, "details")

    page.goto(f"{base}/models/{ID}/edit")
    expect(page.get_by_text("Files in sub-folders keep their names.")).to_be_visible()
    fields = page.locator('tr[data-file*="/"] input[name="part_name"]')
    expect(fields).to_have_count(3)
    for i in range(3):  # two of them share "STL"; that is allowed
        expect(fields.nth(i)).not_to_have_attribute("aria-invalid", "true")
    shot(page, "edit")
    page.locator('tr[data-file="STL/sword.stl"] input[name="part_name"]').fill("Sword")
    page.get_by_role("button", name="Save").first.click()
    page.wait_for_url(lambda url: not url.endswith("/edit"))
    assert read_sidecar(folder).file_info["STL/sword.stl"]["part_name"] == "Sword"
    assert (folder / "STL" / "sword.stl").is_file()
