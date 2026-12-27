"""Step 15 in a real browser: collapsible sections on the group and model pages
(SPEC-044 COL-01 to COL-03, COL-05 to COL-09; AC-1 to AC-3, AC-5 to AC-10)."""

import json
import re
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
GROUP = "9a1e0c6e-0000-4000-8000-000000001511"
CORE = "9a1e0c6e-0000-4000-8000-000000001512"
GEARS = "9a1e0c6e-0000-4000-8000-000000001513"
BASE = "9a1e0c6e-0000-4000-8000-000000001514"
BOX = "9a1e0c6e-0000-4000-8000-000000001515"
OTHER = "9a1e0c6e-0000-4000-8000-000000001516"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    group = library / "Workshop" / "Gear Kit"
    group.mkdir(parents=True)
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Gear Kit", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    make_model(library, "Workshop/Gear Kit/Core", id=CORE, files=("a.stl", "b.stl", "c.stl"))
    make_model(library, "Workshop/Gear Kit/Gear Set", id=GEARS, files=("gear.stl",))
    make_model(library, "Workshop/Gear Kit/Base", id=BASE, files=("base.stl", "plate.stl"))
    make_model(library, "Workshop/Gear Box", id=BOX,
               files=("box.scad", "lid.scad", "box.stl", "lid.stl", "spare.stl", "notes.txt"),
               file_info={"box.scad": {"part_name": "Box"}, "box.stl": {"part_name": "Box"},
                          "lid.scad": {"part_name": "Lid"}, "lid.stl": {"part_name": "Lid"}})
    make_model(library, "Workshop/Pen Tray", id=OTHER, files=("tray.scad", "tray.stl", "readme.txt"))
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


def member(page, member_id):
    return page.locator(f'details.member[data-member="{member_id}"]')


def toggle(page, member_id):
    """The disclosure control of a member: its summary, outside the title link."""
    return member(page, member_id).locator("summary .member-count")


def test_collapse_one_member(page, live):
    """AC-1 (COL-01, COL-02): only that member's table is hidden; its title and count stay."""
    page.goto(f"{live}/groups/{GROUP}")
    toggle(page, CORE).click()
    core = member(page, CORE)
    expect(core.locator("table")).to_be_hidden()
    expect(core.locator("summary")).to_contain_text("Core")
    expect(core.locator("summary")).to_contain_text("3 files")
    expect(member(page, GEARS).locator("table")).to_be_visible()


def test_title_opens_the_member_and_the_control_expands(page, live):
    """AC-2 (COL-01): the title is a link; the control expands; the keyboard works too."""
    page.goto(f"{live}/groups/{GROUP}")
    toggle(page, CORE).click()
    toggle(page, CORE).click()
    expect(member(page, CORE).locator("table")).to_be_visible()
    member(page, CORE).locator("summary").focus()
    page.keyboard.press("Enter")
    expect(member(page, CORE).locator("table")).to_be_hidden()
    member(page, CORE).get_by_role("link", name="Core").click()
    expect(page).to_have_url(f"{live}/models/{CORE}")


def test_first_visit_all_expanded(page, live):
    """AC-3 (COL-03)."""
    page.goto(f"{live}/groups/{GROUP}")
    for member_id in (CORE, GEARS, BASE):
        expect(member(page, member_id).locator("table")).to_be_visible()


def test_state_survives_a_preview_click(page, live):
    """AC-5 (COL-05): previewing a file reloads the page; "Core" stays collapsed."""
    page.goto(f"{live}/groups/{GROUP}")
    toggle(page, CORE).click()
    member(page, GEARS).get_by_role("link", name="Preview gear.stl").click()
    expect(page).to_have_url(re.compile(r"\?preview=.*gear\.stl$"))
    expect(member(page, CORE).locator("table")).to_be_hidden()
    expect(member(page, GEARS).locator("table")).to_be_visible()


def test_state_survives_leaving_and_coming_back(page, live):
    """AC-6 (COL-05)."""
    page.goto(f"{live}/groups/{GROUP}")
    toggle(page, CORE).click()
    toggle(page, GEARS).click()
    page.goto(f"{live}/")
    page.goto(f"{live}/groups/{GROUP}")
    expect(member(page, CORE).locator("table")).to_be_hidden()
    expect(member(page, GEARS).locator("table")).to_be_hidden()
    expect(member(page, BASE).locator("table")).to_be_visible()


