"""Step 4a in a real browser: adoption on the rescan icon (SPEC-004 ADD-01, ADD-07, ADD-09, D-12) and
removing a keyword from all models with a confirmation (SPEC-007 KEY-10, AC-8)."""

import json
import re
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
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Shelf", id=ID)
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


def drop(library, rel):
    """A folder put into the library with Finder."""
    directory = library / rel
    directory.mkdir(parents=True)
    (directory / "model.stl").write_bytes(STL_BYTES)
    return directory


def test_rescan_adopts_and_reports(page, live):
    """AC-1, AC-3, ADD-09, D-12."""
    url, library = live
    page.goto(f"{url}/")
    hook = drop(library, "Home/Hook")
    drop(library, "Toys")  # model files next to a model (LIB-13); deep folders are adopted since SPEC-048
    make_model(library, "Toys/Bear", id="5d1a7c3e-90b2-4f68-8a14-c7e2d6b05f39")
    page.get_by_role("button", name="Rescan library").click()
    expect(page.get_by_text("1 model was adopted")).to_be_visible()
    expect(page.get_by_text("1 folder could not be adopted")).to_be_visible()
    problems = page.locator("details.problems")
    expect(problems.locator("li", has_text="Toys")).to_be_visible()  # open right after the rescan
    assert json.loads((hook / "3dbutler.json").read_text(encoding="utf-8"))["keywords"] == ["auto-adopted"]
    page.get_by_role("link", name="Show them").click()
    expect(page.locator(".model-card")).to_have_count(1)
    expect(page.locator(".model-card")).to_contain_text("Hook")


def test_rescan_from_details_page_stays_there(page, live):
    """OVR-11 with ADD-09: the same page, with the message."""
    url, library = live
    page.goto(f"{url}/models/{ID}")
    drop(library, "Home/Hook")
    page.get_by_role("button", name="Rescan library").click()
    expect(page).to_have_url(f"{url}/models/{ID}?rescanned=1")
    expect(page.get_by_text("1 model was adopted")).to_be_visible()


def test_remove_label_from_all_models(page, live):
    """SPEC-007 AC-8: cancelling changes nothing; confirming removes the keyword everywhere."""
    url, library = live
    models = [make_model(library, f"Home/M{i}", keywords=["auto-adopted"]) for i in range(3)]
    page.goto(f"{url}/")
    page.get_by_role("button", name="Rescan library").click()
    page.goto(f"{url}/keywords")
    row = page.get_by_role("row", name="auto-adopted")
    row.get_by_role("button", name=re.compile("^Remove .* from all models$")).click()
    box = page.get_by_role("dialog")
    expect(box).to_contain_text("from 3 models")
    box.get_by_role("button", name="Cancel").click()
    assert all("auto-adopted" in (m / "3dbutler.json").read_text(encoding="utf-8") for m in models)
    row.get_by_role("button", name=re.compile("^Remove .* from all models$")).click()
    page.get_by_role("dialog").get_by_role("button", name="Remove").click()
    expect(page.get_by_role("status")).to_contain_text("from 3 models")
    assert not any("auto-adopted" in (m / "3dbutler.json").read_text(encoding="utf-8") for m in models)
