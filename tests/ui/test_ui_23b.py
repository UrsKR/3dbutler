"""Step 23b in a real browser: "Add model" as a dialog, with files dropped on it (SPEC-061 AC-20 to AC-25)."""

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
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e43"
GROUP_FILE = "3dbutler-group.json"
CONFIRM = "ControlOrMeta+Enter"


def make_group(root, rel, id):
    directory = root / rel
    directory.mkdir(parents=True)
    data = {"schema_version": 1, "id": id, "title": directory.name,
            "created_at": "2026-01-01T00:00:00+00:00", "updated_at": "2026-01-01T00:00:00+00:00"}
    (directory / GROUP_FILE).write_text(json.dumps(data), encoding="utf-8")


def shot(page, name):
    """Screenshots for a look by hand, only when asked for."""
    if folder := os.environ.get("SHOTS"):
        page.screenshot(path=Path(folder) / f"23b-{name}.png")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Hook")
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


@pytest.fixture
def downloads(tmp_path):
    folder = tmp_path / "downloads"
    (folder / "a folder").mkdir(parents=True)
    for name in ("cable_clip.stl", "other.stl"):
        (folder / name).write_bytes(STL_BYTES)
    (folder / "readme.txt").write_text("Print it.", encoding="utf-8")
    return folder


def open_new(page, url):
    page.goto(url)
    page.get_by_text("Add", exact=True).click()
    page.get_by_role("link", name="Model", exact=True).click()
    dialog = page.get_by_role("dialog", name="Add model")
    expect(dialog).to_be_visible()
    return dialog


def chosen(dialog):
    return dialog.get_by_label("Files", exact=True).evaluate("e => [...e.files].map(f => f.name)")


def drop(page, paths, x, y, let_go=True):
    """A real drag from outside the browser."""
    cdp = page.context.new_cdp_session(page)
    data = {"items": [], "files": [str(p) for p in paths], "dragOperationsMask": 1}
    for kind in ("dragEnter", "dragOver", *(["drop"] if let_go else [])):
        cdp.send("Input.dispatchDragEvent", {"type": kind, "x": x, "y": y, "data": data})


def middle(dialog):
    box = dialog.bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def test_files_give_the_title_and_the_key_creates(page, live, downloads):
    """AC-20, AC-22."""
    url, library = live
    dialog = open_new(page, url)
    expect(dialog.locator("[data-fixed-group]")).to_have_count(0)
    expect(dialog.get_by_label("Keywords")).to_be_hidden()
    shot(page, "empty")
    dialog.get_by_label("Files", exact=True).set_input_files([downloads / "readme.txt", downloads / "cable_clip.stl"])
    expect(dialog.get_by_label("Title")).to_have_value("cable_clip")
    expect(dialog.locator("[data-chosen-files]")).to_have_text("readme.txt, cable_clip.stl")
    shot(page, "chosen")
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    expect(page.locator("h1")).to_have_text("cable_clip")
    assert (library / "cable_clip/cable_clip.stl").is_file()


def test_a_typed_title_stays(page, live, downloads):
    """AC-21, DLG-21: a proposal follows the files, a typed title does not."""
    url, _ = live
    dialog = open_new(page, url)
    files, title = dialog.get_by_label("Files", exact=True), dialog.get_by_label("Title")
    files.set_input_files(downloads / "cable_clip.stl")
    files.set_input_files(downloads / "other.stl")
    expect(title).to_have_value("other")
    title.fill("My clip")
    files.set_input_files(downloads / "cable_clip.stl")
    expect(title).to_have_value("My clip")
    title.fill("")
    files.set_input_files(downloads / "other.stl")
    expect(title).to_have_value("other")


