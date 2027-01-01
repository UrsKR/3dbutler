"""The category proposed from the PDF of Printables (specs/areas/adding.md, PCA-01 to PCA-07)."""

import html
import io
import re
import zipfile

import pytest
from conftest import client_for, import_page, make_group, make_model, put
from downloads import makerworld, printables

from threedbutler.bulk_import import Progress, preview_bulk
from threedbutler.category_paths import fitting
from threedbutler.download_details import category_in, read
from threedbutler.library import Library

SHELF = "9a1e0c6e-0000-4000-8000-000000003101"
KITCHEN = printables(category="Household > Kitchen")


@pytest.fixture
def web(config_dir, library):
    """A client for a library with a model in each of these categories."""
    def make(*categories):
        for category in categories:
            make_model(library, f"{category}/Spoon")
        return client_for(config_dir, library)
    return make


def download(folder, *pdfs):
    put(folder, "tray.stl")
    for number, data in enumerate(pdfs or [KITCHEN]):
        (folder / f"{number}.pdf").write_bytes(data)
    return folder


def field(page) -> tuple[str, str]:
    """The category in the form and the line below it."""
    value = re.search(r'<input id="category" name="category" value="([^"]*)"', page.text)[1]
    line = re.search(r'id="category-status"[^>]*>(.*?)</p>', page.text)[1]
    return html.unescape(value), html.unescape(line)


def chosen(http, path, **params) -> str:
    return field(http.get("/models/import-folder", params={"path": str(path), **params}))[0]


def in_add_model(http, *uploads) -> str:
    files = [("files", (f"{n}.pdf", data)) for n, data in enumerate(uploads)]
    return http.post("/models/new/proposed", files=files).json()["category"]


# --- what the PDF says (PCA-01) ---------------------------------------------------------------------------------

@pytest.mark.parametrize(("line", "levels"), [
    ("Household >  Kitchen ", ("Household", "Kitchen")),
    ("Seasonal designs > Winter & Christmas", ("Seasonal designs", "Winter & Christmas")),
    ("Hobby > RC/Robotics", ("Hobby", "RC-Robotics")), ("Hobby > ...", None), (None, None)])
def test_the_category_in_a_pdf(line, levels):
    """PCA-01, LIB-05: a "/" is no further level."""
    assert read("a.pdf", io.BytesIO(printables(category=line))).category == levels


def test_pdfs_that_contradict_each_other():
    """AC-ADD-81 (PCA-01)."""
    office = printables()

    def both(*data):
        return category_in(read("a.pdf", io.BytesIO(each)) for each in data)

    assert both(KITCHEN, KITCHEN) == ("Household", "Kitchen")
    assert both(KITCHEN, office) is None and both(makerworld()) is None


# --- categories of the library (PCA-02) -------------------------------------------------------------------------

@pytest.mark.parametrize(("categories", "found"), [
    (["Home/Kitchen"], "Home/Kitchen"), (["home/KITCHEN"], "home/KITCHEN"), (["Kitchen"], "Kitchen"),
    (["Home/Kitchen", "Household/Kitchen"], "Household/Kitchen"), (["Home/Kitchen", "household/kitchen"], "household/kitchen"),
    (["Home/Kitchen", "Garden/Kitchen"], None), (["Home/Kitchens"], None), (["Household"], None), ([], None),
    (["Household/Kitchen/Lids", "Household/Kitchen"], "Household/Kitchen")])
def test_the_category_that_fits(categories, found):
    """AC-ADD-75, AC-ADD-76, AC-ADD-77 (PCA-02)."""
    fits = fitting(("Household", "Kitchen"), [tuple(each.split("/")) for each in categories])
    assert fits == (tuple(found.split("/")) if found else None)


def test_composed_and_decomposed_letters_are_the_same():
    """PCA-02: macOS may hand out names with decomposed letters."""
    assert fitting(("Haus", "K\u00fcche"), [("Wohnen", "Ku\u0308che")]) == ("Wohnen", "Ku\u0308che")


# --- a single model (PCA-03 to PCA-05) --------------------------------------------------------------------------

def test_both_ways_propose_a_category_of_the_library(web, tmp_path):
    """AC-ADD-75 (PCA-02, PCA-04); a level between two others counts, too."""
    http = web("Home/Kitchen/Lids")
    folder = download(tmp_path / "Downloads/holder")
    assert chosen(http, folder) == in_add_model(http, KITCHEN) == "Home / Kitchen"


def test_the_path_in_the_pdf(web, tmp_path):
    """AC-ADD-77 (PCA-03)."""
    http = web("Home/Kitchen", "Garden/Kitchen", "Household")
    page = http.get("/models/import-folder", params={"path": str(download(tmp_path / "Downloads/holder"))})
    assert field(page) == ("Household / Kitchen", "Existing: Household. New: Kitchen.")
    assert in_add_model(http, KITCHEN) == "Household / Kitchen"


def test_a_path_that_cannot_be_used(web, library, tmp_path):
    """PCA-03: "Household" is a model."""
    make_model(library, "Household")
    http = web()
    page = http.get("/models/import-folder", params={"path": str(download(tmp_path / "Downloads/holder"))})
    assert page.status_code == 200 and field(page)[0] == in_add_model(http, KITCHEN) == ""


def test_the_folders_above_come_first(web, tmp_path):
    """AC-ADD-78 (PCA-05)."""
    http = web("Home/Kitchen")
    assert chosen(http, download(tmp_path / "Downloads/Garage/Shelves/holder")) == "Garage / Shelves"


