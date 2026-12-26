"""Step 25d in a real browser: "Edit files" as a dialog and the refinements (SPEC-063 INE-17 to INE-30)."""

import json
import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from conftest import STL_BYTES, make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e94"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e95"


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"25d-{name}.png")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["gift", "wall"],
               description="Two hooks.\nPrint both.")
    make_model(library, "Home/Shelf/Cloud", keywords=["gift"])
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (library / "Home/Shelf/3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    for name in ("screw.stl", "bolt.stl"):
        (library / "Home/Shelf" / name).write_bytes(b"solid x\nendsolid x\n")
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


def edit_files(page, address, title):
    page.goto(address)
    page.get_by_role("link", name="Edit files", exact=True).click()
    dialog = page.get_by_role("dialog", name=f"Edit files of {title}")
    expect(dialog).to_be_visible()
    return dialog


def test_moving_into_member_folders(page, live):
    """AC-15: one dialog all the time."""
    url, library = live
    edit = edit_files(page, f"{url}/groups/{SHELF}", "Shelf")
    shot(page, "group-files")
    for leave in (lambda d: d.get_by_role("link", name="Cancel").click(), lambda d: page.keyboard.press("Escape")):
        edit.get_by_role("link", name="Move own model files into member folders").click()
        move = page.get_by_role("dialog", name="Move own model files into member folders")
        expect(move.get_by_role("cell", name="screw.stl")).to_be_visible()
        expect(page.locator("dialog[open]")).to_have_count(1)
        expect(move.get_by_role("link", name="Cancel")).to_be_focused()
        shot(page, "move")
        leave(move)
        expect(edit.get_by_label("Part name for screw.stl")).to_be_visible()
    assert (library / "Home/Shelf/screw.stl").is_file()
    edit.get_by_role("link", name="Move own model files into member folders").click()
    move.get_by_role("button", name="Move files").click()
    expect(page.locator("dialog")).to_have_count(0)
    expect(page.get_by_role("link", name="screw", exact=True)).to_be_visible()
    expect(page).to_have_url(f"{url}/groups/{SHELF}")
    assert (library / "Home/Shelf/bolt/bolt.stl").is_file()


def test_tidying_leads_back(page, live):
    """INE-17."""
    url, library = live
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    edit.get_by_label("Part name for left.stl").fill("L")
    edit.get_by_label("Part name for right.stl").fill("R")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator("dialog")).to_have_count(0)
    page.get_by_role("link", name="Edit files", exact=True).click()
    edit.get_by_role("link", name="Tidy file names").click()
    tidy = page.get_by_role("dialog", name="Tidy file names of Hook")
    expect(tidy).to_contain_text("Hook - L.stl")
    page.keyboard.press("Escape")
    expect(edit).to_be_visible()
    edit.get_by_role("link", name="Tidy file names").click()
    tidy.get_by_role("button", name="Tidy file names").click()
    expect(page.locator("dialog")).to_have_count(0)
    assert (library / "Home/Hook/Hook - L.stl").is_file()


def test_deleting_a_file_asks_in_its_row(page, live):
    """AC-16."""
    url, library = live
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    trash = edit.get_by_role("button", name="Delete left.stl")
    for leave in ("Enter", "Escape"):
        trash.click()
        expect(edit).to_contain_text("Delete left.stl for good? It cannot be restored.")
        expect(edit.get_by_role("row", name="Delete left.stl").get_by_role("button", name="Cancel")).to_be_focused()
        expect(page.locator("dialog")).to_have_count(1)
        shot(page, "delete-file")
        page.keyboard.press(leave)
        expect(trash).to_be_focused()
    assert (library / "Home/Hook/left.stl").is_file()
    trash.click()
    edit.get_by_role("button", name="Delete", exact=True).click()
    expect(edit.get_by_text("left.stl")).to_have_count(0)
    expect(edit.get_by_text("right.stl")).to_be_visible()
    assert not (library / "Home/Hook/left.stl").exists()
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    expect(page.get_by_role("row", name="left.stl")).to_have_count(0)