def test_from_a_group(page, live, downloads):
    """AC-23."""
    url, library = live
    page.goto(f"{url}/groups/{SHELF}")
    link = page.get_by_role("link", name="Add model to this group")
    link.click()
    dialog = page.get_by_role("dialog", name="Add model")
    expect(dialog.locator("[data-fixed-group]")).to_have_text("Shelf (Home)")
    expect(dialog.get_by_label("Category", exact=True)).to_have_count(0)
    shot(page, "group")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{url}/groups/{SHELF}")
    link.click()
    dialog.get_by_label("Files", exact=True).set_input_files(downloads / "cable_clip.stl")
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    assert (library / "Home/Shelf/cable_clip/cable_clip.stl").is_file()


def test_the_menu_closes(page, live):
    """DLG-20: Cancel leads back to the page below, the focus to the menu."""
    url, _ = live
    dialog = open_new(page, url)
    dialog.get_by_role("button", name="Cancel").or_(dialog.get_by_role("link", name="Cancel")).click()
    expect(dialog).to_have_count(0)
    expect(page.locator("details.menu")).not_to_have_attribute("open", "")
    expect(page.locator("details.menu > summary")).to_be_focused()


def test_everything_stays_after_a_refusal(page, live, downloads):
    """AC-24."""
    url, library = live
    dialog = open_new(page, url)
    dialog.get_by_label("Files", exact=True).set_input_files(downloads / "readme.txt")
    dialog.get_by_label("Title").fill("Clip")
    dialog.get_by_label("Category", exact=True).fill("Garden")
    page.keyboard.press(CONFIRM)
    expect(dialog.get_by_role("alert").first).to_contain_text("model file")
    assert chosen(dialog) == ["readme.txt"]
    expect(dialog.get_by_label("Title")).to_have_value("Clip")
    expect(dialog.get_by_label("Category", exact=True)).to_have_value("Garden")
    shot(page, "refused")
    dialog.get_by_label("Files", exact=True).set_input_files(downloads / "cable_clip.stl")
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    assert (library / "Garden/Clip/cable_clip.stl").is_file()


def test_a_path_problem_in_the_dialog(page, live):
    """SPEC-048 DEP-13 works in the dialog as on the page."""
    url, _ = live
    dialog = open_new(page, url)
    dialog.get_by_label("Category", exact=True).fill("Home //Lids")
    expect(dialog.locator("[data-path-status]")).to_contain_text("empty level")
    expect(dialog.get_by_role("button", name="Create model")).to_be_disabled()
    dialog.get_by_label("Category", exact=True).fill("Garden")
    expect(dialog.get_by_role("button", name="Create model")).to_be_enabled()


def test_drop_files(page, live, downloads):
    """AC-25: they replace the files chosen before."""
    url, _ = live
    dialog = open_new(page, url)
    dialog.get_by_label("Files", exact=True).set_input_files(downloads / "other.stl")
    drop(page, [downloads / "cable_clip.stl"], *middle(dialog), let_go=False)
    expect(dialog).to_have_class("page-dialog drop-target")
    shot(page, "drop")
    drop(page, [downloads / "cable_clip.stl"], *middle(dialog))
    expect(dialog.get_by_label("Title")).to_have_value("cable_clip")
    expect(dialog).to_have_class("page-dialog")
    assert chosen(dialog) == ["cable_clip.stl"]


def test_drop_beside_the_dialog(page, live, downloads):
    """DLG-25: nothing happens, and the browser does not open the file."""
    url, _ = live
    dialog = open_new(page, url)
    drop(page, [downloads / "cable_clip.stl"], 5, 5)
    page.wait_for_timeout(300)
    expect(dialog).to_be_visible()
    assert chosen(dialog) == [] and page.url.rstrip("/") == url and len(page.context.pages) == 1


