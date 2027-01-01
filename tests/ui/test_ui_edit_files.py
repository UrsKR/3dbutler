"""Editing files in the file table, in a real browser (specs/areas/details.md)."""

import json
import re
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


@pytest.fixture
def tray(page, live):
    """The page of the model Pen Tray is open. Returns its folder."""
    url, library = live
    page.goto(f"{url}/models/{TRAY}")
    return library / "Home/Pen Tray"


@pytest.fixture
def fields(page, tray):
    """The fields for the part names of Pen Tray are open. Returns its folder."""
    edit_names(page)
    return tray


@pytest.fixture
def named(page, tray):
    """The parts of Pen Tray have names. Returns its folder."""
    name_parts(page, {"left.stl": "left", "right.stl": "right"})
    return tray


@pytest.fixture
def changed(page, named):
    """A part name is changed, but not saved. Returns the folder of Pen Tray."""
    edit_names(page)
    field(page, "left.stl").fill("x")
    return named


@pytest.fixture
def archive(page, live):
    """Pen Tray has a ZIP archive, too."""
    url, library = live
    folder = library / "Home/Pen Tray"
    with zipfile.ZipFile(folder / "more.zip", "w") as file:
        file.write(folder / "left.stl", "inner.stl")
    rescan(page, url)


def edit_names(page):
    page.get_by_role("button", name="Edit part names").click()
    expect(page.locator(".part-names")).to_be_visible()


def name_parts(page, names):
    edit_names(page)
    for file, name in names.items():
        field(page, file).fill(name)
    page.keyboard.press("Enter")
    expect(page.locator(".part-names")).to_have_count(0)


def field(page, file):
    return page.get_by_label(f"Part name for {file}", exact=True)


def cell(page, file):
    return page.get_by_role("cell", name=file, exact=True)


def labels(page):
    return page.locator(".file-list .part-label")


def names_in(folder):
    record = next(folder.glob("3dbutler*.json"))
    return {name: info["part_name"] for name, info in json.loads(record.read_text(encoding="utf-8")).get("file_info", {}).items()}


def rescan(page, url):
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()


def status(page):
    return page.locator(".part-names .panel-status")


# --- part names (FED-01 to FED-06) --------------------------------------------------------------------------

def test_no_column_for_parts_without_names(page, live):
    """AC-DET-35."""
    url, _ = live
    page.goto(f"{url}/models/{TRAY}")
    expect(cell(page, "left.stl")).to_be_visible()
    expect(page.get_by_role("columnheader", name="Part")).to_have_count(0)


def test_the_pen_leads_to_the_first_field(page, tray):
    """AC-DET-35."""
    edit_names(page)
    expect(field(page, "left.stl")).to_be_focused()
    shot(page, "fields")


def test_naming_all_parts_with_the_keyboard(page, fields):
    """AC-DET-35."""
    page.keyboard.type("left")
    page.keyboard.press("Tab")
    page.keyboard.type("right")
    page.keyboard.press("Enter")
    expect(labels(page)).to_have_text(["left", "right"])
    expect(page.locator(".part-names")).to_have_count(0)
    expect(page.get_by_role("button", name="Edit part names")).to_be_focused()
    expect(page.get_by_role("link", name="Tidy file names")).to_be_visible()  # offered now (TDY-01)
    assert names_in(fields) == {"left.stl": "left", "right.stl": "right"}


def test_the_fields_show_the_names_beside_the_files(page, named):
    """AC-DET-35."""
    edit_names(page)
    for name in ("left", "right"):
        expect(cell(page, f"{name}.stl")).to_be_visible()
        expect(field(page, f"{name}.stl")).to_have_value(name)


def test_no_pen_for_a_single_part(page, live):
    """AC-DET-36."""
    url, _ = live
    page.goto(f"{url}/models/{CLIP}")
    expect(page.get_by_role("button", name="Add files")).to_be_visible()
    expect(page.get_by_role("button", name="Edit part names")).to_have_count(0)


@pytest.fixture
def collapsed(page, tray):
    """The section "Other files" of Pen Tray is collapsed. Returns its heading."""
    heading = page.get_by_role("button", name="Other files · 1")
    heading.click()
    expect(cell(page, "notes.txt")).to_be_hidden()
    return heading


def icons(page):
    return page.locator(".file-list .icon-link:visible")