def test_state_survives_leaving_right_after_the_click(page, live):
    """COL-05: the browser reports a collapsed member a moment later, perhaps only after the page was left."""
    page.goto(f"{live}/groups/{GROUP}")
    stored = page.evaluate("""(id) => {
        document.querySelector(`details.member[data-member="${id}"] summary`).click();
        window.dispatchEvent(new Event("pagehide"));
        return JSON.stringify(localStorage);
    }""", GEARS)
    assert GEARS in stored


def test_leaving_without_a_change_stores_nothing(page, live):
    """COL-05: a page that was open for long does not overwrite what another one stored meanwhile."""
    page.goto(f"{live}/groups/{GROUP}")
    toggle(page, CORE).click()
    page.wait_for_function("localStorage.length > 0")
    stored = page.evaluate("""() => {
        localStorage.clear();
        window.dispatchEvent(new Event("pagehide"));
        return localStorage.length;
    }""")
    assert stored == 0


def section(page, key):
    return page.locator(f'tbody[data-section="{key}"]')


def section_toggle(page, key):
    return section(page, key).locator("button.section-toggle")


def test_collapse_a_file_section(page, live):
    """AC-7 (COL-07): "Other" collapses to its heading row and expands again."""
    page.goto(f"{live}/models/{BOX}")
    button = section_toggle(page, "other")
    expect(button).to_have_attribute("aria-expanded", "true")
    expect(button).to_have_text("Other files · 1")
    button.click()
    expect(button).to_have_attribute("aria-expanded", "false")
    expect(page.get_by_role("cell", name="notes.txt", exact=True)).to_be_hidden()
    expect(section(page, "other").locator(".group-row")).to_have_text("Other files · 1")
    expect(page.get_by_role("cell", name="box.scad", exact=True)).to_be_visible()
    expect(page.get_by_role("cell", name="box.stl", exact=True)).to_be_visible()
    button.press("Enter")
    expect(page.get_by_role("cell", name="notes.txt", exact=True)).to_be_visible()


def test_file_sections_remembered_per_model(page, live):
    """AC-8 (COL-08)."""
    page.goto(f"{live}/models/{BOX}")
    section_toggle(page, "other").click()
    page.goto(f"{live}/")
    page.goto(f"{live}/models/{BOX}")
    expect(page.get_by_role("cell", name="notes.txt", exact=True)).to_be_hidden()
    page.goto(f"{live}/models/{OTHER}")
    for key in ("cad", "printable", "other"):
        expect(section_toggle(page, key)).to_have_attribute("aria-expanded", "true")
    expect(page.get_by_role("cell", name="readme.txt", exact=True)).to_be_visible()


def test_file_sections_remembered_per_grouping(page, live):
    """AC-9 (COL-08): a part section and the type sections are remembered apart."""
    page.goto(f"{live}/models/{BOX}?group=part")
    section_toggle(page, "Lid").click()
    expect(page.get_by_role("cell", name="lid.stl", exact=True)).to_be_hidden()
    page.get_by_role("link", name="Type", exact=True).click()
    expect(page.get_by_role("cell", name="lid.stl", exact=True)).to_be_visible()
    for key in ("cad", "printable", "other"):
        expect(section_toggle(page, key)).to_have_attribute("aria-expanded", "true")
    page.get_by_role("link", name="Part", exact=True).click()
    expect(section_toggle(page, "Lid")).to_have_attribute("aria-expanded", "false")
    expect(page.get_by_role("cell", name="lid.stl", exact=True)).to_be_hidden()
    expect(page.get_by_role("cell", name="box.stl", exact=True)).to_be_visible()


def test_without_javascript(browser, live):
    """AC-10 (COL-09, COL-06): file sections expanded without a control; members still collapse."""
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    try:
        page.goto(f"{live}/models/{BOX}")
        expect(page.locator("button.section-toggle")).to_have_count(0)
        for name in ("box.scad", "lid.stl", "notes.txt"):
            expect(page.get_by_role("cell", name=name, exact=True)).to_be_visible()
        page.goto(f"{live}/groups/{GROUP}")
        toggle(page, CORE).click()
        expect(member(page, CORE).locator("table")).to_be_hidden()
    finally:
        context.close()
