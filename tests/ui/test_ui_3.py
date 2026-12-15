"""Step 3 in a real browser: 3D view and thumbnails (SPEC-009 AC-1 to AC-6, PRV-06, PRV-08, PRV-11).

Smoke tests only (Q-027): the file loads, the dimensions are right, the view reacts.
The user reports visual defects manually.
"""

import os
import re
import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from meshes import ascii_stl, binary_stl, three_mf
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
THUMBNAIL = re.compile(rf"/thumbnails/{ID}/[0-9a-f]{{32}}\.png$")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    directory = make_model(library, "Home/Cube", id=ID, files=())
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", directory, tmp_path / "cache"
    server.should_exit = True
    thread.join(timeout=5)


def open_viewer(page, url):
    page.goto(url)
    viewer = page.locator(".viewer")
    expect(viewer).to_have_attribute("data-state", "ready", timeout=15000)
    return viewer


def test_binary_stl(page, live):
    """AC-1, PRV-01, PRV-06: shown, rotatable with the mouse, 20 x 20 x 20 mm."""
    url, directory, _ = live
    binary_stl(directory / "cube.stl")
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("20 × 20 × 20 mm")
    canvas = viewer.locator("canvas")
    before = canvas.screenshot()
    box = canvas.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] / 2 + 120, box["y"] + box["height"] / 2 + 40, steps=8)
    page.mouse.up()
    page.wait_for_timeout(300)
    rotated = canvas.screenshot()
    assert rotated != before
    viewer.get_by_role("button", name="Reset view").click()  # PRV-08
    page.wait_for_timeout(300)
    assert canvas.screenshot() == before


def test_ascii_stl(page, live):
    """AC-2."""
    url, directory, _ = live
    ascii_stl(directory / "cube.stl", size=12.5)
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("12.5 × 12.5 × 12.5 mm")


def test_3mf_with_two_objects(page, live):
    """AC-3, PRV-02: both objects, side by side with a 10 mm gap."""
    url, directory, _ = live
    three_mf(directory / "pair.3mf", offsets=((0, 0, 0), (30, 0, 0)))
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer).to_have_attribute("data-objects", "2")
    expect(viewer.locator(".dimensions")).to_have_text("50 × 20 × 20 mm")


def test_preview_icon_switches_file(page, live):
    """PRV-11, D-6."""
    url, directory, _ = live
    three_mf(directory / "a.3mf")
    binary_stl(directory / "b.stl", size=10)
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text("20 × 20 × 20 mm")
    page.get_by_role("link", name="Preview b.stl").click()
    viewer = open_viewer(page, page.url)
    expect(viewer.locator(".dimensions")).to_have_text("10 × 10 × 10 mm")


def test_broken_file_shows_message(page, live):
    url, directory, _ = live
    (directory / "broken.3mf").write_bytes(b"not a zip file")
    page.goto(f"{url}/models/{ID}")
    viewer = page.locator(".viewer")
    expect(viewer).to_have_attribute("data-state", "error", timeout=15000)
    expect(viewer.locator(".viewer-status")).to_have_text("broken.3mf could not be shown: it is not a readable 3MF file.")


def test_overview_creates_thumbnails(page, live):
    """PRV-04, D-8, AC-5: created in the background, stored, and created anew after the file changed."""
    url, directory, cache = live
    binary_stl(directory / "cube.stl")
    page.goto(url)
    image = page.locator(f'[data-model-id="{ID}"] img')
    expect(image).to_have_attribute("src", THUMBNAIL, timeout=15000)
    first = image.get_attribute("src")
    assert len(list(cache.rglob("*.png"))) == 1
    page.reload()
    expect(image).to_have_attribute("src", first)  # from the cache, not rendered again
    binary_stl(directory / "cube.stl", size=30)
    os.utime(directory / "cube.stl", ns=(2_000_000_000_000_000_000, 2_000_000_000_000_000_000))
    page.get_by_role("button", name="Rescan library").click()
    expect(image).not_to_have_attribute("src", first, timeout=15000)
    expect(image).to_have_attribute("src", THUMBNAIL, timeout=15000)
    assert len(list(cache.rglob("*.png"))) == 1  # D-1: the old one is gone


def test_use_as_thumbnail(page, live):
    """DET-09, D-7: chosen in the 3D view, marked in the file list, undone in its header line."""
    url, directory, _ = live
    three_mf(directory / "a.3mf")
    binary_stl(directory / "b.stl", size=10)
    page.goto(f"{url}/models/{ID}?preview=b.stl")
    expect(page.locator("tr", has_text="a.3mf").get_by_role("img", name="Current thumbnail")).to_be_visible()
    expect(page.get_by_role("img", name="The thumbnail is chosen automatically")).to_be_visible()
    page.locator(".viewer").get_by_role("button", name="Use b.stl as thumbnail").click()
    expect(page).to_have_url(f"{url}/models/{ID}?preview=b.stl")
    expect(page.locator("tr", has_text="b.stl").get_by_role("img", name="Current thumbnail")).to_be_visible()
    expect(page.locator("tr", has_text="a.3mf").get_by_role("img", name="Current thumbnail")).to_have_count(0)
    expect(page.locator(".viewer").get_by_role("button", name="Use b.stl as thumbnail")).to_have_count(0)
    page.locator(".files-header").get_by_role("button", name="Choose the thumbnail automatically").click()
    expect(page).to_have_url(f"{url}/models/{ID}?preview=b.stl")
    expect(page.locator("tr", has_text="a.3mf").get_by_role("img", name="Current thumbnail")).to_be_visible()
    expect(page.locator(".viewer").get_by_role("button", name="Use b.stl as thumbnail")).to_be_visible()


@pytest.mark.parametrize(("unit", "size", "expected"), [
    ("centimeter", 2, "20 × 20 × 20 mm"),
    ("inch", 1, "25.4 × 25.4 × 25.4 mm"),
    ("micron", 20000, "20 × 20 × 20 mm"),
    ("meter", 0.02, "20 × 20 × 20 mm"),
    ("foot", 0.1, "30.5 × 30.5 × 30.5 mm"),
    (None, 20, "20 × 20 × 20 mm"),  # default: millimetre
    ("parsec", 20, "20 × 20 × 20 mm"),  # unknown values count as millimetres
])
def test_3mf_units(page, live, unit, size, expected):
    """AC-8, PRV-12 (task 3a)."""
    url, directory, _ = live
    three_mf(directory / "cube.3mf", size=size, unit=unit)
    viewer = open_viewer(page, f"{url}/models/{ID}")
    expect(viewer.locator(".dimensions")).to_have_text(expected)
