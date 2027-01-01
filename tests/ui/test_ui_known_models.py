"""The warning about models that are in the library already, in a real browser (specs/areas/adding.md)."""

import plistlib

import pytest
from browser import shot
from conftest import SIDECAR, make_model, put
from downloads import printables, readme
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

RACK = "9a1e0c6e-0000-4000-8000-000000002612"
ADDRESS = "https://www.printables.com/model/1"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=RACK, files=("lid.stl", "photo.jpg"), source_urls=[ADDRESS])
    return serve(library), library


def models(library):
    return sorted(p.parent.relative_to(library).as_posix() for p in library.rglob(SIDECAR))


def with_link(folder):
    (folder / "page.webloc").write_bytes(plistlib.dumps({"URL": ADDRESS}))
    return folder


def add_model(page, base, *files, title=None):
    page.goto(base)
    page.get_by_text("Add", exact=True).click()
    page.get_by_role("link", name="Add model").click()
    dialog = page.get_by_role("dialog", name="Add model")
    dialog.get_by_label("Files", exact=True).set_input_files([str(f) for f in files])
    if title:
        dialog.get_by_label("Title").fill(title)
    dialog.get_by_label("Category").fill("Workshop")
    return dialog


def question(page):
    return page.get_by_role("dialog", name="3D Butler")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_cancel_keeps_everything_and_add_anyway_adds(page, live, tmp_path, scheme):
    """AC-ADD-45 (ADD-55, ADD-56)."""
    page.emulate_media(color_scheme=scheme)
    base, library = live
    folder = put(tmp_path / "new", "extra.stl", "lid.stl")
    dialog = add_model(page, base, folder / "lid.stl", folder / "extra.stl", title="Pot holder")
    dialog.get_by_role("button", name="Add model").click()
    expect(question(page)).to_contain_text("“Lid rack")
    expect(question(page)).to_contain_text("in Home / Kitchen (same file: lid.stl).")
    expect(question(page).get_by_role("button", name="Cancel")).to_be_focused()
    shot(page, f"question-{scheme}")
    assert models(library) == ["Home/Kitchen/Lid rack"]
    page.keyboard.press("Escape")
    expect(question(page)).to_have_count(0)
    expect(dialog.get_by_label("Title")).to_have_value("Pot holder")
    expect(dialog.get_by_label("Category")).to_have_value("Workshop")
    assert dialog.get_by_label("Files", exact=True).evaluate("e => e.files.length") == 2
    dialog.get_by_role("button", name="Add model").click()
    question(page).get_by_role("button", name="Add anyway").click()
    expect(page.get_by_role("heading", name="Pot holder")).to_be_visible()
    assert models(library) == ["Home/Kitchen/Lid rack", "Workshop/Pot holder"]


def test_the_address_in_a_link_file(page, live, tmp_path):
    """AC-ADD-43 (ADD-52)."""
    folder = with_link(put(tmp_path / "new", "new.stl"))
    dialog = add_model(page, live[0], folder / "new.stl", folder / "page.webloc")
    dialog.get_by_role("button", name="Add model").click()
    expect(question(page)).to_contain_text("(same source link)")


def test_the_link_opens_in_a_new_tab(page, live, tmp_path):
    """AC-ADD-46 (ADD-57)."""
    dialog = add_model(page, live[0], put(tmp_path / "new", "new.stl") / "new.stl", title="lid RACK")
    dialog.get_by_role("button", name="Add model").click()
    with page.context.expect_page() as opened:
        question(page).get_by_role("link", name="“Lid rack” opens in a new tab").click()
    expect(opened.value.get_by_role("heading", name="Lid rack")).to_be_visible()
    assert opened.value.url.endswith(f"/models/{RACK}")
    question(page).get_by_role("button", name="Cancel").click()
    expect(dialog.get_by_label("Title")).to_have_value("lid RACK")


def test_nothing_in_common_is_added_at_once(page, live, tmp_path):
    """AC-ADD-50 (ADD-26)."""
    base, library = live
    dialog = add_model(page, base, put(tmp_path / "new", "new.stl") / "new.stl")
    dialog.get_by_role("button", name="Add model").click()
    expect(page.get_by_role("heading", name="new", exact=True)).to_be_visible()
    assert models(library) == ["Home/Kitchen/Lid rack", "Workshop/new"]