def test_editing_shows_every_file_and_no_icons(page, collapsed):
    """AC-DET-37."""
    edit_names(page)
    expect(field(page, "notes.txt")).to_be_visible()
    expect(icons(page)).to_have_count(0)


@pytest.mark.parametrize("leave", ["Cancel", "Escape", "a click outside"])
def test_collapsed_sections_and_icons_come_back(page, collapsed, leave):
    """AC-DET-37; INE-33: a click outside ends the editing if nothing was changed."""
    before = icons(page).count()
    edit_names(page)
    if leave == "Cancel":
        page.get_by_role("button", name="Cancel").click()
    elif leave == "Escape":
        page.keyboard.press("Escape")
    else:
        page.get_by_role("heading", name="Files", exact=True).click()
    expect(page.locator(".part-names")).to_have_count(0)
    expect(collapsed).to_have_attribute("aria-expanded", "false")
    expect(cell(page, "notes.txt")).to_be_hidden()
    expect(icons(page)).to_have_count(before)
    if leave != "a click outside":
        expect(page.get_by_role("button", name="Edit part names")).to_be_focused()


@pytest.fixture
def grouped(page, tray):
    """The files of Pen Tray are grouped by part, and one has a name. Returns the rows of the files."""
    name_parts(page, {"right.stl": "a part"})
    page.get_by_role("link", name="Part", exact=True).click()
    rows = page.locator(".files tr:not(.group-row) td:first-child")
    expect(rows).to_have_text(["right.stl", "left.stl", "notes.txt"])
    return rows


def test_the_order_of_the_files_stays(page, grouped):
    """FED-02, FED-03."""
    edit_names(page)
    expect(page.get_by_role("navigation", name="Group files")).to_be_hidden()
    expect(grouped).to_have_text(["right.stl", "left.stl", "notes.txt"])


def test_the_grouping_follows_the_new_names(page, grouped):
    """FED-03, FED-04."""
    edit_names(page)
    field(page, "left.stl").fill("b part")
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.locator(".group-row")).to_have_text(["a part · 1", "b part · 1", "Without part name · 1"])


@pytest.mark.parametrize(("left", "right", "note"), [
    ("", "", "2 CAD or printable files have no part name yet."),
    ("left", "", "1 CAD or printable file has no part name yet."),
    ("left", "Left", "will use the pattern “Pen Tray - part name”."),
])
def test_the_note_follows_what_is_typed(page, fields, left, right, note):
    """AC-DET-38, PRT-08."""
    field(page, "left.stl").fill(left)
    field(page, "right.stl").fill(right)
    expect(page.locator(".naming-note")).to_contain_text(note)


def type_the_same_name(page):
    field(page, "left.stl").fill("left")
    field(page, "right.stl").fill("Left")
    expect(field(page, "left.stl")).to_have_attribute("aria-invalid", "true")


@pytest.fixture
def refused(page, fields):
    """Both parts have the same name in the fields, and "Save" has refused them."""
    type_the_same_name(page)
    page.get_by_role("button", name="Save").click()
    expect(status(page)).not_to_have_text("")


def test_a_name_used_twice_is_marked(page, fields):
    """AC-DET-38, AC-NAM-21, PRT-09."""
    type_the_same_name(page)
    for file in ("left.stl", "right.stl"):
        expect(field(page, file)).to_have_attribute("aria-invalid", "true")
    expect(page.locator(".part-error").first).to_contain_text("already used by right.stl")
    shot(page, "not-possible")


def test_a_name_used_twice_is_not_saved(page, fields):
    """AC-DET-38."""
    type_the_same_name(page)
    page.get_by_role("button", name="Save").click()
    expect(status(page)).to_have_text("Nothing was saved. See the reasons below the fields.")
    assert names_in(fields) == {}


def test_correcting_a_name_removes_the_reasons(page, refused):
    """AC-DET-38."""
    field(page, "right.stl").fill("right")
    expect(field(page, "left.stl")).not_to_have_attribute("aria-invalid", "true")
    expect(status(page)).to_have_text("")


def test_a_corrected_name_can_be_saved(page, refused):
    """AC-DET-38."""
    field(page, "right.stl").fill("right")
    page.get_by_role("button", name="Save").click()
    expect(labels(page)).to_have_text(["left", "right"])


