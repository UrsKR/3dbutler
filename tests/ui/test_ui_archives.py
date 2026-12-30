"""The contents of ZIP archives in a real browser (specs/areas/file-types.md)."""

import zipfile

import pytest
from browser import shot
from conftest import make_group, make_model
from meshes import binary_stl
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e92"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e46"
KNIGHT = "Knight/knight.stl"


@pytest.fixture
def cube(tmp_path):
    return binary_stl(tmp_path / "cube.stl").read_bytes()


def pack(archive, knight):
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        target.writestr(KNIGHT, knight)
        target.writestr("Knight/README.txt", "Print slowly.")


@pytest.fixture
def live(tmp_path, serve, cube):
    library = tmp_path / "library"
    pack(make_model(library, "Rewards", id=ID) / "rewards.zip", cube)
    group = make_group(library, "Shelf", id=SHELF)
    pack(make_model(group, "Hook") / "rewards.zip", cube)
    return serve(library), library


@pytest.mark.parametrize("address", [f"/models/{ID}", f"/groups/{SHELF}"])
def test_the_list_and_the_view(page, live, address):
    """AC-TYP-16, AC-TYP-17 (ZIP-01, ZIP-02)."""
    page.goto(live[0] + address)
    button = page.get_by_role("button", name="2 files in rewards.zip")
    knight = page.get_by_role("cell", name=KNIGHT, exact=True)
    expect(knight).to_be_hidden()
    button.click()
    expect(knight).to_be_visible()
    expect(button).to_have_attribute("aria-expanded", "true")
    shot(page, "open")
    button.press("Enter")
    expect(knight).to_be_hidden()
    button.press("Enter")
    expect(page.get_by_role("link", name="Preview Knight/README.txt")).to_have_count(0)
    page.get_by_role("link", name=f"Preview {KNIGHT}").click()
    expect(page.locator(".viewer")).to_have_attribute("data-state", "ready", timeout=20_000)
    expect(page.locator(".viewer-name")).to_have_text(KNIGHT)
    expect(page.locator(".dimensions")).to_have_text("20 × 20 × 20 mm")
    expect(knight).to_be_visible()  # the list with the shown file is open
    shot(page, "shown")


def test_a_collapsed_section(page, live):
    """COL-01 with ZIP-01: the open list goes and comes back with its section."""
    page.goto(f"{live[0]}/models/{ID}")
    page.get_by_role("button", name="2 files in rewards.zip").click()
    knight = page.get_by_role("cell", name=KNIGHT, exact=True)
    section = page.get_by_role("button", name="Other files · 1")
    section.click()
    expect(knight).to_be_hidden()
    section.click()
    expect(knight).to_be_visible()


def test_a_damaged_file(page, live):
    """ZIP-05, IMG-06."""
    base, library = live
    archive = library / "Rewards" / "rewards.zip"
    pack(archive, bytes(range(256)) * 2000)
    data = bytearray(archive.read_bytes())
    data[200:220] = b"\xff" * 20
    archive.write_bytes(data)
    page.goto(f"{base}/models/{ID}?preview=rewards.zip/{KNIGHT}")
    expect(page.locator(".viewer-status")).to_have_text(f"{KNIGHT} could not be shown: the file is damaged.")


def test_a_narrow_window(page, live):
    """DET-17: the page never scrolls sideways."""
    page.set_viewport_size({"width": 480, "height": 800})
    page.goto(f"{live[0]}/models/{ID}?preview=rewards.zip/{KNIGHT}")
    expect(page.get_by_role("cell", name=KNIGHT, exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    shot(page, "narrow")
