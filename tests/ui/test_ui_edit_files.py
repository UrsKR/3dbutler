"""Editing files in the file table, in a real browser (specs/SPEC-082-editing-in-the-file-table.md)."""

import json
import zipfile

import pytest
from browser import open_viewer, shot
from conftest import make_group, make_model, put
from meshes import binary_stl
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

TRAY = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e65"
CLIP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e66"
EMPTY = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e67"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e64"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Pen Tray", id=TRAY, files=("left.stl", "right.stl", "notes.txt"))
    for name in ("left.stl", "right.stl"):
        binary_stl(library / "Home/Pen Tray" / name)  # can be shown
    make_model(library, "Home/Clip", id=CLIP, files=("clip.stl", "clip.3mf"))
    make_model(library, "Home/Empty", id=EMPTY, files=())
    make_model(library, "Home/Shelf/Cloud", files=("cloud.stl", "rain.stl"))
    put(make_group(library, "Home/Shelf", id=SHELF), "frame.stl", "lid.stl")
    return serve(library), library


def edit_names(page):
    page.get_by_role("button", name="Edit part names").click()
    expect(page.locator(".part-names")).to_be_visible()


def field(page, file):
    return page.get_by_label(f"Part name for {file}", exact=True)


def names_in(folder):
    record = next(folder.glob("3dbutler*.json"))
    return {name: info["part_name"] for name, info in json.loads(record.read_text(encoding="utf-8")).get("file_info", {}).items()}


def rescan(page, url):
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()


def status(page):
    return page.locator(".part-names .panel-status")


# --- part names (FED-01 to FED-06) --------------------------------------------------------------------------

def test_naming_all_parts_with_the_keyboard(page, live):
    """AC-1."""
    url, library = live
    page.goto(f"{url}/models/{TRAY}")
    expect(page.get_by_role("columnheader", name="Part")).to_have_count(0)
    edit_names(page)
    expect(field(page, "left.stl")).to_be_focused()
    shot(page, "fields")
    page.keyboard.type("left")
    page.keyboard.press("Tab")
    page.keyboard.type("right")
    page.keyboard.press("Enter")
    expect(page.locator(".files .part-label")).to_have_text(["left", "right"])
    expect(page.locator(".part-names")).to_have_count(0)
    expect(page.get_by_role("button", name="Edit part names")).to_be_focused()
    expect(page.get_by_role("link", name="Tidy file names")).to_be_visible()  # offered now (TDY-01)
    assert names_in(library / "Home/Pen Tray") == {"left.stl": "left", "right.stl": "right"}
    edit_names(page)
    for name in ("left", "right"):
        expect(page.get_by_role("cell", name=f"{name}.stl", exact=True)).to_be_visible()
        expect(field(page, f"{name}.stl")).to_have_value(name)


def test_no_pen_for_a_single_part(page, live):
    """AC-2."""
    url, _ = live
    page.goto(f"{url}/models/{CLIP}")
    expect(page.get_by_role("button", name="Add files")).to_be_visible()
    expect(page.get_by_role("button", name="Edit part names")).to_have_count(0)


@pytest.mark.parametrize("leave", ["Cancel", "Escape", "a click outside"])
def test_collapsed_sections_and_icons(page, live, leave):
    """AC-3; INE-33: a click outside ends the editing if nothing was changed."""
    url, _ = live
    page.goto(f"{url}/models/{TRAY}")
    other = page.get_by_role("button", name="Other files · 1")
    other.click()
    expect(page.get_by_role("cell", name="notes.txt", exact=True)).to_be_hidden()
    icons = page.locator(".file-list .icon-link:visible")
    before = icons.count()
    edit_names(page)
    expect(field(page, "notes.txt")).to_be_visible()
    expect(icons).to_have_count(0)
    if leave == "Cancel":
        page.get_by_role("button", name="Cancel").click()
    elif leave == "Escape":
        page.keyboard.press("Escape")
    else:
        page.get_by_role("heading", name="Files", exact=True).click()
    expect(page.locator(".part-names")).to_have_count(0)
    expect(other).to_have_attribute("aria-expanded", "false")
    expect(page.get_by_role("cell", name="notes.txt", exact=True)).to_be_hidden()
    expect(icons).to_have_count(before)
    if leave != "a click outside":
        expect(page.get_by_role("button", name="Edit part names")).to_be_focused()


