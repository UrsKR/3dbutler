"""Step 5c in a real browser: a group in the overview, its page, and a member's page (SPEC-014 GRP-04, GRP-13
to GRP-15; AC-5, AC-7, AC-8)."""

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
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def test_group_card_thumbnail_and_pages(page, live):
    """AC-5, AC-7 (rendered from the first member's STL), AC-8, GRP-15."""
    page.goto(live)
    card = page.locator(f'[data-model-id="{GROUP}"]')
    expect(card).to_contain_text("Group · 2 members")
    expect(page.locator(".model-card")).to_have_count(1)
    expect(card.locator("img")).to_have_attribute("src", re.compile(rf"/thumbnails/{GROUP}/[0-9a-f]{{32}}\.png$"),
                                                  timeout=15000)
    card.get_by_role("link", name="Shelf").click()
    expect(page.get_by_role("heading", name="Shelf", level=1)).to_be_visible()
    expect(page.locator(".viewer")).to_have_attribute("data-state", "ready", timeout=15000)
    expect(page.locator(".viewer .dimensions")).to_contain_text("30")  # Big/big.stl, the first member file
    page.get_by_role("link", name="Preview cloud.stl").click()
    expect(page.locator(".viewer .dimensions")).to_contain_text("20", timeout=15000)
    page.get_by_role("link", name="Cloud", exact=True).click()
    expect(page.get_by_role("navigation", name="Location").get_by_role("link", name="Shelf")).to_be_visible()
    expect(page.get_by_role("link", name="Change group")).to_have_count(1)  # SPEC-035 MEM-03; SPEC-048 DEP-17
    page.get_by_role("link", name="Shelf").click()
    expect(page).to_have_url(f"{live}/groups/{GROUP}")
