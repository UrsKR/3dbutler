""""Add model" (specs/areas/adding.md, DLG-20 to DLG-26, ADD-11 to ADD-13)."""

import html
import io
import plistlib
import re

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, sidecar, snapshot

from threedbutler import importer
from threedbutler.importer import ImportRejected, UploadedFile, import_model
from threedbutler.library import LibraryNotFound, scan_library
from threedbutler.settings import Settings, save_settings

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e42"
DIALOG = {"X-Dialog": "1"}
STL = {"files": ("clip.stl", STL_BYTES)}
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


def upload(name, data=STL_BYTES):
    return UploadedFile(name, io.BytesIO(data))


@pytest.fixture
def shelf_web(config_dir, library):
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Hook")
    return client_for(config_dir, library, follow_redirects=False)


def more(page: str) -> str:
    return re.search(r"<details[^>]*>\s*<summary>More details</summary>.*?</details>", page, re.DOTALL).group()


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


def everything(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def alert(response):
    return html.unescape(re.search(r'role="alert">(.*?)</p>', response.text, re.DOTALL)[1])


def add_model(web, *files, title="Clip", category="Home"):
    return web.post("/models", data={"title": title, "category": category, "description": "typed before"},
                    files=[("files", (name, STL_BYTES)) for name in files])


@pytest.fixture
def model(library):
    return make_model(library, "Home/Lid rack", id=ID, keywords=["kitchen"], custom_field="kept",
                      original_title="Old", license="CC0")


@pytest.fixture
def rack_client(config_dir, library, model):
    return client_for(config_dir, library)


# --- the new model ------------------------------------------------------------------------------------------

def test_add_model_copies_files_and_creates_sidecar(library, tmp_path):
    """AC-LIB-01, DLG-20, ADD-11 AC-ADD-05: the source file stays unchanged."""
    source = tmp_path / "Downloads"
    source.mkdir()
    (source / "clip.stl").write_bytes(STL_BYTES)
    before = snapshot(source)
    with (source / "clip.stl").open("rb") as stream:
        model_dir = import_model(library, "Cable Clip", [UploadedFile("clip.stl", stream)])
    assert model_dir == library / "Cable Clip"
    assert (model_dir / "clip.stl").read_bytes() == STL_BYTES
    assert sidecar(model_dir)["title"] == "Cable Clip"
    assert snapshot(source) == before


def test_import_into_category_and_subcategory(library):
    """ADD-11, CAT-03: location defines the category, sidecar does not store it."""
    model_dir = import_model(library, "Cable Clip", [upload("clip.stl")], category="Home", subcategory="Study")
    assert model_dir == library / "Home" / "Study" / "Cable Clip"
    assert "category" not in sidecar(model_dir)
    model = scan_library(library).models[0]
    assert (model.category, model.subcategory) == ("Home", "Study")


def test_existing_category_is_reused_case_insensitively(library):
    """CAT-09: 'home ' finds the existing 'Home'."""
    (library / "Home").mkdir()
    model_dir = import_model(library, "Clip", [upload("clip.stl")], category="home ")
    assert model_dir == library / "Home" / "Clip"


def test_subcategory_requires_category(library):
    """CAT-02."""
    with pytest.raises(ValueError):
        import_model(library, "Clip", [upload("clip.stl")], subcategory="Study")


def test_name_collision(library):
    """LIB-05, AC-LIB-02."""
    import_model(library, "Cable Clip", [upload("clip.stl")])
    second = import_model(library, "Cable Clip", [upload("clip.stl")])
    assert second.name == "Cable Clip (2)"


def test_title_with_invalid_characters(library):
    """LIB-05: directory sanitized, title kept as typed."""
    model_dir = import_model(library, "Box: 10/15", [upload("box.stl")])
    assert model_dir.name == "Box- 10-15"
    assert sidecar(model_dir)["title"] == "Box: 10/15"


def test_at_least_one_model_file_required(library):
    """ADD-13 AC-ADD-06: nothing is created."""
    with pytest.raises(ImportRejected):
        import_model(library, "Readme only", [upload("readme.pdf", b"%PDF")])
    assert list(library.iterdir()) == []


def test_other_files_are_accepted_with_a_model_file(library):
    """ADD-13."""
    model_dir = import_model(library, "Clip", [upload("clip.stl"), upload("info.pdf", b"%PDF")])
    assert sorted(p.name for p in model_dir.iterdir()) == ["3dbutler.json", "clip.stl", "info.pdf"]


def test_link_files_give_a_new_model_its_source_links(library):
    """ADD-06: the link file stays, its URL is added (once)."""
    url = "https://www.printables.com/model/1-clip"
    webloc = plistlib.dumps({"URL": url})
    model_dir = import_model(
        library, "Clip", [upload("clip.stl"), upload("Clip | Printables.com.webloc", webloc)],
        source_urls=[url, "https://makerworld.com/x"])
    assert sidecar(model_dir)["source_urls"] == [url, "https://makerworld.com/x"]
    assert any(p.suffix == ".webloc" for p in model_dir.iterdir())


def test_keywords_and_description_are_stored(library):
    """ADD-12; keyword normalisation KEY-02/KEY-03."""
    model_dir = import_model(library, "Clip", [upload("clip.stl")],
                             keywords=[" desk ", "Desk", "cable  tidy"], description="Notes")
    data = sidecar(model_dir)
    assert data["keywords"] == ["desk", "cable tidy"]
    assert data["description"] == "Notes"


def test_uploaded_names_cannot_escape_the_model_directory(library):
    """Security: path components in uploaded names are dropped."""
    model_dir = import_model(library, "Clip", [upload("../../evil.stl"), upload("..\\..\\evil2.stl")])
    assert sorted(p.name for p in model_dir.iterdir()) == ["3dbutler.json", "evil.stl", "evil2.stl"]
    assert sorted(p.name for p in library.iterdir()) == ["Clip"]


def test_hidden_files_are_skipped(library):
    """LIB-18."""
    model_dir = import_model(library, "Clip", [upload("clip.stl"), upload(".DS_Store", b"x")])
    assert not (model_dir / ".DS_Store").exists()


def test_duplicate_file_names_in_selection(library):
    model_dir = import_model(library, "Clip", [upload("clip.stl"), upload("clip.stl", b"other")])
    assert sorted(p.name for p in model_dir.iterdir()) == ["3dbutler.json", "clip (2).stl", "clip.stl"]


def test_failure_during_copy_leaves_nothing_behind(library):
    """LIB-16-like rollback: no half-imported model."""

    class Broken(io.RawIOBase):
        def readable(self):
            return True

        def readinto(self, buffer):
            raise OSError("read error")

    with pytest.raises(OSError):
        import_model(library, "Clip", [upload("clip.stl"), UploadedFile("b.stl", Broken())],
                     category="Home")
    assert list(library.iterdir()) == []


def test_empty_title_is_rejected(library):
    """MOD-02."""
    with pytest.raises(ValueError):
        import_model(library, "  ", [upload("clip.stl")])


def test_missing_library_root(tmp_path):
    """LIB-11."""
    with pytest.raises(LibraryNotFound):
        import_model(tmp_path / "missing", "Clip", [upload("clip.stl")])


# --- the dialog (DLG-20 to DLG-24) --------------------------------------------------------------------------

def test_order_and_more_details(shelf_web):
    """DLG-20."""
    page = shelf_web.get("/models/new").text
    assert page.index('name="files"') < page.index('name="title"') < page.index('name="category"')
    details = more(page)
    assert all(f'name="{name}"' in details for name in ("keywords", "source_urls", "description"))
    assert " open" not in details.split(">")[0]
    assert 'name="group"' not in page


@pytest.mark.parametrize("name", ["keywords", "source_urls", "description"])
def test_more_details_open_when_something_is_in_it(shelf_web, name):
    """DLG-20: nothing that was entered is hidden after a refusal."""
    response = shelf_web.post("/models", data={"title": "Clip", name: "something"}, files={"files": ("a.txt", b"x")})
    assert response.status_code == 400
    assert " open" in more(response.text).split(">")[0]


def test_add_model_from_a_group(shelf_web, library):
    """DLG-23, AC-ADD-16."""
    page = shelf_web.get(f"/models/new?group={SHELF}").text
    assert f'<input type="hidden" name="group" value="{SHELF}">' in page and "Shelf (Home)" in page
    assert "<select" not in page  # fixed (user, 2026-12-25)
    assert 'name="category"' not in page
    assert f'href="/models/import-folder?group={SHELF}" data-dialog>Add folder</a>' in page
    assert f'href="/groups/{SHELF}" data-cancel' in page  # opened as a page
    response = shelf_web.post("/models", data={"title": "Bin", "group": SHELF}, files=STL, headers=DIALOG)
    assert response.status_code == 204 and response.headers["x-location"].startswith("/models/")
    assert (library / "Home/Shelf/Bin/clip.stl").is_file()


def test_the_group_stays_after_a_refusal(shelf_web):
    response = shelf_web.post("/models", data={"title": "Bin", "group": SHELF}, files={"files": ("a.txt", b"x")})
    assert response.status_code == 400
    assert f'name="group" value="{SHELF}"' in response.text and 'name="category"' not in response.text


def test_add_model_for_a_group_that_is_gone(shelf_web):
    """DLG-23: the category takes its place, so that the model can still be created."""
    assert 'name="category"' in shelf_web.get("/models/new?group=gone").text
    response = shelf_web.post("/models", data={"title": "Bin", "group": "gone"}, files=STL)
    assert response.status_code == 400
    assert "The chosen group no longer exists." in response.text
    assert 'name="category"' in response.text and 'name="group"' not in response.text


def test_add_model_opens_as_a_dialog(shelf_web):
    """DLG-20."""
    assert re.search(r'<a href="/models/new" data-dialog', shelf_web.get("/").text)
    assert re.search(rf'<a [^>]*href="/models/new\?group={SHELF}" data-dialog', shelf_web.get(f"/groups/{SHELF}").text)


def test_new_model_form(configured):
    """DLG-20, OVR-17, OVR-11."""
    assert 'href="/models/new"' in configured.get("/").text
    form = configured.get("/models/new")
    for field in ("title", "category", "keywords", "description", "source_urls", "files"):  # ADD-11
        assert f'name="{field}"' in form.text
    assert "multiple" in form.text
    assert "<option value=\"Home\">" in form.text or 'value="Home"' in form.text  # existing categories offered


def test_import_via_form(configured, library):
    """DLG-20, ADD-11, ADD-12."""
    response = configured.post(
        "/models",
        data={"title": "Cable Tidy", "category": "Home / Study",
              "keywords": "desk, cable", "description": "", "source_urls": "https://www.printables.com/model/2\n"},
        files=[("files", ("tidy.stl", STL_BYTES, "model/stl"))],
        follow_redirects=False)
    assert response.status_code == 303
    assert (library / "Home" / "Study" / "Cable Tidy" / "tidy.stl").exists()
    details = configured.get(response.headers["location"])
    assert "Cable Tidy" in details.text
    assert "Cable Tidy" in configured.get("/").text


def test_import_without_model_file_is_refused(configured, library):
    """ADD-13 AC-ADD-06."""
    response = configured.post(
        "/models", data={"title": "Only PDF"}, files=[("files", ("a.pdf", b"%PDF", "application/pdf"))])
    assert response.status_code == 400
    assert "at least one model file" in response.text
    assert not any(p.name == "Only PDF" for p in library.rglob("*"))


def test_import_without_title_is_refused(configured):
    response = configured.post("/models", data={"title": " "}, files=[("files", ("a.stl", STL_BYTES, "model/stl"))])
    assert response.status_code == 400


# --- refusals and failures (DLG-24, DLG-26, ADD-45) ---------------------------------------------------------

@pytest.mark.parametrize("name", ["3dbutler.json", "3dbutler-group.json", "3dbutler-ignore.json", "3DButler.JSON"])
def test_add_model_refuses_files_of_3d_butler(web, library, name):
    """AC-ADD-32."""
    answer = add_model(web, "clip.stl", name)
    assert answer.status_code == 400
    assert name in alert(answer) and "Add folder" in alert(answer)
    assert "typed before" in answer.text
    assert everything(library) == []


def test_add_model_says_why_it_failed(web, library, monkeypatch):
    """AC-ADD-33."""
    monkeypatch.setattr(importer.shutil, "copyfileobj",
                        lambda *a, **k: (_ for _ in ()).throw(OSError(28, "No space left on device")))
    answer = add_model(web, "clip.stl")
    assert answer.status_code == 400
    assert alert(answer) == "The model could not be added: No space left on device"
    assert "typed before" in answer.text and everything(library) == []


@pytest.mark.parametrize("values", [{"title": "x" * 300}, {"category": "Home / " + "y" * 300}])
def test_a_name_that_is_too_long_is_refused(web, library, values):
    """AC-ADD-33; the reason comes from the system."""
    answer = add_model(web, "clip.stl", **values)
    assert answer.status_code == 400 and alert(answer)
    assert "typed before" in answer.text and everything(library) == []


# --- source links (DET-05b) ---------------------------------------------------------------------------------

def test_import_refuses_typed_non_web_link(library, tmp_path):
    """AC-ADD-09, ADD-12: refused with a message naming the entry; nothing is created."""
    stl = tmp_path / "a.stl"
    stl.write_bytes(STL_BYTES)
    with stl.open("rb") as stream, pytest.raises(ImportRejected, match="ftp://example.org/x"):
        import_model(library, "Clip", [UploadedFile("a.stl", stream)], source_urls=["ftp://example.org/x"])
    assert not any(library.iterdir())


def test_import_dialog_refuses_non_web_link(config_dir, library):
    rack_client = client_for(config_dir, library)
    response = rack_client.post("/models", data={"title": "Clip", "source_urls": "javascript:alert(1)"},
                           files={"files": ("a.stl", STL_BYTES)})
    assert response.status_code == 400
    assert "javascript:alert(1)" in response.text
    assert not any(library.iterdir())
