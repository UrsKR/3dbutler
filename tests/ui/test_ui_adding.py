""""Add model" and the rescan in a real browser (specs/areas/adding.md)."""

import json

import pytest
from browser import shot
from conftest import STL_BYTES, make_group, make_model, put
from downloads import makerworld, printables
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e43"
CONFIRM = "ControlOrMeta+Enter"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live_study(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", keywords=["desk"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return serve(library), library


@pytest.fixture
def live_shelf(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Hook")
    return serve(library), library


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
    page.get_by_role("link", name="Add model").click()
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


@pytest.fixture
def live_shelf_and_downloads(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Hook")
    source = tmp_path / "Downloads"
    put(source, "Kitchen/Lid rack/lid.stl", "Kitchen/Lid rack/notes.txt", "Kitchen/Pot/pot.stl",
        "Box/box.stl", "Box/Lid/lid.stl")
    return serve(library), library, source


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    library.mkdir()
    return serve(library)


@pytest.fixture
def live_details(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Shelf", id=ID)
    return serve(library), library


def drop_folder(library, rel):
    """A folder put into the library with Finder."""
    directory = library / rel
    directory.mkdir(parents=True)
    (directory / "model.stl").write_bytes(STL_BYTES)
    return directory


# --- the dialog (DLG-20 to DLG-24) --------------------------------------------------------------------------

def test_import_dialog(page, live_study, tmp_path):
    """DLG-20, ADD-11: create a model from a file on disk."""
    url, library = live_study
    source = tmp_path / "Downloads" / "tidy.stl"
    source.parent.mkdir()
    source.write_bytes(STL_BYTES)
    page.goto(url)
    page.get_by_text("Add", exact=True).click()  # OVR-17: in the "Add" menu
    page.get_by_role("link", name="Add model").click()
    dialog = page.get_by_role("dialog", name="Add model")  # DLG-20
    dialog.get_by_label("Title").fill("Cable Tidy")
    dialog.get_by_label("Category", exact=True).fill("Home / Study")  # DEP-06
    dialog.get_by_label("Files").set_input_files(str(source))
    dialog.get_by_role("button", name="Add model").click()
    page.wait_for_url("**/models/*")
    assert page.locator("h1").inner_text() == "Cable Tidy"
    assert (library / "Home" / "Study" / "Cable Tidy" / "tidy.stl").exists()


def test_files_give_the_title_and_the_key_creates(page, live_shelf, downloads):
    """AC-ADD-05, AC-ADD-07, DLG-20."""
    url, library = live_shelf
    dialog = open_new(page, url)
    expect(dialog.locator("[data-fixed-group]")).to_have_count(0)
    expect(dialog.locator("details")).to_have_count(0)
    shot(page, "empty")
    dialog.get_by_label("Files", exact=True).set_input_files([downloads / "readme.txt", downloads / "cable_clip.stl"])
    expect(dialog.get_by_label("Title")).to_have_value("cable_clip")
    expect(dialog.locator("[data-chosen-files]")).to_have_text("readme.txt, cable_clip.stl")
    shot(page, "chosen")
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    expect(page.locator("h1")).to_have_text("cable_clip")
    assert (library / "cable_clip/cable_clip.stl").is_file()


def test_a_typed_title_stays(page, live_shelf, downloads):
    """AC-ADD-07, DLG-21: a proposal follows the files, a typed title does not."""
    url, _ = live_shelf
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


def test_add_model_dialog_from_a_group(page, live_shelf, downloads):
    """AC-ADD-16, AC-GRP-34 (MEM-15)."""
    url, library = live_shelf
    page.goto(f"{url}/groups/{SHELF}")
    link = page.get_by_role("link", name="Add model to this group")
    link.click()
    page.get_by_role("link", name="A new model").click()
    dialog = page.get_by_role("dialog", name="Add model", exact=True)
    expect(dialog.locator("[data-fixed-group]")).to_have_text("Shelf (Home)")
    expect(dialog.get_by_label("Category", exact=True)).to_have_count(0)
    shot(page, "group")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{url}/groups/{SHELF}")
    link.click()
    page.get_by_role("link", name="A new model").click()
    dialog.get_by_label("Files", exact=True).set_input_files(downloads / "cable_clip.stl")
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    assert (library / "Home/Shelf/cable_clip/cable_clip.stl").is_file()


def test_the_menu_closes(page, live_shelf):
    """DLG-20: Cancel leads back to the page below, the focus to the menu."""
    url, _ = live_shelf
    dialog = open_new(page, url)
    dialog.get_by_role("button", name="Cancel").or_(dialog.get_by_role("link", name="Cancel")).click()
    expect(dialog).to_have_count(0)
    expect(page.locator("details.menu")).not_to_have_attribute("open", "")
    expect(page.locator("details.menu > summary")).to_be_focused()


def test_everything_stays_after_a_refusal(page, live_shelf, downloads):
    """AC-ADD-06."""
    url, library = live_shelf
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


def test_a_path_problem_in_the_dialog(page, live_shelf):
    """DEP-13 works in the dialog as on the page."""
    url, _ = live_shelf
    dialog = open_new(page, url)
    dialog.get_by_label("Category", exact=True).fill("Home //Lids")
    expect(dialog.locator("[data-path-status]")).to_contain_text("empty level")
    expect(dialog.get_by_role("button", name="Add model")).to_be_disabled()
    dialog.get_by_label("Category", exact=True).fill("Garden")
    expect(dialog.get_by_role("button", name="Add model")).to_be_enabled()


def test_escape_waits_while_the_files_are_copied(page, live_shelf, downloads):
    """DLG-20: the dialog does not close under a running import; its result is shown."""
    url, library = live_shelf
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


def test_add_model_as_a_page(page, live_shelf, downloads):
    """DLG-12: opened by its address, with the same conveniences."""
    url, _ = live_shelf
    page.goto(f"{url}/models/new")
    section = page.locator("main > section")
    drop(page, [downloads / "cable_clip.stl"], *middle(section))
    expect(page.get_by_label("Title")).to_have_value("cable_clip")
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    expect(page.locator("h1")).to_have_text("cable_clip")


def test_the_hint_in_add_model(page, live_shelf_and_downloads):
    """AC-ADD-11 in "Add model": also for a title proposed from the files."""
    url, library, source = live_shelf_and_downloads
    make_model(library, "lid")
    page.goto(url)
    page.get_by_text("Add", exact=True).click()
    page.get_by_role("link", name="Add model").click()
    dialog = page.get_by_role("dialog", name="Add model")
    dialog.get_by_label("Files", exact=True).set_input_files(source / "Kitchen/Lid rack/lid.stl")
    hint = dialog.locator("[data-name-hint]")
    expect(hint).to_have_text("The folder will be called “lid (2)”, because “lid” already exists.")
    shot(page, "name-taken-model")
    dialog.get_by_label("Category", exact=True).fill("Home")
    expect(hint).to_be_empty()


def test_files_of_3d_butler_are_refused_and_the_input_stays(page, live):
    """AC-ADD-32."""
    page.goto(live)
    page.goto(f"{live}/models/new")
    page.locator("input[type=file]").set_input_files([
        {"name": "clip.stl", "mimeType": "model/stl", "buffer": STL_BYTES},
        {"name": "3dbutler-ignore.json", "mimeType": "application/json", "buffer": b"{}"}])
    page.get_by_role("button", name="Add model").last.click()
    expect(page.get_by_role("alert").first).to_contain_text("3dbutler-ignore.json")
    expect(page.locator("#title")).to_have_value("clip")


# --- dropping files (DLG-25, DLG-26) ------------------------------------------------------------------------

def test_drop_files(page, live_shelf, downloads):
    """AC-ADD-08: they replace the files chosen before."""
    url, _ = live_shelf
    dialog = open_new(page, url)
    dialog.get_by_label("Files", exact=True).set_input_files(downloads / "other.stl")
    drop(page, [downloads / "cable_clip.stl"], *middle(dialog), let_go=False)
    expect(dialog).to_have_class("page-dialog drop-target")
    shot(page, "drop")
    drop(page, [downloads / "cable_clip.stl"], *middle(dialog))
    expect(dialog.get_by_label("Title")).to_have_value("cable_clip")
    expect(dialog).to_have_class("page-dialog")
    assert chosen(dialog) == ["cable_clip.stl"]


@pytest.fixture
def printables_folder(tmp_path):
    folder = put(tmp_path / "77-pen-tray_model_files", "tray.stl")
    (folder / "about.pdf").write_bytes(printables())
    return folder


def test_the_title_in_a_pdf_of_printables(page, live_shelf, printables_folder):
    """AC-ADD-72 (RDM-11): for files that are chosen and for a folder that is dropped."""
    title = "Pen Tray (with a Lid)"
    dialog = open_new(page, live_shelf[0])
    dialog.get_by_label("Files", exact=True).set_input_files(list(printables_folder.iterdir()))
    expect(dialog.get_by_label("Title")).to_have_value(title)
    dialog.get_by_label("Title").fill("")
    drop(page, [printables_folder], *middle(dialog))
    expect(dialog.get_by_label("Title")).to_have_value(title)


def test_the_title_in_a_3mf_file_of_makerworld(page, live_shelf, tmp_path):
    """AC-ADD-74 (RDM-11)."""
    (tmp_path / "Pen+Tray.3mf").write_bytes(makerworld(Title="Pen Tray V2"))
    dialog = open_new(page, live_shelf[0])
    dialog.get_by_label("Files", exact=True).set_input_files(tmp_path / "Pen+Tray.3mf")
    expect(dialog.get_by_label("Title")).to_have_value("Pen Tray V2")


def test_the_category_in_a_pdf_of_printables(page, live_shelf, printables_folder, downloads, tmp_path):
    """AC-ADD-75, AC-ADD-77, AC-ADD-79 (PCA-04)."""
    dialog = open_new(page, live_shelf[0])
    files, category = dialog.get_by_label("Files", exact=True), dialog.get_by_label("Category", exact=True)
    files.set_input_files(list(printables_folder.iterdir()))
    expect(category).to_have_value("Household / Office")
    expect(dialog.get_by_text("New: Household / Office.")).to_be_visible()
    shot(page, "category")
    files.set_input_files(downloads / "cable_clip.stl")
    expect(category).to_have_value("")
    expect(dialog.get_by_text("Uncategorized: directly in the library folder.")).to_be_visible()
    files.set_input_files(list(printables_folder.iterdir()))
    expect(category).to_have_value("Household / Office")
    for typed in ("", "Workshop"):
        category.fill(typed)
        files.set_input_files(downloads / "cable_clip.stl")
        with page.expect_response("**/models/new/proposed"):
            files.set_input_files(list(printables_folder.iterdir()))
        page.wait_for_timeout(200)
        expect(category).to_have_value(typed)
    dialog.get_by_role("link", name="Cancel").click()
    expect(dialog).to_have_count(0)
    page.get_by_text("Add", exact=True).click()
    page.get_by_role("link", name="Add model").click()  # what was typed in the last dialog no longer counts
    dialog.get_by_label("Files", exact=True).set_input_files(list(printables_folder.iterdir()))
    expect(dialog.get_by_label("Category", exact=True)).to_have_value("Household / Office")


def test_an_emptied_category_before_files_are_chosen(page, live_shelf, printables_folder):
    """AC-ADD-79 (PCA-04)."""
    dialog = open_new(page, live_shelf[0])
    category = dialog.get_by_label("Category", exact=True)
    category.fill("Home")
    category.fill("")
    dialog.get_by_label("Files", exact=True).set_input_files(list(printables_folder.iterdir()))
    expect(dialog.get_by_label("Title")).to_have_value("Pen Tray (with a Lid)")
    expect(category).to_have_value("")


def test_a_typed_title_stays_with_a_pdf_of_printables(page, live_shelf, printables_folder):
    """AC-ADD-72 (RDM-11): also if it is typed while the PDF is read."""
    dialog = open_new(page, live_shelf[0])
    waiting = []
    page.route("**/models/new/proposed", lambda route: waiting.append(route))
    with page.expect_request("**/models/new/proposed"):
        dialog.get_by_label("Files", exact=True).set_input_files(list(printables_folder.iterdir()))
    expect(dialog.get_by_label("Title")).to_have_value("tray")
    dialog.get_by_label("Title").fill("Mine")
    with page.expect_response("**/models/new/proposed"):
        waiting[0].continue_()
    page.wait_for_timeout(200)
    expect(dialog.get_by_label("Title")).to_have_value("Mine")


def test_other_files_chosen_while_the_pdf_is_read(page, live_shelf, printables_folder, downloads):
    """RDM-11: the late answer does not count for them."""
    dialog = open_new(page, live_shelf[0])
    waiting = []
    page.route("**/models/new/proposed", lambda route: waiting.append(route))
    with page.expect_request("**/models/new/proposed"):
        dialog.get_by_label("Files", exact=True).set_input_files(list(printables_folder.iterdir()))
    dialog.get_by_label("Files", exact=True).set_input_files(downloads / "cable_clip.stl")
    with page.expect_response("**/models/new/proposed"):
        waiting[0].continue_()
    page.wait_for_timeout(200)
    expect(dialog.get_by_label("Title")).to_have_value("cable_clip")


def test_drop_beside_the_dialog(page, live_shelf, downloads):
    """DLG-25: nothing happens, and the browser does not open the file."""
    url, _ = live_shelf
    dialog = open_new(page, url)
    drop(page, [downloads / "cable_clip.stl"], 5, 5)
    page.wait_for_timeout(300)
    expect(dialog).to_be_visible()
    assert chosen(dialog) == [] and page.url.rstrip("/") == url and len(page.context.pages) == 1


def test_drop_a_folder(page, live_shelf, downloads):
    """AC-ADD-08: its files are chosen, its name is the title, also after a refusal."""
    url, library = live_shelf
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
    dialog.get_by_label("Category", exact=True).fill("x" * 300)
    page.keyboard.press(CONFIRM)
    expect(dialog.locator(".error")).to_be_visible()
    expect(dialog.get_by_label("Title")).to_have_value("Cable set")
    dialog.get_by_label("Category", exact=True).fill("Home")
    expect(dialog.get_by_text("Existing: Home.")).to_be_visible()  # until then, the field counts as wrong
    page.keyboard.press(CONFIRM)
    page.wait_for_url("**/models/*")
    assert {p.name for p in (library / "Home/Cable set").iterdir()} == {"clip.stl", "readme.txt", "3dbutler.json"}


def test_a_folder_with_many_files(page, live_shelf, downloads):
    """AC-ADD-08: the browser hands them out in portions of a hundred."""
    url, _ = live_shelf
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
def test_folders_for_import_folder(page, live_shelf, downloads, case):
    """DLG-26: refused with the hint; the files chosen before stay."""
    url, _ = live_shelf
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


def test_an_empty_folder(page, live_shelf, downloads):
    """DLG-26."""
    url, _ = live_shelf
    dialog = open_new(page, url)
    drop(page, [downloads / "a folder"], *middle(dialog))
    expect(dialog.locator("[data-drop-problem]")).to_contain_text("no files")


# --- a rescan (ADD-01, ADD-09) ------------------------------------------------------------------------------

def test_rescan_adopts_and_reports(page, live_details):
    """AC-ADD-01, AC-SRT-19, ADD-09."""
    url, library = live_details
    page.goto(f"{url}/")
    hook = drop_folder(library, "Home/Hook")
    drop_folder(library, "Toys")  # model files next to a model (LIB-13)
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


def test_rescan_from_details_page_stays_there(page, live_details):
    """OVR-11 with ADD-09: the same page, with the message."""
    url, library = live_details
    page.goto(f"{url}/models/{ID}")
    drop_folder(library, "Home/Hook")
    page.get_by_role("button", name="Rescan library").click()
    expect(page).to_have_url(f"{url}/models/{ID}?rescanned=1")
    expect(page.get_by_text("1 model was adopted")).to_be_visible()
