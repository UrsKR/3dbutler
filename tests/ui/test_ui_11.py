"""Images as thumbnails in a real browser (SPEC-046 IMG-04 to IMG-06, AC-1, AC-5)."""

import re
import struct
import zlib

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e11"
THUMBNAIL = re.compile(rf"/thumbnails/{ID}/[0-9a-f]{{32}}\.png$")


def png(width: int, height: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xff\x00\x00" * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    directory = make_model(library, "Home/Photo", id=ID, files=())
    return serve(library), directory, tmp_path / "cache"


def test_overview_thumbnail_from_an_image(page, live):
    """IMG-04: a scaled copy in the cache; the image itself stays unchanged."""
    url, directory, cache = live
    original = png(800, 200)
    (directory / "photo.png").write_bytes(original)
    page.goto(url)
    image = page.locator(f'[data-model-id="{ID}"] img')
    expect(image).to_have_attribute("src", THUMBNAIL, timeout=15000)
    stored = list(cache.rglob("*.png"))
    assert len(stored) == 1
    width, height = struct.unpack(">II", stored[0].read_bytes()[16:24])
    assert (width, height) == (400, 300)
    assert (directory / "photo.png").read_bytes() == original


def test_image_shown_in_the_view(page, live):
    """AC-5, IMG-05: the image in the place of the 3D view."""
    url, directory, _ = live
    (directory / "photo.png").write_bytes(png(40, 30))
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("link", name="Preview photo.png").click()
    view = page.locator(".image-view")
    expect(view.get_by_role("img", name="photo.png")).to_be_visible()
    assert view.locator("img").evaluate("i => i.naturalWidth") == 40


def test_damaged_image_shows_a_message(page, live):
    """IMG-06."""
    url, directory, _ = live
    (directory / "photo.png").write_bytes(b"not an image")
    page.goto(f"{url}/models/{ID}?preview=photo.png")
    expect(page.locator(".image-view").get_by_role("status")).to_have_text(
        "photo.png could not be shown: it is not a readable image.")
