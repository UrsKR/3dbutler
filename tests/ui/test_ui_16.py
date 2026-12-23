"""Step 16 in a real browser: part names in place of file names (SPEC-045 PNF-01, PNF-03, PNF-05; AC-1, AC-5)."""

import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from meshes import binary_stl, fcstd
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
SHELF = "9a1e0c6e-0000-4000-8000-000000001611"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    shelf = make_model(library, "Home/Shelf", id=SHELF, files=("bracket_final2.stl", "shelf.stl"),
                       preview_file="shelf.stl",
                       file_info={"bracket_final2.stl": {"part_name": "bracket"},
                                  "bracket.FCStd": {"part_name": "bracket"}, "shelf.stl": {"part_name": "shelf"}})
    fcstd(shelf / "bracket.FCStd")
    binary_stl(shelf / "bracket_final2.stl")
    (shelf / "README.md").write_text("Shelf", encoding="utf-8")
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


def test_list_and_view_use_part_names(page, live):
    """AC-1, AC-5: part names in the list with the file name as tooltip; the 3D view names the part."""
    page.goto(f"{live}/models/{SHELF}")
    expect(page.locator(".files .part-label")).to_have_text(["bracket", "bracket", "shelf"])
    expect(page.locator(".files .part-label").nth(1)).to_have_attribute("title", "bracket_final2.stl")
    expect(page.get_by_role("cell", name="README.md", exact=True)).to_be_visible()
    expect(page.get_by_role("columnheader", name="Part")).to_have_count(0)
    page.get_by_role("link", name="Preview bracket_final2.stl").click()
    expect(page.locator(".viewer-name")).to_have_text("bracket")
    expect(page.locator(".viewer-name")).to_have_attribute("title", "bracket_final2.stl")
    expect(page.get_by_role("button", name="Use bracket as thumbnail")).to_be_visible()
    expect(page.locator(".viewer .dimensions")).to_contain_text("20")  # loaded, so the view works with the label