def test_drop_a_folder(page, live, downloads):
    """AC-26: its files are chosen, its name is the title, also after a refusal."""
    url, library = live
    folder = downloads / "Cable set"
    folder.mkdir()
    (folder / "readme.txt").write_text("Print it.", encoding="utf-8")
    for name in (".hidden.stl", ".DS_Store", "Thumbs.db"):
        (folder / name).write_bytes(b"x")
    dialog = open_new(page, url)
    drop(page, [folder], *middle(dialog))
    expect(dialog.get_by_label("Title")).to_have_value("Cable set")
    assert chosen(dialog) == ["readme.txt"]
    (folder / "clip.stl").write_bytes(STL_BYTES)
    drop(page, [folder], *middle(dialog))
    expect(dialog.locator("[data-chosen-files]")).to_contain_text("clip.stl")
    assert sorted(chosen(dialog)) == ["clip.stl", "readme.txt"]
    dialog.get_by_label("Category", exact=True).fill("Home")
    dialog.get_by_text("More details").click()
    dialog.get_by_label("Source links").fill("no link")
    page.keyboard.press(CONFIRM)
    expect(dialog.locator(".error")).to_be_visible()
    expect(dialog.get_by_label("Title")).to_have_value("Cable set")
    dialog.get_by_label("Source links").fill("")
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    assert {p.name for p in (library / "Home/Cable set").iterdir()} == {"clip.stl", "readme.txt", "3dbutler.json"}


def test_a_folder_with_many_files(page, live, downloads):
    """AC-26: the browser hands them out in portions of a hundred."""
    url, _ = live
    folder = downloads / "Letters"
    folder.mkdir()
    for number in range(230):
        (folder / f"{number}.stl").write_bytes(STL_BYTES)
    dialog = open_new(page, url)
    drop(page, [folder], *middle(dialog))
    expect(dialog.get_by_label("Title")).to_have_value("Letters")
    assert len(chosen(dialog)) == 230
    expect(dialog.locator("[data-chosen-files]")).to_contain_text("and 220 more")


@pytest.mark.parametrize("case", ["sub-folder", "two folders", "folder and file", "details"])
def test_folders_for_import_folder(page, live, downloads, case):
    """DLG-26: refused with the hint; the files chosen before stay."""
    url, _ = live
    first, second = downloads / "one", downloads / "two"
    for folder in (first, second):
        folder.mkdir()
        (folder / "part.stl").write_bytes(STL_BYTES)
    paths = [first]
    if case == "sub-folder":
        (first / "more").mkdir()
    elif case == "two folders":
        paths.append(second)
    elif case == "folder and file":
        paths.append(downloads / "cable_clip.stl")
    else:
        (first / "3dbutler.json").write_text("{}", encoding="utf-8")
    dialog = open_new(page, url)
    dialog.get_by_label("Files", exact=True).set_input_files(downloads / "other.stl")
    drop(page, paths, *middle(dialog))
    problem = dialog.locator("[data-drop-problem]")
    expect(problem).to_contain_text("Add folder")
    assert chosen(dialog) == ["other.stl"]
    drop(page, [downloads / "cable_clip.stl"], *middle(dialog))
    expect(problem).to_be_empty()


def test_an_empty_folder(page, live, downloads):
    """DLG-26."""
    url, _ = live
    dialog = open_new(page, url)
    drop(page, [downloads / "a folder"], *middle(dialog))
    expect(dialog.locator("[data-drop-problem]")).to_contain_text("no files")


def test_escape_waits_while_the_files_are_copied(page, live, downloads):
    """DLG-20: the dialog does not close under a running import; its result is shown."""
    url, library = live
    dialog = open_new(page, url)
    dialog.get_by_label("Files", exact=True).set_input_files(downloads / "cable_clip.stl")

    def slowly(route):
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        expect(dialog).to_have_attribute("aria-busy", "true")
        route.continue_()

    page.route("**/models", slowly)
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    assert (library / "cable_clip").is_dir()


def test_as_a_page(page, live, downloads):
    """DLG-12: opened by its address, with the same conveniences."""
    url, _ = live
    page.goto(f"{url}/models/new")
    section = page.locator("main > section")
    drop(page, [downloads / "cable_clip.stl"], *middle(section))
    expect(page.get_by_label("Title")).to_have_value("cable_clip")
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    expect(page.locator("h1")).to_have_text("cable_clip")
