"""Groups in a real browser (specs/areas/groups.md): the corrections of version 1.4.1."""

import json
import socket
import threading
import time

import pytest
import uvicorn
from conftest import STL_BYTES, make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
KIT = "9a1e0c6e-0000-4000-8000-000000000b01"


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Kit/Clip", files=("c1.stl", "c2.stl"),
               file_info={"c1.stl": {"part_name": "arm"}, "c2.stl": {"part_name": "foot"}})
    kit = library / "Home" / "Kit"
    (kit / "x1.stl").write_bytes(STL_BYTES)
    (kit / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": KIT, "title": "Kit", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00", "file_info": {"x1.stl": {"part_name": "frame"}}}), encoding="utf-8")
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
    yield f"http://127.0.0.1:{port}", kit
    server.should_exit = True
    thread.join(timeout=5)


def test_tidy_name_of_an_own_file_asks_first(page, live):
    """AC-GRP-27: only the group's own file has the action; then it becomes a member named after its part (Q-411)."""
    url, kit = live
    page.goto(f"{url}/groups/{KIT}")
    button = page.get_by_role("button", name="Tidy name of")
    expect(button).to_have_count(1)
    button.click()
    box = page.get_by_role("dialog")
    expect(box).to_contain_text("Rename x1.stl to Kit - frame.stl?")
    box.get_by_role("button", name="Cancel").click()
    assert (kit / "x1.stl").is_file()
    button.click()
    box.get_by_role("button", name="Rename").click()
    expect(page.get_by_role("cell", name="Kit - frame.stl", exact=True)).to_be_visible()
    assert (kit / "Kit - frame.stl").is_file()

    page.get_by_role("link", name="Edit files").first.click()
    page.get_by_role("link", name="Move own model files into member folders").click()
    expect(page.locator(".move-plan")).to_contain_text("frame")
    page.get_by_role("button", name="Move files").click()
    expect(page.get_by_role("heading", name="Members · 2")).to_be_visible()
    assert (kit / "frame" / "Kit - frame.stl").is_file()
