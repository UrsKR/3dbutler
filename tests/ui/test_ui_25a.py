"""Step 25a in a real browser: fields edited in place and the pen cursor (SPEC-063 AC-1 to AC-12)."""

import json
import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e54"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e55"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e56"


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"25a-{name}.png")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    group = library / "Home" / "Slatwall" / "Shelf"
    group.mkdir(parents=True)
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (group / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Hook", id=HOOK, keywords=["wall", "metal"], files=("a.stl", "b.stl"), license="CC BY 4.0")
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


def label(page, field, title="Hook"):
    return page.get_by_role("button", name=f"Edit {field} of {title}")


def panel(page, field, title="Hook"):
    return page.get_by_role("dialog", name=f"Edit {field} of {title}")


def stored(library, folder="Home/Slatwall/Hook", name="3dbutler.json"):
    return json.loads((library / folder / name).read_text(encoding="utf-8"))


def cursor(locator):
    return locator.evaluate("(node) => getComputedStyle(node).cursor")


def test_the_label_opens_the_field(page, live):
    """AC-1, INE-05, INE-07: the page is not loaded again."""
    url, library = live
    page.goto(f"{url}/models/{HOOK}?preview=b.stl")
    page.evaluate("window.samepage = true")
    shot(page, "page")
    label(page, "creator").hover()
    shot(page, "hover")
    label(page, "creator").click()
    field = panel(page, "creator").get_by_label("Creator")
    expect(field).to_be_focused()
    shot(page, "creator")
    field.fill("Maker Max")
    field.press("Enter")
    expect(panel(page, "creator")).to_have_count(0)
    expect(page.locator('dd[data-field="creator_name"]')).to_have_text("Maker Max")
    expect(label(page, "creator")).to_be_focused()
    assert page.evaluate("window.samepage") and stored(library)["creator_name"] == "Maker Max"
    expect(page.locator(".viewer-name")).to_have_text("b.stl")
    page.keyboard.press("Enter")
    expect(panel(page, "creator").get_by_label("Creator")).to_have_value("Maker Max")
    page.keyboard.press("Escape")
    expect(panel(page, "creator")).to_have_count(0)
    expect(label(page, "creator")).to_be_focused()


def test_a_link_stays_a_link(page, live):
    """AC-2, AC-12."""
    url, _ = live
    page.goto(f"{url}/models/{HOOK}")
    link = page.get_by_role("link", name="CC BY 4.0")
    expect(link).to_have_attribute("href", "https://creativecommons.org/licenses/by/4.0/")
    assert "pen" in cursor(label(page, "license")) and cursor(link) == "pointer"
    icon = label(page, "license").locator("svg")
    page.mouse.move(5, 5)
    expect(icon).to_be_hidden()
    before = label(page, "license").bounding_box()
    for place in (link, label(page, "license")):  # INE-04: the row of the field
        page.mouse.move(5, 5)
        place.hover()
        expect(icon).to_be_visible()
        expect(label(page, "creator").locator("svg")).to_be_hidden()
    shot(page, "pen-icon")
    assert label(page, "license").bounding_box() == before
    page.context.route("https://creativecommons.org/**", lambda route: route.fulfill(body="terms"))
    with page.expect_popup():
        link.click()
    expect(page.get_by_role("dialog")).to_have_count(0)
    label(page, "license").click()
    panel(page, "license").get_by_label("License").fill("My own terms")
    panel(page, "license").get_by_role("button", name="Save").click()
    expect(page.get_by_text("My own terms")).to_be_visible()


def test_only_the_label_edits(page, live):
    """INE-03, AC-2: the same for every field, with a link, a text or nothing in it."""
    url, library = live
    path = library / "Home/Slatwall/Hook/3dbutler.json"
    path.write_text(json.dumps(stored(library) | {"description": "Holds.", "license": "My own terms"}), encoding="utf-8")
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    page.goto(f"{url}/models/{HOOK}")
    values = [page.locator(f'dd[data-field="{name}"]') for name in ("creator_name", "license", "source_urls")]
    for value in (*values, page.locator(".description")):
        value.hover()
        assert "pen" not in cursor(value)
        value.click(position={"x": 10, "y": 8})
        expect(page.get_by_role("dialog")).to_have_count(0)
    for field in ("creator", "license", "source links", "description"):
        assert "pen" in cursor(label(page, field))
        label(page, field).click()
        expect(panel(page, field)).to_be_visible()
        page.keyboard.press("Escape")


def test_wrong_source_link(page, live):
    """AC-3."""
    url, library = live
    page.goto(f"{url}/models/{HOOK}")
    label(page, "source links").click()
    field = panel(page, "source links").get_by_label("Source links")
    field.fill("https://example.org/x")
    field.press("Enter")
    field.press_sequentially("ftp://example.org/x")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(panel(page, "source links").get_by_role("status")).to_contain_text("ftp://example.org/x")
    shot(page, "wrong-link")
    expect(field).to_have_value("https://example.org/x\nftp://example.org/x")
    assert "source_urls" not in stored(library)
    field.fill("https://example.org/x")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.get_by_role("link", name="https://example.org/x")).to_be_visible()