def test_swapping_two_part_names_in_the_fields(page, named):
    """AC-DET-38."""
    name_parts(page, {"left.stl": "right", "right.stl": "left"})
    expect(labels(page)).to_have_text(["right", "left"])


def test_the_view_stays_when_names_are_saved(page, live):
    """AC-DET-39."""
    url, _ = live
    viewer = open_viewer(page, f"{url}/models/{TRAY}?preview=right.stl")
    canvas = viewer.locator("canvas").element_handle()
    name_parts(page, {"left.stl": "left", "right.stl": "foot"})
    expect(viewer.locator(".viewer-name")).to_have_text("foot")  # PNF-05
    expect(viewer.locator(".dimensions")).to_contain_text("mm")
    assert canvas.evaluate("c => c.isConnected")
    expect(viewer.get_by_role("button", name="Use foot as thumbnail")).to_be_visible()


def test_changes_have_to_be_saved_or_cancelled_first(page, changed):
    """AC-DET-39, INE-07, INE-33."""
    page.get_by_role("link", name="Add to a group").click()
    expect(status(page)).to_have_text("Save or cancel your changes first.")
    expect(page.locator("dialog")).to_have_count(0)
    expect(field(page, "left.stl")).to_be_focused()
    shot(page, "changes-first")


def test_escape_drops_the_changes(page, changed):
    """AC-DET-39."""
    page.keyboard.press("Escape")
    expect(labels(page)).to_have_text(["left", "right"])
    assert names_in(changed) == {"left.stl": "left", "right.stl": "right"}


@pytest.fixture
def asked(page):
    """The questions of the browser; each is answered with "Stay"."""
    questions = []
    page.on("dialog", lambda d: (questions.append(d.type), d.dismiss()))
    return questions


def test_leaving_the_page_with_changes_asks(page, changed, asked):
    """AC-DET-21, DET-13."""
    page.get_by_role("link", name="Overview").click()
    page.wait_for_timeout(300)
    assert asked == ["beforeunload"]
    expect(field(page, "left.stl")).to_have_value("x")


def test_leaving_the_page_without_changes_does_not_ask(page, live, changed, asked):
    """AC-DET-21, DET-13."""
    url, _ = live
    page.keyboard.press("Escape")
    page.get_by_role("link", name="Overview").click()
    expect(page).to_have_url(f"{url}/")
    assert asked == []


def test_changed_elsewhere(page, fields):
    """FED-04, MOD-09: what was typed stays."""
    record = fields / "3dbutler.json"
    record.write_text(json.dumps({**json.loads(record.read_text(encoding="utf-8")), "license": "MIT"}), encoding="utf-8")
    field(page, "left.stl").fill("arm")
    page.keyboard.press("Enter")
    expect(status(page)).to_contain_text("Changed elsewhere meanwhile")
    expect(field(page, "left.stl")).to_have_value("arm")


@pytest.fixture(params=[1280, 500])
def many(page, live, request):
    """The page of Pen Tray with many files and a long name is open, in a large or small window. Returns the width."""
    url, library = live
    put(library / "Home/Pen Tray", *(f"part {n:02}.stl" for n in range(40)), "x" * 190 + ".stl")
    rescan(page, url)
    page.set_viewport_size({"width": request.param, "height": 720})
    page.goto(f"{url}/models/{TRAY}")
    return request.param


def test_long_names_wrap(page, many):
    """FED-04, DET-17: nothing is outside the page."""
    edit_names(page)
    shot(page, f"many-{many}")
    assert cell(page, "left.stl").bounding_box()["width"] >= 150
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")


@pytest.mark.parametrize("file", ["left.stl", "right.stl"])
def test_save_stays_in_view(page, many, file):
    """FED-04."""
    edit_names(page)
    field(page, file).scroll_into_view_if_needed()
    expect(page.get_by_role("button", name="Save")).to_be_in_viewport(ratio=1)


@pytest.mark.parametrize("file", ["part 39.stl", "right.stl"])
def test_a_field_is_never_below_the_line_with_save(page, many, file):
    """FED-04."""
    edit_names(page)
    field(page, file).focus()
    box, bar = field(page, file).bounding_box(), page.locator(".part-names .buttons").bounding_box()
    assert box["y"] + box["height"] <= bar["y"]


# --- deleting (FED-07 to FED-09) ----------------------------------------------------------------------------

def trash(page, file):
    return page.get_by_role("button", name=f"Delete {file}")


