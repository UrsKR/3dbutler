"""Editing in place in a real browser (specs/areas/editing-in-place.md): the corrections of version 1.4.5 (Q-441, Q-442)."""

import json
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
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e55"
FIRST = "Save or cancel your changes first."


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, keywords=["gift"])
    make_model(library, "Home/Pot", keywords=["gift", "wall"])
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
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def keywords(library, name):
    return json.loads((library / name / "3dbutler.json").read_text(encoding="utf-8"))["keywords"]


@pytest.mark.parametrize(("address", "opener"), [("/", "Change category of Hook"), (f"/models/{HOOK}", "Change category of Hook"),
                                                 ("/?cat=Home", "Rename or move Home")])
def test_a_changed_category_is_not_lost(page, live, address, opener):
    """AC-EDT-04: on a card, on a details page and for a level."""
    url, library = live
    page.goto(url + address)
    page.get_by_role("button", name=opener).click()
    panel = page.get_by_role("dialog", name=opener)
    field, status = panel.get_by_role("combobox", name="Path"), panel.get_by_role("status")
    page.mouse.click(700, 700)  # nothing typed yet
    expect(panel).to_have_count(0)
    page.get_by_role("button", name=opener).click()
    field.fill("Workshop")
    page.mouse.click(700, 700)
    expect(status).to_have_text(FIRST)
    expect(panel.get_by_role("button", name="Save")).to_be_enabled()  # the check of the path has come back
    expect(status).to_have_text(FIRST)
    expect(field).to_have_value("Workshop")
    expect(field).to_be_focused()
    page.get_by_role("button", name=opener).click()  # not even the place itself
    expect(field).to_have_value("Workshop")
    field.fill("Workshop / Wall")
    expect(status).not_to_have_text(FIRST)
    field.press("Enter")
    expect(panel).to_have_count(0)
    page.wait_for_load_state()
    assert (library / "Workshop/Wall/Hook").is_dir()


def test_another_place_waits(page, live):
    """AC-EDT-04: the click opens nothing else."""
    url, _ = live
    page.goto(url)
    page.get_by_role("button", name="Change category of Pot").click()
    page.get_by_role("combobox", name="Path").fill("Workshop")
    page.get_by_role("button", name="Edit keywords of Hook").click()
    expect(page.get_by_role("dialog", name="Keywords of Hook")).to_have_count(0)
    expect(page.get_by_role("dialog", name="Change category of Pot").get_by_role("status")).to_have_text(FIRST)


def test_a_refused_keyword_stays_in_the_panel(page, live):
    """AC-EDT-09."""
    url, library = live
    page.goto(f"{url}/keywords")
    page.get_by_role("button", name="Rename gift").click()
    panel = page.get_by_role("dialog", name="Rename gift")
    field = panel.get_by_label("New name")
    field.fill("gift, wall")
    field.press("Enter")
    expect(panel.get_by_role("status")).to_have_text("A keyword cannot contain a comma.")
    expect(field).to_have_value("gift, wall")
    expect(field).to_be_focused()
    assert keywords(library, "Home/Hook") == ["gift"]
    field.fill("present")
    field.press("Enter")
    expect(page.locator(".notice")).to_have_text("Renamed “gift” to “present” in 2 models.")
    expect(page).to_have_url(f"{url}/keywords")
    assert keywords(library, "Home/Hook") == ["present"]
    page.get_by_role("button", name="Rename present").click()  # the new list can be used at once
    again = page.get_by_role("dialog", name="Rename present")
    expect(again.get_by_role("button", name="Cancel").locator("kbd")).to_have_text("Esc")
    again.get_by_label("New name").fill("wall")
    again.get_by_role("button", name="Save").click()
    expect(page.locator(".notice")).to_have_text("Renamed “present” to “wall” in 2 models.")
    assert keywords(library, "Home/Pot") == ["wall"]


def test_a_keyword_is_kept_without_an_answer(page, live):
    """INE-34: 3D Butler does not answer."""
    url, _ = live
    page.goto(f"{url}/keywords")
    page.route("**/keywords/rename", lambda route: route.abort())
    page.get_by_role("button", name="Rename gift").click()
    panel = page.get_by_role("dialog", name="Rename gift")
    panel.get_by_label("New name").fill("present")
    panel.get_by_role("button", name="Save").click()
    expect(panel.get_by_role("status")).to_have_text("The change could not be saved: 3D Butler did not answer.")
    expect(panel.get_by_label("New name")).to_have_value("present")