def test_the_choice_of_the_grouping_waits(page, live):
    """FED-03, and the order of the files stays (FED-02)."""
    url, _ = live
    page.goto(f"{url}/models/{TRAY}")
    edit_names(page)
    field(page, "right.stl").fill("a part")
    page.keyboard.press("Enter")
    page.get_by_role("link", name="Part", exact=True).click()
    rows = page.locator(".files tr:not(.group-row) td:first-child")
    expect(rows).to_have_text(["right.stl", "left.stl", "notes.txt"])
    edit_names(page)
    expect(page.get_by_role("navigation", name="Group files")).to_be_hidden()
    expect(rows).to_have_text(["right.stl", "left.stl", "notes.txt"])
    field(page, "left.stl").fill("b part")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator(".group-row")).to_have_text(["a part · 1", "b part · 1", "Without part name · 1"])


def test_part_names_that_are_not_possible(page, live):
    """AC-4, AC-NAM-21, PRT-08, PRT-09."""
    url, library = live
    page.goto(f"{url}/models/{TRAY}")
    edit_names(page)
    note = page.locator(".naming-note")
    expect(note).to_contain_text("2 CAD or printable files have no part name yet.")
    left, right = field(page, "left.stl"), field(page, "right.stl")
    left.fill("left")
    expect(note).to_contain_text("1 CAD or printable file has no part name yet.")
    right.fill("Left")
    expect(note).to_contain_text("will use the pattern “Pen Tray - part name”.")
    for place in (left, right):
        expect(place).to_have_attribute("aria-invalid", "true")
    expect(page.locator(".part-error").first).to_contain_text("already used by right.stl")
    shot(page, "not-possible")
    page.get_by_role("button", name="Save").click()
    expect(status(page)).to_have_text("Nothing was saved. See the reasons below the fields.")
    assert names_in(library / "Home/Pen Tray") == {}
    right.fill("right")
    expect(left).not_to_have_attribute("aria-invalid", "true")
    expect(status(page)).to_have_text("")
    page.get_by_role("button", name="Save").click()
    expect(page.locator(".files .part-label")).to_have_text(["left", "right"])
    edit_names(page)
    left.fill("right")
    right.fill("left")
    page.keyboard.press("Enter")
    expect(page.locator(".files .part-label")).to_have_text(["right", "left"])


def test_the_view_stays_and_changes_are_kept(page, live):
    """AC-5, INE-07, INE-33."""
    url, library = live
    viewer = open_viewer(page, f"{url}/models/{TRAY}?preview=right.stl")
    canvas = viewer.locator("canvas").element_handle()
    edit_names(page)
    field(page, "left.stl").fill("left")
    field(page, "right.stl").fill("foot")
    page.keyboard.press("Enter")
    expect(viewer.locator(".viewer-name")).to_have_text("foot")  # PNF-05
    expect(viewer.locator(".dimensions")).to_contain_text("mm")
    assert canvas.evaluate("c => c.isConnected")
    viewer.get_by_role("button", name="Use foot as thumbnail").wait_for()
    edit_names(page)
    field(page, "left.stl").fill("x")
    page.get_by_role("link", name="Add to a group").click()
    expect(status(page)).to_have_text("Save or cancel your changes first.")
    expect(page.locator("dialog")).to_have_count(0)
    expect(field(page, "left.stl")).to_be_focused()
    shot(page, "changes-first")
    page.keyboard.press("Escape")
    expect(page.locator(".files .part-label")).to_have_text(["left", "foot"])
    assert names_in(library / "Home/Pen Tray") == {"left.stl": "left", "right.stl": "foot"}


def test_leaving_the_page_asks(page, live):
    """DET-13; not if nothing was changed."""
    url, _ = live
    asked = []
    page.on("dialog", lambda d: (asked.append(d.type), d.dismiss()))
    page.goto(f"{url}/models/{TRAY}")
    edit_names(page)
    field(page, "left.stl").fill("arm")
    page.get_by_role("link", name="Overview").click()
    page.wait_for_timeout(300)
    assert asked == ["beforeunload"]
    expect(field(page, "left.stl")).to_have_value("arm")
    page.keyboard.press("Escape")
    page.get_by_role("link", name="Overview").click()
    expect(page).to_have_url(f"{url}/")
    assert len(asked) == 1