def test_several_presses_ask_once(page, live, tmp_path):
    """ADD-55: the answer may take a moment."""
    dialog = add_model(page, live[0], put(tmp_path / "new", "lid.stl") / "lid.stl")
    dialog.locator("form").evaluate("f => { f.requestSubmit(); f.requestSubmit(); }")
    expect(question(page)).to_have_count(1)
    page.wait_for_timeout(300)
    expect(question(page)).to_have_count(1)


@pytest.mark.parametrize("as_page", [True, False])
def test_add_folder_asks(page, live, tmp_path, as_page):
    """AC-ADD-42, AC-ADD-45 (ADD-55, ADD-56), as a page and as a dialog."""
    base, library = live
    folder = put(tmp_path / "Workshop" / "Pot holder", "extra.stl", "lid.stl")
    if as_page:
        page.goto(f"{base}/models/import-folder")
    else:
        page.goto(base)
        page.get_by_text("Add", exact=True).click()
        page.get_by_role("link", name="Add folder").click()
    page.get_by_label("Folder or ZIP archive").fill(str(folder))
    page.get_by_role("button", name="Continue").click()
    title = page.locator("#title")
    title.fill("Holder")
    page.get_by_role("button", name="Add folder").click()
    expect(question(page)).to_contain_text("(same file: lid.stl)")
    question(page).get_by_role("button", name="Cancel").click()
    expect(title).to_have_value("Holder")
    assert models(library) == ["Home/Kitchen/Lid rack"]
    page.get_by_role("button", name="Add folder").click()
    question(page).get_by_role("button", name="Add anyway").click()
    expect(page.get_by_role("heading", name="Holder")).to_be_visible()
    assert len(models(library)) == 2


def test_the_list_of_folders(page, live, tmp_path):
    """AC-ADD-47 (ADD-58)."""
    base, library = live
    source = put(tmp_path / "Downloads", "Lid rack/rack.stl", "Hook/hook.stl", "Pin/pin.stl")
    page.goto(f"{base}/models/import-folder?path={source}")
    expect(page.get_by_role("checkbox", name="Import Lid rack")).not_to_be_checked()
    expect(page.get_by_role("checkbox", name="Import Hook")).to_be_checked()
    shot(page, "list")
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_text("Import finished")).to_be_visible()
    assert models(library) == ["Home/Kitchen/Lid rack", "Hook", "Pin"]
    page.get_by_role("checkbox", name="Import Lid rack").check()
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_text("Import finished")).to_be_visible()
    assert models(library) == ["Home/Kitchen/Lid rack", "Hook", "Lid rack", "Pin"]


def test_seven_models(page, tmp_path, serve):
    """AC-ADD-49 (ADD-55)."""
    library = tmp_path / "library"
    for number in range(7):
        make_model(library, f"Home/Kitchen/Model {number}", source_urls=[ADDRESS])
    folder = with_link(put(tmp_path / "new", "new.stl"))
    dialog = add_model(page, serve(library), folder / "new.stl", folder / "page.webloc")
    dialog.get_by_role("button", name="Add model").click()
    expect(question(page).get_by_role("link")).to_have_count(5)
    expect(question(page)).to_contain_text("and 2 more")
    shot(page, "seven")


@pytest.mark.parametrize(("name", "data"), [("About.PDF", printables(page=ADDRESS + "-pen-tray")),
                                            ("README.txt", readme(link=ADDRESS + "-pen-tray"))])
def test_the_link_in_a_file_of_the_download_is_compared(page, tmp_path, serve, name, data):
    """AC-ADD-71 (RDM-10)."""
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=RACK, files=("lid.stl",), source_urls=[ADDRESS + "-pen-tray"])
    folder = put(tmp_path / "new", "tray.stl")
    (folder / name).write_bytes(data)
    dialog = add_model(page, serve(library), folder / "tray.stl", folder / name, title="Pen tray")
    dialog.get_by_role("button", name="Add model").click()
    expect(question(page)).to_contain_text("same source link")