def confirm_deleting(page, file):
    trash(page, file).click()
    page.get_by_role("button", name="Delete", exact=True).click()


def delete(page, file):
    confirm_deleting(page, file)
    expect(cell(page, file)).to_have_count(0)


@pytest.fixture
def question(page, tray):
    """3D Butler, not the browser, asks whether to delete left.stl. Returns the dialog."""
    page.on("dialog", lambda d: pytest.fail(f"asked by the browser: {d.type}"))
    trash(page, "left.stl").click()
    dialog = page.get_by_role("dialog", name="3D Butler")
    expect(dialog).to_be_visible()
    return dialog


def test_delete_is_hidden_at_first(page, live):
    """AC-DET-40, FED-07."""
    url, _ = live
    page.goto(f"{url}/models/{TRAY}")
    expect(trash(page, "left.stl")).to_have_css("opacity", "0")


def test_pointing_at_a_row_shows_delete(page, tray):
    """AC-DET-40, FED-07: nothing moves."""
    row = page.get_by_role("row", name="left.stl")
    place = row.bounding_box()
    row.hover()
    expect(trash(page, "left.stl")).to_have_css("opacity", "1")
    assert row.bounding_box() == place


def test_pointing_elsewhere_hides_delete(page, tray):
    """AC-DET-40, FED-07."""
    page.get_by_role("row", name="left.stl").hover()
    expect(trash(page, "left.stl")).to_have_css("opacity", "1")
    page.mouse.move(5, 5)
    expect(trash(page, "left.stl")).to_have_css("opacity", "0")


def test_the_focus_in_a_row_shows_delete(page, tray):
    """AC-DET-40, FED-07."""
    page.get_by_role("button", name="Open left.stl").focus()
    expect(trash(page, "left.stl")).to_have_css("opacity", "1")


def test_deleting_asks_first(page, tray, question):
    """AC-DET-40, FED-08: the table stays as it is."""
    red = "e => { const [r, g, b] = getComputedStyle(e).backgroundColor.match(/\\d+/g).map(Number); return r > 2 * g && r > 2 * b; }"
    expect(question).to_contain_text("Delete left.stl for good? It cannot be restored.")
    expect(question.get_by_role("button", name="Cancel")).to_be_focused()
    assert question.get_by_role("button", name="Delete").evaluate(red)
    expect(cell(page, "left.stl")).to_be_visible()
    shot(page, "question")


@pytest.mark.parametrize("leave", ["Enter", "Escape"])
def test_deciding_against_deleting(page, tray, question, leave):
    """AC-DET-40, FED-08: the focus is on "Cancel"."""
    page.keyboard.press(leave)
    expect(question).to_have_count(0)
    expect(trash(page, "left.stl")).to_be_focused()
    assert (tray / "left.stl").is_file()


def test_deleting_a_file(page, tray, question):
    """AC-DET-40, FED-08."""
    question.get_by_role("button", name="Delete").click()
    expect(page.get_by_text("left.stl")).to_have_count(0)
    expect(cell(page, "right.stl")).to_be_visible()
    expect(page.get_by_role("button", name="Edit part names")).to_have_count(0)  # a single part now (FED-01)
    assert not (tray / "left.stl").exists()


@pytest.mark.parametrize(("address", "kinds"), [(f"/models/{TRAY}", 5), (f"/groups/{SHELF}", 3)])
def test_each_icon_has_its_place(page, live, archive, address, kinds):
    """AC-DET-46: in the rows of a model with an archive, and of a group with members."""
    url, _ = live
    order = "Delete", "Unpack", "Tidy name", "Preview", "Open"
    page.goto(url + address)
    for toggle in page.get_by_role("button", name="1 file in more.zip").all():
        toggle.click()
    places = [set() for _ in order]
    for label, x in page.locator(".file-actions [aria-label]").evaluate_all(
            "icons => icons.map(i => [i.ariaLabel, i.getBoundingClientRect()]).map(([l, b]) => [l, Math.round(b.x + b.width / 2)])"):
        places[next(i for i, name in enumerate(order) if label.startswith(name))].add(x)
    found = [place for place in places if place]
    shot(page, f"icons-{kinds}")
    assert len(found) >= kinds and all(len(place) == 1 for place in found), places
    centers = [min(place) for place in found]
    assert centers == sorted(set(centers))


