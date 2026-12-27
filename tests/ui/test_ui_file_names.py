"""Part names and tidying in a real browser (specs/areas/file-names.md)."""

import json

import pytest
from browser import shot
from conftest import make_model
from meshes import binary_stl, fcstd
from playwright.sync_api import expect

from threedbutler.sidecar import read_sidecar

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
SHELF = "9a1e0c6e-0000-4000-8000-000000001611"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Pen Tray", id=ID, files=("a.FCStd", "a.stl", "old.stl"),
               file_info={"a.FCStd": {"part_name": "a"}, "old.stl": {"part_name": "old"}})
    return serve(library), library


@pytest.fixture
def live_knight(tmp_path, serve):
    library = tmp_path / "library"
    folder = make_model(library, "Minis/Knight", id=ID, files=())
    for name in ("knight.stl", "STL/sword.stl", "STL/shield.stl", "Supported/Large/knight.stl"):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        binary_stl(folder / name)
    return serve(library), folder


@pytest.fixture
def live_shelf(tmp_path, serve):
    library = tmp_path / "library"
    shelf = make_model(library, "Home/Shelf", id=SHELF, files=("bracket_final2.stl", "shelf.stl"),
                       preview_file="shelf.stl",
                       file_info={"bracket_final2.stl": {"part_name": "bracket"},
                                  "bracket.FCStd": {"part_name": "bracket"}, "shelf.stl": {"part_name": "shelf"}})
    fcstd(shelf / "bracket.FCStd")
    binary_stl(shelf / "bracket_final2.stl")
    (shelf / "README.md").write_text("Shelf", encoding="utf-8")
    return serve(library)


@pytest.fixture
def live_untidy(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Shelf", id=ID, files=("bracket_final2.stl", "shelf.stl", "readme.pdf"),
               file_info={"bracket_final2.stl": {"part_name": "bracket"}, "shelf.stl": {"part_name": "shelf"}})
    return serve(library), library / "Home" / "Shelf"


def file_names(model):
    return sorted(p.name for p in model.iterdir())


def dialog(page):
    """The confirmation dialog of the page itself, titled with the application name (INE-18, INE-11)."""
    box = page.get_by_role("dialog")
    expect(box).to_be_visible()
    expect(box.get_by_role("heading", name="3D Butler")).to_be_visible()
    return box


# --- part names (PRT-03, PRT-08, PRT-09, SUB-03) ------------------------------------------------------------

def test_note_and_duplicates_while_typing(page, live):
    """AC-NAM-02, AC-NAM-21: the note and the duplicate marks follow the input without reloading."""
    url, library = live
    page.goto(f"{url}/models/{ID}/edit")
    note = page.locator(".naming-note")
    expect(note).to_have_text("1 CAD or printable file has no part name yet. Renaming the model names files "
                              "by part name only when all have one.")
    field = page.get_by_label("Part name for a.stl")
    field.fill("OLD")
    expect(note).to_have_text("Every CAD and printable file has a part name, so renaming the model "
                              "will use the pattern “Pen Tray - part name”.")
    expect(field).to_have_attribute("aria-invalid", "true")
    expect(page.get_by_label("Part name for old.stl")).to_have_attribute("aria-invalid", "true")
    expect(page.locator('tr[data-file="a.stl"] .part-error')).to_contain_text("old.stl")
    field.fill("b")
    expect(field).not_to_have_attribute("aria-invalid", "true")
    page.get_by_role("button", name="Save").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    info = json.loads((library / "Pen Tray" / "3dbutler.json").read_text(encoding="utf-8"))["file_info"]
    assert info["a.stl"] == {"part_name": "b"}


def test_list_grouped_by_part(page, live):
    """AC-NAM-01."""
    url, _ = live
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("link", name="Part", exact=True).click()
    expect(page.locator(".group-row")).to_have_text(["a · 1", "old · 1", "Without part name · 1"])
    page.get_by_role("link", name="Type", exact=True).click()
    expect(page.locator(".group-row")).to_have_text(["CAD files · 1", "Printable files · 2"])