def test_typed_part_names(page, live):
    """AC-17, INE-19."""
    url, library = live
    before = (library / "Home/Hook/3dbutler.json").read_bytes()
    page.on("dialog", lambda question: pytest.fail(f"asked by the browser: {question.type}"))
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    field = edit.get_by_label("Part name for left.stl")
    field.fill("arm")
    page.keyboard.press("Escape")
    expect(edit.locator(".form-status")).to_have_text("Part names were changed. Press Esc again to discard them.")
    shot(page, "changed")
    field.press_sequentially("s")
    expect(edit.locator(".form-status")).to_have_text("")
    edit.get_by_role("button", name="Delete right.stl").click()
    expect(edit.locator(".form-status")).to_have_text("Save or cancel your changes first.")
    expect(field).to_have_value("arms")
    field.press("Escape")
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    page.get_by_role("link", name="Edit files", exact=True).click()
    expect(field).to_have_value("")
    field.fill("x")
    edit.get_by_role("link", name="Cancel").click()
    expect(page.locator("dialog")).to_have_count(0)
    assert (library / "Home/Hook/3dbutler.json").read_bytes() == before


def test_a_part_name_used_twice(page, live):
    """The checks while typing work in the dialog; a refused saving keeps the names (INE-19)."""
    url, _ = live
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    edit.get_by_label("Part name for left.stl").fill("arm")
    edit.get_by_label("Part name for right.stl").fill("arm")
    expect(edit.get_by_label("Part name for right.stl")).to_have_attribute("aria-invalid", "true")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(edit.get_by_role("alert")).to_be_visible()
    page.keyboard.press("Escape")
    expect(edit.locator(".form-status")).to_contain_text("Press Esc again")
    edit.get_by_label("Part name for right.stl").fill("leg")
    expect(edit.get_by_label("Part name for left.stl")).not_to_have_attribute("aria-invalid", "true")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator("dialog")).to_have_count(0)
    expect(page.get_by_role("cell", name="leg", exact=True)).to_be_visible()


def test_many_files(page, live):
    """INE-17: "Save" stays in view."""
    url, library = live
    for number in range(80):
        (library / f"Home/Hook/part {number:02}.stl").write_bytes(b"solid x\nendsolid x\n")
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    expect(edit.get_by_role("button", name="Save")).to_be_in_viewport(ratio=1)
    edit.get_by_label("Part name for right.stl").scroll_into_view_if_needed()
    expect(edit.get_by_role("button", name="Save")).to_be_in_viewport(ratio=1)
    edit.get_by_label("Part name for right.stl").fill("r")
    page.keyboard.press("Escape")
    expect(edit.locator(".form-status")).to_be_in_viewport(ratio=1)
    shot(page, "many")


def test_details_pages(page, live):
    """INE-20, INE-21, INE-23."""
    url, _ = live
    page.goto(f"{url}/models/{HOOK}")
    pen = page.get_by_role("button", name="Rename Hook").locator("svg")
    icon = page.locator(".title-row a.icon-link svg").first
    expect(pen).to_be_visible()
    assert pen.bounding_box()["width"] == icon.bounding_box()["width"]
    assert pen.evaluate("e => getComputedStyle(e).color") == icon.evaluate("e => getComputedStyle(e).color")
    text, view = page.locator(".description").bounding_box(), page.locator(".viewer").bounding_box()
    assert text["y"] < view["y"] + view["height"] and text["x"] + text["width"] <= view["x"]
    page.get_by_text("More information").click()
    shot(page, "details")
    page.goto(f"{url}/groups/{SHELF}")
    page.locator(".members").scroll_into_view_if_needed()
    shot(page, "group")
    page.goto(url)
    shot(page, "overview")
    mark = page.locator(".model-card .group-mark")
    # as wide as its text, whatever the width of the system's font
    text, padding = mark.evaluate("""node => {
        const range = document.createRange(), style = getComputedStyle(node);
        range.selectNodeContents(node);
        return [range.getBoundingClientRect().width, parseFloat(style.paddingLeft) + parseFloat(style.paddingRight)];
    }""")
    assert abs(mark.bounding_box()["width"] - text - padding) < 1