def test_changed_elsewhere(page, live):
    """FED-04, MOD-09: what was typed stays."""
    url, library = live
    page.goto(f"{url}/models/{TRAY}")
    edit_names(page)
    record = library / "Home/Pen Tray/3dbutler.json"
    record.write_text(json.dumps({**json.loads(record.read_text(encoding="utf-8")), "license": "MIT"}), encoding="utf-8")
    field(page, "left.stl").fill("arm")
    page.keyboard.press("Enter")
    expect(status(page)).to_contain_text("Changed elsewhere meanwhile")
    expect(field(page, "left.stl")).to_have_value("arm")


def test_save_stays_in_view(page, live):
    """FED-04; long names wrap, also in a small window, and nothing is outside the page (INE-27)."""
    url, library = live
    put(library / "Home/Pen Tray", *(f"part {n:02}.stl" for n in range(40)), "x" * 190 + ".stl")
    rescan(page, url)
    for width in (1280, 500):
        page.set_viewport_size({"width": width, "height": 720})
        page.goto(f"{url}/models/{TRAY}")
        edit_names(page)
        for file in ("left.stl", "right.stl"):
            field(page, file).scroll_into_view_if_needed()
            expect(page.get_by_role("button", name="Save")).to_be_in_viewport(ratio=1)
        shot(page, f"many-{width}")
        assert page.get_by_role("cell", name="left.stl", exact=True).bounding_box()["width"] >= 150
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        for file in ("part 39.stl", "right.stl"):  # never below the line with "Save"
            field(page, file).focus()
            box, bar = field(page, file).bounding_box(), page.locator(".part-names .buttons").bounding_box()
            assert box["y"] + box["height"] <= bar["y"]


# --- deleting (FED-07 to FED-09) ----------------------------------------------------------------------------

