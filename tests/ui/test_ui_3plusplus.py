"""Step 3++ in a real browser: tidying file names (SPEC-034) and deleting (SPEC-029), with confirmations."""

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
    make_model(library, "Home/Shelf", id=ID, files=("bracket_final2.stl", "shelf.stl", "readme.pdf"),
               file_info={"bracket_final2.stl": {"part_name": "bracket"}, "shelf.stl": {"part_name": "shelf"}})
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library / "Home" / "Shelf"
    server.should_exit = True
    thread.join(timeout=5)


def files(model):
    return sorted(p.name for p in model.iterdir())


def test_tidy_file_names_from_edit_page(page, live):
    """SPEC-034 AC-1, AC-3, D-2, D-3."""
    url, model = live
    page.goto(f"{url}/models/{ID}/edit")
    page.get_by_role("link", name="Tidy file names").click()
    expect(page.locator(".rename-files")).to_contain_text("Shelf - readme.pdf")
    page.get_by_role("button", name="Tidy file names").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    assert files(model) == ["3dbutler.json", "Shelf - bracket.stl", "Shelf - readme.pdf", "Shelf - shelf.stl"]


def dialog(page):
    """The confirmation dialog of the page itself, titled with the application name (SPEC-029 D-1)."""
    box = page.get_by_role("dialog")
    expect(box).to_be_visible()
    expect(box.get_by_role("heading", name="3D Butler")).to_be_visible()
    return box


def test_tidy_single_file_asks_first(page, live):
    """SPEC-034 AC-3, AC-4, D-3: cancelling the dialog changes nothing."""
    url, model = live
    page.goto(f"{url}/models/{ID}")
    page.on("dialog", lambda d: pytest.fail(f"browser dialog shown: {d.message}"))
    button = page.get_by_role("button", name="Tidy name of bracket_final2.stl")
    button.click()
    box = dialog(page)
    expect(box).to_contain_text("Shelf - bracket.stl")
    box.get_by_role("button", name="Cancel").click()
    expect(box).to_be_hidden()
    assert "bracket_final2.stl" in files(model)
    button.click()
    dialog(page).get_by_role("button", name="Rename").click()
    # SPEC-045 PNF-01, PNF-03: all parts are named, so the row shows the part name, the file name as tooltip
    expect(page.locator('.part-label[title="Shelf - bracket.stl"]')).to_have_text("bracket")
    assert "Shelf - bracket.stl" in files(model)


def test_delete_file_asks_first(page, live):
    """SPEC-029 AC-1, D-1; since step 25d in the row of the file (SPEC-063 INE-18)."""
    url, model = live
    page.goto(f"{url}/models/{ID}/edit")
    page.on("dialog", lambda d: pytest.fail(f"browser dialog shown: {d.message}"))
    page.get_by_role("button", name="Delete readme.pdf").click()
    expect(page.get_by_text("Delete readme.pdf for good? It cannot be restored.")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("button", name="Delete readme.pdf")).to_be_visible()
    assert "readme.pdf" in files(model)
    page.get_by_role("button", name="Delete readme.pdf").click()
    page.get_by_role("button", name="Delete", exact=True).click()
    expect(page.get_by_text("readme.pdf")).to_have_count(0)
    expect(page).to_have_url(f"{url}/models/{ID}/edit")
    assert "readme.pdf" not in files(model)


def test_unsaved_changes_block_delete(page, live):
    """SPEC-029 D-1, SPEC-034 D-2: save first."""
    url, model = live
    page.goto(f"{url}/models/{ID}/edit")
    page.get_by_label("Part name for bracket_final2.stl").fill("arm")
    page.get_by_role("button", name="Delete readme.pdf").click()
    expect(page.locator(".form-status")).to_have_text("Save or cancel your changes first.")
    assert "readme.pdf" in files(model)
    expect(page).to_have_url(f"{url}/models/{ID}/edit")


def test_delete_model(page, live):
    """SPEC-029 AC-4, D-2."""
    url, model = live
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("link", name="Delete model").click()
    page.get_by_role("button", name="Delete model and files").click()
    expect(page).to_have_url(f"{url}/?deleted=Shelf")
    expect(page.get_by_role("status")).to_contain_text("Shelf")
    assert not model.exists()