def places_from_delete_to_tidy(page):
    row = page.get_by_role("row", name="notes.txt")
    boxes = (row.get_by_role("button", name=name).bounding_box() for name in ("Delete", "Tidy name", "Open"))
    delete, tidy, opened = (box["x"] + box["width"] / 2 for box in boxes)
    return round((tidy - delete) / ((opened - tidy) / 2))  # "Preview" is between the last two


def test_no_place_for_unpack(page, live):
    """AC-DET-46."""
    url, _ = live
    page.goto(f"{url}/models/{TRAY}")
    shot(page, "nothing-to-unpack")
    assert places_from_delete_to_tidy(page) == 1


def test_a_place_for_unpack_beside_an_archive(page, live, archive):
    """AC-DET-46."""
    url, _ = live
    page.goto(f"{url}/models/{TRAY}")
    assert places_from_delete_to_tidy(page) == 2


PICTURE = "a => a.querySelector('svg').dataset.icon"
BLUE = "a => getComputedStyle(a).color === getComputedStyle(document.querySelector('.auto-thumbnail.active')).color"


def preview_icons(page):
    """Those of left.stl, which is the thumbnail, and of right.stl."""
    return [page.get_by_role("link", name=name, exact=True)
            for name in ("Preview left.stl (current thumbnail)", "Preview right.stl")]


def test_the_icon_of_the_thumbnail(page, live):
    """AC-PRV-24."""
    url, _ = live
    open_viewer(page, f"{url}/models/{TRAY}?preview=right.stl")
    assert [icon.evaluate(PICTURE) for icon in preview_icons(page)] == ["image check", "box"]
    assert [icon.evaluate(BLUE) for icon in preview_icons(page)] == [False, True]


def test_the_icon_of_the_thumbnail_shows_it(page, live):
    """AC-PRV-24."""
    url, _ = live
    viewer = open_viewer(page, f"{url}/models/{TRAY}?preview=right.stl")
    preview_icons(page)[0].click()
    page.mouse.move(5, 5)
    expect(viewer.locator(".viewer-name")).to_have_text("left.stl")
    assert [icon.evaluate(BLUE) for icon in preview_icons(page)] == [True, False]
    shot(page, "thumbnail-shown")


def test_deleting_the_file_in_the_view(page, live):
    """AC-DET-41."""
    url, _ = live
    viewer = open_viewer(page, f"{url}/models/{TRAY}?preview=right.stl")
    expect(viewer.locator(".viewer-name")).to_have_text("right.stl")
    delete(page, "right.stl")
    expect(viewer.locator(".viewer-name")).to_have_text("left.stl")
    expect(viewer).to_have_attribute("data-src", re.compile(r"left\.stl"))
    expect(viewer).to_have_attribute("data-state", "ready", timeout=15000)


def test_deleting_every_file(page, tray):
    """AC-DET-41."""
    for file in ("right.stl", "left.stl", "notes.txt"):
        delete(page, file)
    expect(page.locator(".file-list")).to_contain_text("No files.")
    expect(page.locator(".viewer")).to_contain_text("No 3D preview")
    assert [p.name for p in tray.iterdir()] == ["3dbutler.json"]


def test_deleting_a_file_that_is_gone_tells_the_reason(page, tray):
    """FED-08, TRS-01b. Not with a file that the 3D view loads: Windows does not delete a file that is being read."""
    (tray / "notes.txt").unlink()
    confirm_deleting(page, "notes.txt")
    expect(page.get_by_role("dialog", name="3D Butler")).to_contain_text("notes.txt is not a file of this model.")


def test_a_file_that_is_gone_leaves_the_table(page, tray):
    """FED-08: the table shows what is there."""
    (tray / "notes.txt").unlink()
    confirm_deleting(page, "notes.txt")
    page.get_by_role("dialog", name="3D Butler").get_by_text("notes.txt is not a file").wait_for()
    page.keyboard.press("Escape")
    expect(page.get_by_text("notes.txt")).to_have_count(0)


# --- the heading of the files (FED-10 to FED-12) ------------------------------------------------------------

def add(page, *paths):
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Add files").click()
    chooser.value.set_files([str(p) for p in paths])


@pytest.fixture
def new(tmp_path):
    """A folder with a file to add and one that is left out."""
    folder = put(tmp_path / "new", "lid.stl", ".DS_Store")
    binary_stl(folder / "lid.stl")
    return folder