def test_deleting_asks_first(page, live):
    """AC-6, FED-07, FED-08."""
    url, library = live
    page.on("dialog", lambda d: pytest.fail(f"asked by the browser: {d.type}"))
    page.goto(f"{url}/models/{TRAY}")
    trash = page.get_by_role("button", name="Delete left.stl")
    expect(trash).to_have_css("opacity", "0")
    row = page.get_by_role("row", name="left.stl")
    place = row.bounding_box()
    row.hover()
    expect(trash).to_have_css("opacity", "1")
    assert row.bounding_box() == place
    page.mouse.move(5, 5)
    expect(trash).to_have_css("opacity", "0")
    row.get_by_role("button", name="Open left.stl").focus()
    expect(trash).to_have_css("opacity", "1")
    for leave in ("Enter", "Escape"):  # the focus is on "Cancel"
        trash.click()
        question = page.get_by_role("dialog", name="3D Butler")
        expect(question).to_contain_text("Delete left.stl for good? It cannot be restored.")
        expect(question.get_by_role("button", name="Cancel")).to_be_focused()
        expect(page.get_by_role("cell", name="left.stl", exact=True)).to_be_visible()  # the table stays as it is
        red = "e => { const [r, g, b] = getComputedStyle(e).backgroundColor.match(/\\d+/g).map(Number); return r > 2 * g && r > 2 * b; }"
        assert question.get_by_role("button", name="Delete").evaluate(red)
        shot(page, "question")
        page.keyboard.press(leave)
        expect(question).to_have_count(0)
        expect(trash).to_be_focused()
    assert (library / "Home/Pen Tray/left.stl").is_file()
    trash.click()
    page.get_by_role("button", name="Delete", exact=True).click()
    expect(page.get_by_text("left.stl")).to_have_count(0)
    expect(page.get_by_role("cell", name="right.stl", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Edit part names")).to_have_count(0)  # a single part now (FED-01)
    assert not (library / "Home/Pen Tray/left.stl").exists()


def test_each_icon_has_its_place(page, live):
    """AC-12: in the rows of a model with an archive, and of a group with members."""
    url, library = live
    folder = library / "Home/Pen Tray"
    with zipfile.ZipFile(folder / "more.zip", "w") as archive:
        archive.write(folder / "left.stl", "inner.stl")
    rescan(page, url)
    order = "Delete", "Unpack", "Tidy name", "Preview", "Open"
    for address, kinds in ((f"/models/{TRAY}", 5), (f"/groups/{SHELF}", 3)):
        page.goto(url + address)
        for toggle in page.get_by_role("button", name="1 file in more.zip").all():
            toggle.click()
        places = [set() for _ in order]
        for label, x in page.locator(".file-actions [aria-label]").evaluate_all(
                "icons => icons.map(i => [i.ariaLabel, i.getBoundingClientRect()]).map(([l, b]) => [l, Math.round(b.x + b.width / 2)])"):
            places[next(i for i, name in enumerate(order) if label.startswith(name))].add(x)
        found = [place for place in places if place]
        assert len(found) >= kinds and all(len(place) == 1 for place in found), places
        centers = [min(place) for place in found]
        assert centers == sorted(centers)
        shot(page, f"icons-{kinds}")


def test_no_place_for_unpack(page, live):
    """AC-12: only where there is something to unpack."""
    url, library = live
    folder = library / "Home/Pen Tray"

    def steps():
        page.goto(f"{url}/models/{TRAY}")
        row = page.get_by_role("row", name="notes.txt")
        delete, tidy, opened = (row.get_by_role("button", name=name).bounding_box() for name in ("Delete", "Tidy name", "Open"))
        middle = [box["x"] + box["width"] / 2 for box in (delete, tidy, opened)]
        return round((middle[1] - middle[0]) / ((middle[2] - middle[1]) / 2))  # "Preview" is between the last two

    assert steps() == 1
    shot(page, "nothing-to-unpack")
    with zipfile.ZipFile(folder / "more.zip", "w") as archive:
        archive.write(folder / "left.stl", "inner.stl")
    rescan(page, url)
    assert steps() == 2


def test_the_icon_of_the_thumbnail(page, live):
    """AC-13."""
    url, _ = live
    viewer = open_viewer(page, f"{url}/models/{TRAY}?preview=right.stl")
    left = page.get_by_role("link", name="Preview left.stl (current thumbnail)", exact=True)
    right = page.get_by_role("link", name="Preview right.stl", exact=True)
    picture = "a => a.querySelector('svg').dataset.icon"
    blue = "a => getComputedStyle(a).color === getComputedStyle(document.querySelector('.auto-thumbnail.active')).color"
    assert [left.evaluate(picture), right.evaluate(picture)] == ["image check", "box"]
    assert [left.evaluate(blue), right.evaluate(blue)] == [False, True]
    left.click()
    expect(viewer.locator(".viewer-name")).to_have_text("left.stl")
    page.mouse.move(5, 5)
    assert [left.evaluate(blue), right.evaluate(blue)] == [True, False]
    shot(page, "thumbnail-shown")


def test_deleting_the_file_in_the_view(page, live):
    """AC-7."""
    url, library = live
    viewer = open_viewer(page, f"{url}/models/{TRAY}?preview=right.stl")
    expect(viewer.locator(".viewer-name")).to_have_text("right.stl")
    page.get_by_role("button", name="Delete right.stl").click()
    page.get_by_role("button", name="Delete", exact=True).click()
    expect(viewer.locator(".viewer-name")).to_have_text("left.stl")
    expect(viewer).to_have_attribute("data-state", "ready", timeout=15000)
    for file in ("left.stl", "notes.txt"):
        page.get_by_role("button", name=f"Delete {file}").click()
        page.get_by_role("button", name="Delete", exact=True).click()
        expect(page.get_by_role("cell", name=file, exact=True)).to_have_count(0)
    expect(page.locator(".file-list")).to_contain_text("No files.")
    expect(viewer).to_contain_text("No 3D preview")
    assert [p.name for p in (library / "Home/Pen Tray").iterdir()] == ["3dbutler.json"]


def test_a_file_that_is_gone_already(page, live):
    """FED-08, TRS-01b: the reason is told, and the table shows what is there."""
    url, library = live
    page.goto(f"{url}/models/{TRAY}")
    (library / "Home/Pen Tray/left.stl").unlink()
    page.get_by_role("button", name="Delete left.stl").click()
    page.get_by_role("button", name="Delete", exact=True).click()
    message = page.get_by_role("dialog", name="3D Butler")
    expect(message).to_contain_text("left.stl is not a file of this model.")
    page.keyboard.press("Escape")
    expect(page.get_by_text("left.stl")).to_have_count(0)


# --- the heading of the files (FED-10 to FED-12) ------------------------------------------------------------

def add(page, *paths):
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Add files").click()
    chooser.value.set_files([str(p) for p in paths])


def test_adding_the_first_file(page, live, tmp_path):
    """AC-8."""
    url, library = live
    new = put(tmp_path / "new", "lid.stl", ".DS_Store")
    binary_stl(new / "lid.stl")
    viewer = page.locator(".viewer")
    page.goto(f"{url}/models/{EMPTY}")
    shot(page, "no-files")
    add(page, new / "lid.stl", new / ".DS_Store")
    expect(page.get_by_role("cell", name="lid.stl", exact=True)).to_be_visible()
    message = page.locator(".file-list .warning")
    expect(message).to_have_text("Not added, because it is a hidden or system file: .DS_Store")
    assert message.bounding_box()["y"] < page.locator("table.files").bounding_box()["y"]
    expect(viewer).to_have_attribute("data-state", "ready", timeout=15000)
    shot(page, "added")
    add(page, new / "lid.stl")  # the same file again; the message is gone
    expect(page.get_by_role("cell", name="lid (2).stl", exact=True)).to_be_visible()
    expect(message).to_have_count(0)
    expect(page.get_by_role("button", name="Edit part names")).to_be_visible()
    assert (library / "Home/Empty/lid (2).stl").read_bytes() == (new / "lid.stl").read_bytes()


@pytest.mark.parametrize("leave", ["Cancel", "Escape"])
def test_cancelling_the_tidying(page, live, leave):
    """AC-9."""
    url, library = live
    (library / "Home/Clip/clip.stl").rename(library / "Home/Clip/old.stl")
    rescan(page, url)
    page.goto(f"{url}/models/{CLIP}")
    page.get_by_role("link", name="Tidy file names").click()
    dialog = page.get_by_role("dialog", name="Tidy file names of Clip")
    expect(dialog).to_contain_text("Clip.stl")
    if leave == "Cancel":
        dialog.get_by_role("link", name="Cancel").click()
    else:
        page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    expect(page).to_have_url(f"{url}/models/{CLIP}")
    expect(page.get_by_role("cell", name="old.stl", exact=True)).to_be_visible()


def test_the_own_files_of_a_group(page, live, tmp_path):
    """AC-10."""
    url, library = live
    page.goto(f"{url}/groups/{SHELF}")
    expect(page.get_by_role("button", name="Delete cloud.stl")).to_have_count(0)
    member = page.locator("details.member")
    member.locator("summary").click(position={"x": 5, "y": 5})
    expect(member.get_by_text("cloud.stl")).to_be_hidden()
    edit_names(page)
    expect(page.locator(".part-names input")).to_have_count(2)
    shot(page, "group-fields")
    field(page, "frame.stl").fill("frame")
    field(page, "lid.stl").fill("lid")
    page.keyboard.press("Enter")
    expect(page.locator(".file-list .part-label")).to_have_text(["frame", "lid"])
    expect(member.get_by_text("cloud.stl")).to_be_hidden()  # COL-05
    assert names_in(library / "Home/Shelf") == {"frame.stl": "frame", "lid.stl": "lid"}
    add(page, put(tmp_path / "new", "foot.stl") / "foot.stl")
    expect(page.locator(".file-list").get_by_role("cell", name="foot.stl", exact=True)).to_be_visible()
    page.get_by_role("button", name="Delete foot.stl").click()
    page.get_by_role("button", name="Delete", exact=True).click()
    expect(page.locator(".file-list").get_by_text("foot.stl")).to_have_count(0)
    assert not (library / "Home/Shelf/foot.stl").exists() and (library / "Home/Shelf/Cloud/cloud.stl").is_file()


def test_without_javascript(browser, live):
    """AC-11: what needs JavaScript is not shown."""
    url, _ = live
    page = browser.new_context(java_script_enabled=False).new_page()
    page.goto(f"{url}/models/{TRAY}")
    expect(page.get_by_role("cell", name="left.stl", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Open left.stl")).to_be_visible()
    for name in ("Edit part names", "Add files", "Delete left.stl"):
        expect(page.get_by_role("button", name=name)).to_be_hidden()
    page.context.close()