def test_part_names_of_files_in_sub_folders(page, live_knight):
    base, folder = live_knight
    page.goto(base)
    page.get_by_role("button", name="Rescan library").click()
    expect(page.get_by_text("1 model gained the files of its sub-folders: Knight.")).to_be_visible()
    shot(page, "rescan")

    page.goto(f"{base}/models/{ID}")
    row = page.get_by_role("row").filter(has=page.get_by_title("Supported/Large/knight.stl", exact=True))
    expect(row).to_contain_text("Supported / Large")
    with page.expect_response(lambda r: r.url.endswith("/files/Supported/Large/knight.stl")) as response:
        page.goto(f"{base}/models/{ID}?preview=Supported/Large/knight.stl")
    assert response.value.ok
    expect(page.locator("canvas").first).to_be_visible()
    shot(page, "details")

    page.goto(f"{base}/models/{ID}/edit")
    expect(page.get_by_text("Files in sub-folders keep their names.")).to_be_visible()
    fields = page.locator('tr[data-file*="/"] input[name="part_name"]')
    expect(fields).to_have_count(3)
    for i in range(3):  # two of them share "STL"; that is allowed
        expect(fields.nth(i)).not_to_have_attribute("aria-invalid", "true")
    shot(page, "edit")
    page.locator('tr[data-file="STL/sword.stl"] input[name="part_name"]').fill("Sword")
    page.get_by_role("button", name="Save").first.click()
    page.wait_for_url(lambda url: not url.endswith("/edit"))
    assert read_sidecar(folder).file_info["STL/sword.stl"]["part_name"] == "Sword"
    assert (folder / "STL" / "sword.stl").is_file()


# --- part names in place of file names (PNF-01, PNF-03, PNF-05) ---------------------------------------------

def test_list_and_view_use_part_names(page, live_shelf):
    """AC-NAM-08, AC-NAM-11: part names in the list with the file name as tooltip; the 3D view names the part."""
    page.goto(f"{live_shelf}/models/{SHELF}")
    expect(page.locator(".files .part-label")).to_have_text(["bracket", "bracket", "shelf"])
    expect(page.locator(".files .part-label").nth(1)).to_have_attribute("title", "bracket_final2.stl")
    expect(page.get_by_role("cell", name="README.md", exact=True)).to_be_visible()
    expect(page.get_by_role("columnheader", name="Part")).to_have_count(0)
    page.get_by_role("link", name="Preview bracket_final2.stl").click()
    expect(page.locator(".viewer-name")).to_have_text("bracket")
    expect(page.locator(".viewer-name")).to_have_attribute("title", "bracket_final2.stl")
    expect(page.get_by_role("button", name="Use bracket as thumbnail")).to_be_visible()
    expect(page.locator(".viewer .dimensions")).to_contain_text("20")  # loaded, so the view works with the label


# --- tidying (TDY-01 to TDY-05) -----------------------------------------------------------------------------

def test_tidy_file_names_from_edit_page(page, live_untidy):
    """AC-NAM-22, TDY-01, TDY-04, TDY-03, TDY-05."""
    url, model = live_untidy
    page.goto(f"{url}/models/{ID}/edit")
    page.get_by_role("link", name="Tidy file names").click()
    expect(page.locator(".rename-files")).to_contain_text("Shelf - readme.pdf")
    page.get_by_role("button", name="Tidy file names").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    assert file_names(model) == ["3dbutler.json", "Shelf - bracket.stl", "Shelf - readme.pdf", "Shelf - shelf.stl"]


def test_tidy_single_file_asks_first(page, live_untidy):
    """AC-NAM-22, AC-NAM-24, TDY-03, TDY-05: cancelling the dialog changes nothing."""
    url, model = live_untidy
    page.goto(f"{url}/models/{ID}")
    page.on("dialog", lambda d: pytest.fail(f"browser dialog shown: {d.message}"))
    button = page.get_by_role("button", name="Tidy name of bracket_final2.stl")
    button.click()
    box = dialog(page)
    expect(box).to_contain_text("Shelf - bracket.stl")
    box.get_by_role("button", name="Cancel").click()
    expect(box).to_be_hidden()
    assert "bracket_final2.stl" in file_names(model)
    button.click()
    dialog(page).get_by_role("button", name="Rename").click()
    # PNF-01, PNF-03: all parts are named, so the row shows the part name, the file name as tooltip
    expect(page.locator('.part-label[title="Shelf - bracket.stl"]')).to_have_text("bracket")
    assert "Shelf - bracket.stl" in file_names(model)
