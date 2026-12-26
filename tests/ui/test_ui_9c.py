"""Step 9c in a real browser: the confirmation before moving a group's own model files into member folders
(SPEC-043 OWN-01, OWN-06; AC-1, AC-6)."""

import json
import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model, snapshot
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
GROUP = "9a1e0c6e-0000-4000-8000-0000000005a1"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    group = library / "Printing" / "Filament" / "Samples"
    group.mkdir(parents=True)
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Samples", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    (group / "FilamentTester.scad").write_text("cube(10);", encoding="utf-8")
    make_model(library, "Printing/Filament/Samples/Box", files=("box.stl",))
    make_model(library, "Printing/Filament/Samples/Sample Tiles", files=("card.stl",))
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library, group
    server.should_exit = True
    thread.join(timeout=5)


def test_cancel_then_confirm(page, live):
    url, library, group = live
    page.goto(f"{url}/groups/{GROUP}/edit")
    link = page.get_by_role("link", name="Move own model files into member folders")
    before = snapshot(library)

    link.click()  # AC-6: cancelling changes nothing
    dialog = page.get_by_role("dialog", name="Move own model files into member folders")
    expect(dialog.get_by_role("row", name="FilamentTester FilamentTester.scad")).to_be_visible()
    dialog.get_by_role("link", name="Cancel").click()
    expect(dialog).to_have_count(0)
    assert snapshot(library) == before

    link.click()  # AC-1
    dialog.get_by_role("button", name="Move files").click()
    expect(page).to_have_url(f"{url}/groups/{GROUP}")
    expect(page.get_by_role("link", name="FilamentTester", exact=True)).to_be_visible()
    assert (group / "FilamentTester" / "FilamentTester.scad").is_file()