def test_renaming_a_keyword(page, live):
    """AC-18, INE-25."""
    url, library = live
    page.goto(f"{url}/keywords")
    chip = page.get_by_role("button", name="Rename gift")
    panel = page.get_by_role("dialog", name="Rename gift")
    chip.click()
    field = panel.get_by_label("New name")
    expect(field).to_be_focused()
    shot(page, "keywords")
    page.keyboard.press("Escape")
    expect(panel).to_be_hidden()
    expect(chip).to_be_focused()
    page.get_by_role("button", name="Rename wall").click()
    chip.click()  # nothing typed: the other one opens
    expect(page.get_by_role("dialog", name="Rename wall")).to_be_hidden()
    field.fill("present")
    page.get_by_role("heading", name="Keywords").click()
    expect(panel.get_by_role("status")).to_have_text("Save or cancel your changes first.")
    field.press("ControlOrMeta+Enter")
    expect(page.locator(".notice")).to_contain_text("2 models")
    record = json.loads((library / "Home/Hook/3dbutler.json").read_text(encoding="utf-8"))
    assert record["keywords"] == ["present", "wall"]
    page.get_by_role("row").filter(has_text="present").get_by_role("link", name="2 models").click()
    expect(page).to_have_url(f"{url}/?kw=present")


def test_grouping_dialog(page, live):
    """INE-24, for a look by hand."""
    url, _ = live
    page.goto(f"{url}/models/{HOOK}")
    page.get_by_role("link", name="Add to a group").click()
    expect(page.get_by_role("dialog", name="Group Hook")).to_be_visible()
    shot(page, "grouping")


def add_files(page, dialog, *paths):
    with page.expect_file_chooser() as chooser:
        dialog.get_by_role("button", name="Add files").click()
    chooser.value.set_files([str(p) for p in paths])


def test_adding_files(page, live, tmp_path):
    """AC-19: the dialog stays; typed part names are saved first; adding the same file again adds a second one."""
    url, library = live
    new = tmp_path / "new" / "lid.stl"
    new.parent.mkdir()
    new.write_bytes(STL_BYTES)
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    edit.get_by_label("Part name for left.stl").fill("arm")
    edit.get_by_role("button", name="Add files").click()
    expect(edit.locator(".form-status")).to_have_text("Save or cancel your changes first.")
    edit.get_by_label("Part name for left.stl").fill("")
    add_files(page, edit, new)
    expect(edit.get_by_label("Part name for lid.stl")).to_be_visible()
    add_files(page, edit, new)
    expect(edit.get_by_label("Part name for lid (2).stl")).to_be_visible()
    shot(page, "added")
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    expect(page.locator("table.files")).to_contain_text("lid (2).stl")
    assert sorted(p.name for p in (library / "Home/Hook").glob("*.stl")) == ["left.stl", "lid (2).stl", "lid.stl", "right.stl"]


def test_adding_the_first_file(page, live, tmp_path):
    """AC-19: a model without files."""
    url, library = live
    for name in ("left.stl", "right.stl"):
        (library / "Home/Hook" / name).unlink()
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    new = tmp_path / "lid.stl"
    new.write_bytes(STL_BYTES)
    edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
    shot(page, "no-files")
    add_files(page, edit, new)
    expect(edit.get_by_role("cell", name="lid.stl", exact=True)).to_be_visible()
    shot(page, "single")