def test_adding_the_first_file(page, live, new):
    """AC-DET-42."""
    url, _ = live
    page.goto(f"{url}/models/{EMPTY}")
    shot(page, "no-files")
    add(page, new / "lid.stl", new / ".DS_Store")
    expect(cell(page, "lid.stl")).to_be_visible()
    message = page.locator(".file-list .warning")
    expect(message).to_have_text("Not added, because it is a hidden or system file: .DS_Store")
    assert message.bounding_box()["y"] < page.locator("table.files").bounding_box()["y"]
    expect(page.locator(".viewer")).to_have_attribute("data-state", "ready", timeout=15000)
    shot(page, "added")


def test_adding_the_same_file_again(page, live, new):
    """AC-DET-42: the message of the first time is gone."""
    url, library = live
    page.goto(f"{url}/models/{EMPTY}")
    add(page, new / "lid.stl", new / ".DS_Store")
    message = page.locator(".file-list .warning")
    message.wait_for()
    add(page, new / "lid.stl")
    expect(cell(page, "lid (2).stl")).to_be_visible()
    expect(message).to_have_count(0)
    expect(page.get_by_role("button", name="Edit part names")).to_be_visible()
    assert (library / "Home/Empty/lid (2).stl").read_bytes() == (new / "lid.stl").read_bytes()


@pytest.mark.parametrize("leave", ["Cancel", "Escape"])
def test_cancelling_the_tidying(page, live, leave):
    """AC-DET-43."""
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
    expect(cell(page, "old.stl")).to_be_visible()


@pytest.fixture
def shelf(page, live):
    """The page of the group Shelf is open. Returns its folder."""
    url, library = live
    page.goto(f"{url}/groups/{SHELF}")
    return library / "Home/Shelf"


def test_the_files_of_members_cannot_be_deleted(page, live):
    """AC-DET-44."""
    url, _ = live
    page.goto(f"{url}/groups/{SHELF}")
    expect(trash(page, "lid.stl")).to_have_count(1)
    expect(page.get_by_role("button", name=re.compile(r"Delete .*cloud\.stl"))).to_have_count(0)


def test_the_fields_of_a_group(page, shelf):
    """AC-DET-44: only for its own files."""
    edit_names(page)
    expect(page.get_by_role("group", name="Edit part names").get_by_role("textbox")).to_have_count(2)
    shot(page, "group-fields")


def test_naming_the_own_files_of_a_group(page, shelf):
    """AC-DET-44; a collapsed member stays collapsed (COL-05)."""
    member = page.locator("details.member")
    member.locator("summary").click(position={"x": 5, "y": 5})
    expect(member.get_by_text("cloud.stl")).to_be_hidden()
    name_parts(page, {"frame.stl": "frame", "lid.stl": "lid"})
    expect(labels(page)).to_have_text(["frame", "lid"])
    expect(member.get_by_text("cloud.stl")).to_be_hidden()
    assert names_in(shelf) == {"frame.stl": "frame", "lid.stl": "lid"}


def test_adding_a_file_to_a_group(page, shelf, new):
    """AC-DET-44."""
    add(page, put(new, "foot.stl") / "foot.stl")
    expect(page.locator(".file-list").get_by_role("cell", name="foot.stl", exact=True)).to_be_visible()


def test_deleting_a_file_of_a_group(page, shelf):
    """AC-DET-44."""
    delete(page, "frame.stl")
    expect(page.locator(".file-list").get_by_text("frame.stl")).to_have_count(0)
    assert not (shelf / "frame.stl").exists() and (shelf / "Cloud/cloud.stl").is_file()


@pytest.fixture
def page_without_javascript(browser):
    context = browser.new_context(java_script_enabled=False)
    yield context.new_page()
    context.close()


def test_changing_files_without_javascript(page_without_javascript, live):
    """AC-DET-45: what needs JavaScript is not shown."""
    page, (url, _) = page_without_javascript, live
    page.goto(f"{url}/models/{TRAY}")
    expect(cell(page, "left.stl")).to_be_visible()
    expect(page.get_by_role("button", name="Open left.stl")).to_be_visible()
    for name in ("Edit part names", "Add files", "Delete left.stl"):
        expect(page.get_by_role("button", name=name)).to_be_hidden()
