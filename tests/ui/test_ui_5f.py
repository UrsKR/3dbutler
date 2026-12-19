"""Step 5f in a real browser: the move page with its targets, starting a group from a model, a new model
from the group page (SPEC-035 MEM-01, MEM-02, MEM-05; Q-133)."""

import json
import re
import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from meshes import binary_stl
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
GROUP = "9a1e0c6e-0000-4000-8000-0000000005e1"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    group = library / "Home" / "Slatwall" / "Shelf"
    group.mkdir(parents=True)
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    cloud = make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=(), creator_name="Maker")
    binary_stl(cloud / "cloud.stl")
    big = make_model(library, "Home/Slatwall/Shelf/Big", files=())
    binary_stl(big / "big.stl", size=30)
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def test_move_targets_and_new_model_in_group(page, live, tmp_path):
    url, library = live
    hook = make_model(library, "Home/Slatwall/Hook", files=())
    binary_stl(hook / "hook.stl")
    lid = make_model(library, "Home/Kitchen/Lid rack", files=())
    binary_stl(lid / "lid.stl")
    page.goto(url)
    page.get_by_role("button", name=re.compile("Rescan")).click()

    page.get_by_text("Lid rack").first.click()
    page.get_by_role("link", name="Move to another category or group").click()
    page.get_by_label("Title of the new group").fill("Kitchen helpers")  # selects "Create new group and move into it"
    expect(page.get_by_role("radio", name="Create new group and move into it")).to_be_checked()
    page.get_by_role("button", name="Move").click()
    expect(page.get_by_role("heading", name="Kitchen helpers", level=1)).to_be_visible()
    assert (library / "Home/Kitchen/Kitchen helpers/Lid rack/lid.stl").is_file()

    page.goto(url)
    page.get_by_text("Hook", exact=True).click()
    page.get_by_role("link", name="Move to another category or group").click()
    page.get_by_label("Group", exact=True).select_option(label="Shelf (Home / Slatwall)")
    expect(page.get_by_role("radio", name="Move into existing group")).to_be_checked()
    page.get_by_role("button", name="Move").click()
    expect(page.get_by_text("Member of")).to_be_visible()
    assert (library / "Home/Slatwall/Shelf/Hook/hook.stl").is_file()

    page.goto(f"{url}/groups/{GROUP}")
    page.get_by_role("link", name="New model in this group").click()
    expect(page.get_by_label("Group", exact=True)).to_have_value(GROUP)
    expect(page.get_by_label("Category", exact=True)).to_be_disabled()  # MEM-04 (2026-12-17)
    header = page.locator('label[for="category"]')
    grey = header.evaluate("e => getComputedStyle(e).color")
    assert grey == page.locator('label[for="subcategory"]').evaluate("e => getComputedStyle(e).color")
    assert grey != page.locator('label[for="title"]').evaluate("e => getComputedStyle(e).color")  # headers greyed
    page.get_by_label("Group", exact=True).select_option("")
    expect(page.get_by_label("Category", exact=True)).to_be_enabled()
    expect(page.get_by_label("Subcategory")).to_be_enabled()
    assert header.evaluate("e => getComputedStyle(e).color") != grey  # normal again
    page.get_by_label("Group", exact=True).select_option(GROUP)
    expect(page.get_by_label("Subcategory")).to_be_disabled()
    page.get_by_label("Title").fill("Bin")
    stl = tmp_path / "bin.stl"
    binary_stl(stl)
    page.get_by_label("Files").set_input_files(str(stl))
    page.get_by_role("button", name="Create model").click()
    expect(page.get_by_text("Member of")).to_be_visible()
    assert (library / "Home/Slatwall/Shelf/Bin/bin.stl").is_file()