def test_an_archive(web, tmp_path):
    """PCA-05, ADD-64."""
    http = web("Home/Kitchen")
    folder = download(tmp_path / "holder")
    for name in ("Downloads/holder.zip", "Downloads/Garage/holder.zip"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(tmp_path / name, "w") as archive:
            for path in folder.iterdir():
                archive.write(path, path.name)
    assert chosen(http, tmp_path / "Downloads/holder.zip") == "Home / Kitchen"
    assert chosen(http, tmp_path / "Downloads/Garage/holder.zip") == "Garage"


@pytest.mark.parametrize("typed", ["", "Workshop"])
def test_what_the_user_typed_stays(web, library, tmp_path, typed):
    """AC-ADD-79 (PCA-04): also an emptied field, in the preview and in the new model."""
    http = web("Home/Kitchen")
    folder = str(download(tmp_path / "Downloads/holder"))
    data = {"path": folder, "previewed": folder, "title": "Holder", "category": typed}
    assert chosen(http, **data) == typed
    http.post("/models/import-folder", data=data)
    assert (library / typed / "Holder/tray.stl").is_file()


def test_an_unclear_folder(web, tmp_path):
    """PCA-04: also while 3D Butler asks what the folder is."""
    http = web("Home/Kitchen")
    folder = download(tmp_path / "Downloads/holder")
    put(folder, "Lid/lid.stl")
    page = http.get("/models/import-folder", params={"path": str(folder)})
    assert "What is this folder?" in page.text and field(page)[0] == "Home / Kitchen"


def test_a_member_of_a_group_has_no_category(web, library, tmp_path):
    """PCA-04, DLG-23."""
    make_group(library, "Shelf", id=SHELF)
    http = web("Home/Kitchen")
    folder = str(download(tmp_path / "Downloads/holder"))
    page = http.get("/models/import-folder", params={"path": folder, "group": SHELF})
    assert page.status_code == 200 and 'name="category"' not in page.text
    http.post("/models/import-folder", data={"path": folder, "previewed": folder, "title": "Holder", "group": SHELF})
    assert (library / "Shelf/Holder/tray.stl").is_file()


def test_pdfs_without_a_common_category(web, tmp_path):
    """AC-ADD-81 (PCA-01)."""
    http = web("Home/Kitchen")
    none = printables(category=None)
    assert chosen(http, download(tmp_path / "Downloads/a", none)) == in_add_model(http, none) == ""
    assert chosen(http, download(tmp_path / "Downloads/b", KITCHEN, printables())) == in_add_model(http, KITCHEN, printables()) == ""


# --- several folders (PCA-06) -----------------------------------------------------------------------------------

def paths(library, source, **values):
    categories = [level.path for level in Library(library).category_tree().levels()]
    return {row.relative: row for row in preview_bulk(library, source, categories=categories, **values).rows}


def test_the_list(library, tmp_path):
    """AC-ADD-80 (PCA-06)."""
    source = tmp_path / "Downloads"
    download(source / "holder")
    download(source / "Garage/rack")
    (source / "Garage/0.pdf").write_bytes(KITCHEN)  # says nothing about the folders in it
    assert [row.path for row in paths(library, source).values()] == [("Garage",), ()]
    make_model(library, "Home/Kitchen/Spoon")
    found = paths(library, source)
    assert found["holder"].path == ("Home", "Kitchen") and found["Garage/rack"].path == ("Garage",)
    assert found["holder"].target.parent == library / "Home/Kitchen"
    assert {row.path for row in paths(library, source, category="Workshop").values()} == {("Workshop",)}


def test_several_models_of_one_folder(library, tmp_path):
    """PCA-06: all of them, also those that are asked about afterwards."""
    make_model(library, "Home/Kitchen/Spoon")
    source = tmp_path / "Downloads"
    download(source / "Set")
    put(source / "Set", "cat.stl", "Base/base.stl", "Box/box.stl", "Box/Lid/lid.stl")
    plan = paths(library, source)["Set"].plans["several"]
    assert {part.path for part in plan.parts} == {("Home", "Kitchen", "Set")} and plan.later == ["Set/Box"]
    later = paths(library, source, progress=Progress(source, opened={"Set"}))
    assert later["Set/Box"].path == ("Home", "Kitchen", "Set")


def test_the_page_with_the_list_and_the_import(web, library, tmp_path):
    """AC-ADD-80 (PCA-06): the import uses what the page shows."""
    http = web("Home/Kitchen")
    source = tmp_path / "Downloads"
    download(source / "holder")
    put(source, "Garage/hook/hook.stl")
    assert "Home / Kitchen" in http.get("/models/import-folder", params={"path": str(source)}).text
    http.post("/models/bulk-import", data={"path": str(source), "selected": ["holder"]})
    import_page(http)
    assert [path.parent.name for path in library.rglob("tray.stl")] == ["Pen Tray (with a Lid)"]
    assert (library / "Home/Kitchen/Pen Tray (with a Lid)/tray.stl").is_file()


# --- the library (PCA-07) ---------------------------------------------------------------------------------------

def test_a_rescan_moves_nothing(web, library):
    """AC-ADD-82 (PCA-07)."""
    http = web("Home/Kitchen")
    folder = download(library / "holder")
    http.post("/rescan", data={"next": "/"})
    assert (folder / "3dbutler.json").is_file() and (folder / "tray.stl").is_file()