def test_very_long_names(page, live):
    """AC-20: nothing is outside the dialog, also in a small window."""
    url, library = live
    name = "x" * 196 + ".stl"
    (library / "Home/Hook" / name).write_bytes(STL_BYTES)
    record = library / "Home/Hook/3dbutler.json"
    data = json.loads(record.read_text(encoding="utf-8"))
    data["file_info"] = {name: {"part_name": "y" * 150}, "left.stl": {"part_name": "L"}, "right.stl": {"part_name": "R"},
                         "z" * 196 + ".stl": {"part_name": "gone"}}
    record.write_text(json.dumps(data), encoding="utf-8")
    (library / "Home/Shelf" / name).write_bytes(STL_BYTES)
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()

    def inside(dialog):
        assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth")
        outer = dialog.bounding_box()
        for control in dialog.locator("button:visible, a:visible, input:visible, select:visible").all():
            box = control.bounding_box()
            assert box["x"] >= outer["x"] and box["x"] + box["width"] <= outer["x"] + outer["width"]

    for width in (1280, 500):
        page.set_viewport_size({"width": width, "height": 720})
        edit = edit_files(page, f"{url}/models/{HOOK}", "Hook")
        inside(edit)
        edit.get_by_role("button", name=f"Delete {name}").click()
        expect(edit.get_by_role("button", name="Delete", exact=True)).to_be_in_viewport(ratio=1)
        expect(edit.get_by_role("row", name=f"Delete {name}").get_by_role("button", name="Cancel")).to_be_in_viewport(ratio=1)
        inside(edit)
        shot(page, f"long-{width}")
        page.keyboard.press("Escape")
        edit.locator("select").scroll_into_view_if_needed()
        shot(page, f"long-orphans-{width}")
        edit.get_by_role("link", name="Tidy file names").click()
        tidy = page.get_by_role("dialog", name="Tidy file names of Hook")
        expect(tidy).to_be_visible()
        inside(tidy)
        shot(page, f"long-tidy-{width}")
        edit = edit_files(page, f"{url}/groups/{SHELF}", "Shelf")
        inside(edit)
        edit.get_by_role("link", name="Move own model files into member folders").click()
        move = page.get_by_role("dialog", name="Move own model files into member folders")
        expect(move).to_be_visible()
        inside(move)
        shot(page, f"long-move-{width}")


def test_more_information_is_last(page, live):
    """AC-21, INE-28: also the time of the change follows an edited field."""
    url, _ = live
    page.goto(f"{url}/groups/{SHELF}")
    more = page.locator(".more-info")
    assert more.bounding_box()["y"] > page.locator(".members .member").last.bounding_box()["y"]
    page.goto(f"{url}/models/{HOOK}")
    assert more.bounding_box()["y"] > page.locator("table.files").bounding_box()["y"]
    more.locator("summary").click()
    size = "e => parseFloat(getComputedStyle(e).fontSize)"
    files = page.locator("table.files td").first.evaluate(size)
    for part in ("summary", "dt", "dd", "code"):
        assert more.locator(part).first.evaluate(size) < files
    pens = [page.get_by_role("button", name="Rename Hook").locator("svg"),
            page.get_by_role("link", name="Edit files").locator("svg")]
    look = "e => [getComputedStyle(e).width, getComputedStyle(e).height, getComputedStyle(e).color]"
    assert pens[0].evaluate(look) == pens[1].evaluate(look)  # INE-26
    changed = more.locator("dt", has_text="Changed").locator("+ dd")
    before = changed.inner_text()
    page.get_by_role("button", name="Edit creator of Hook").click()
    page.get_by_label("Creator", exact=True).fill("Maker Max")
    page.keyboard.press("Enter")
    expect(changed).not_to_have_text(before)
    expect(more).to_have_attribute("open", "")


def test_pen_on_the_keywords_page(page, live):
    """INE-30."""
    url, _ = live
    page.goto(f"{url}/keywords")
    row = page.get_by_role("row").filter(has_text="gift")
    pen = row.locator(".keyword-name button svg").first
    page.get_by_role("heading", name="Keywords").hover()
    expect(pen).to_be_hidden()
    row.get_by_role("link").hover()
    expect(pen).to_be_visible()
    shot(page, "keyword-pen")
    table, area = page.locator(".keyword-table").bounding_box(), page.locator(".keywords-page").bounding_box()
    assert table["width"] < area["width"] * 0.7