def test_changed_elsewhere(page, live):
    """AC-4."""
    url, library = live
    page.goto(f"{url}/models/{HOOK}")
    label(page, "creator").click()
    field = panel(page, "creator").get_by_label("Creator")
    field.fill("Typed")
    path = library / "Home/Slatwall/Hook/3dbutler.json"
    path.write_text(json.dumps(stored(library) | {"creator_name": "By hand"}), encoding="utf-8")
    field.press("Enter")
    expect(panel(page, "creator").get_by_role("status")).to_contain_text("Nothing was saved")
    expect(field).to_have_value("Typed")
    assert stored(library)["creator_name"] == "By hand"


def test_after_other_changes_on_the_page(page, live):
    """INE-07: keywords changed on the same page are no change made elsewhere."""
    url, library = live
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("button", name="Edit keywords of Hook").click()
    page.get_by_role("combobox", name="Add keywords").fill("new")
    page.keyboard.press("Enter")
    expect(page.locator(".keyword-panel .chip")).to_have_count(3)
    page.keyboard.press("Escape")
    label(page, "creator").click()
    panel(page, "creator").get_by_label("Creator").fill("Max")
    page.keyboard.press("Enter")
    expect(page.locator('dd[data-field="creator_name"]')).to_have_text("Max")
    assert stored(library)["keywords"] == ["wall", "metal", "new"]


def test_a_description(page, live):
    """INE-12, AC-9: added, kept on a click outside, saved with line breaks."""
    url, library = live
    page.goto(f"{url}/models/{HOOK}")
    hint = page.get_by_text("Add description")
    page.mouse.move(5, 5)
    expect(hint).to_be_hidden()
    page.locator("h1").hover()
    expect(hint).to_be_visible()
    shot(page, "add-description")
    hint.click()
    field = panel(page, "description").get_by_label("Description")
    expect(panel(page, "description").get_by_role("button", name="Save")).to_be_in_viewport(ratio=1)
    field.fill("Holds")
    field.press("Enter")
    field.press_sequentially("things.")
    shot(page, "description")
    page.locator(".details-main").click(position={"x": 400, "y": 5})
    page.get_by_role("button", name="Change category of Hook").click()
    expect(panel(page, "description").get_by_role("status")).to_have_text("Save or cancel your changes first.")
    expect(page.get_by_role("dialog")).to_have_count(1)
    expect(field).to_have_value("Holds\nthings.")
    questions = []
    page.once("dialog", lambda question: (questions.append(question.type), question.dismiss()))
    page.get_by_role("link", name="Overview").click()
    expect(field).to_be_visible()
    assert questions == ["beforeunload"]
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator(".description")).to_have_text("Holds\nthings.")
    expect(page.get_by_role("heading", name="Description")).to_be_visible()
    page.get_by_role("heading", name="Description").hover()
    expect(label(page, "description").locator("svg")).to_be_visible()
    shot(page, "with-description")
    label(page, "description").click()
    expect(field).to_have_value("Holds\nthings.")
    field.fill("")
    page.get_by_role("button", name="Save").click()
    expect(page.locator(".description")).to_have_count(0)
    assert stored(library)["description"] == ""


def test_one_panel_at_a_time(page, live):
    """AC-11."""
    url, _ = live
    page.goto(f"{url}/models/{HOOK}")
    label(page, "license").click()
    expect(panel(page, "license")).to_be_visible()
    label(page, "creator").click()
    expect(panel(page, "creator")).to_be_visible()
    expect(page.get_by_role("dialog")).to_have_count(1)
    page.get_by_role("button", name="Change category of Hook").click()
    expect(page.get_by_role("dialog", name="Change category of Hook")).to_be_visible()
    expect(page.get_by_role("dialog")).to_have_count(1)
    page.mouse.click(600, 60)
    expect(page.get_by_role("dialog")).to_have_count(0)
    label(page, "license").click()
    expect(page.get_by_role("dialog")).to_have_count(1)
    page.mouse.click(600, 60)
    expect(page.get_by_role("dialog")).to_have_count(0)


def test_the_description_of_a_group(page, live):
    """AC-7."""
    url, library = live
    page.goto(f"{url}/groups/{SHELF}")
    page.locator("h1").hover()
    page.get_by_text("Add description").click()
    panel(page, "description", "Shelf").get_by_label("Description").fill("Hooks and a cloud.")
    shot(page, "group-panel")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator(".description")).to_have_text("Hooks and a cloud.")
    shot(page, "group")
    assert stored(library, "Home/Slatwall/Shelf", "3dbutler-group.json")["description"] == "Hooks and a cloud."


def test_the_pen_and_its_setting(page, live):
    """AC-13, INE-14, INE-15."""
    url, _ = live
    page.goto(url)
    for name in ("Change category of Hook", "Edit keywords of Hook"):
        assert "pen" in cursor(page.get_by_role("button", name=name))
    assert cursor(page.locator(".model-card a").first) == "pointer"
    page.get_by_role("link", name="Settings").click()
    box = page.get_by_label("Force system cursor")
    expect(box).not_to_be_checked()
    shot(page, "settings")
    assert box.bounding_box()["y"] > page.get_by_label("Light").bounding_box()["y"] + 15  # a line of its own
    box.check()
    page.get_by_role("dialog").get_by_role("button", name="Save").click()
    expect(page.locator("html[data-system-cursor]")).to_have_count(1)
    assert cursor(page.get_by_role("button", name="Change category of Hook")) == "pointer"
    page.reload()
    assert cursor(page.get_by_role("button", name="Change category of Hook")) == "pointer"
    page.goto(f"{url}/models/{HOOK}")
    assert cursor(label(page, "license")) == "pointer"
