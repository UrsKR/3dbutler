"""The library folder: what belongs to it, how it is read, names of folders (specs/areas/library.md)."""

import html
import re
import shutil

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, put, put_model, snapshot

from threedbutler.filetypes import FileCategory, is_ignored
from threedbutler.ignoring import ignore_files
from threedbutler.library import Library, LibraryNotFound, ProblemKind, model_files, scan_library
from threedbutler.naming import names_equal, sanitize_name, unique_dir_name

HOOK = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e01"


def by_title(result):
    return {m.record.title: m for m in result.models}


def titles(html):
    return re.findall(r'class="title"[^>]*>([^<]*)<', html)


def names_of(files):
    return [f.name for f in files]


@pytest.fixture
def web(config_dir, library):
    return client_for(config_dir, library, follow_redirects=False, raise_server_exceptions=False)


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html))


@pytest.fixture
def lib(library):
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"],
               created_at="2026-01-03T00:00:00+00:00", updated_at="2026-02-01T00:00:00+00:00")
    make_model(library, "Home/Study/Pen Holder", keywords=["Desk"],
               created_at="2026-01-01T00:00:00+00:00", updated_at="2026-03-01T00:00:00+00:00")
    make_model(library, "Home/Kitchen/Lid rack",
               created_at="2026-01-02T00:00:00+00:00", updated_at="2026-01-02T00:00:00+00:00")
    make_model(library, "Replacements/Kitchen/Hinge")
    make_model(library, "Replacements/Spare Knob", keywords=["Kitchen"])
    make_model(library, "Node Panel", description="Tag reader with an ESP32",
               original_title="Badge Scanner", creator_name="Maker Joe")
    return Library(library)


# --- models and their files (LIB-02, SUB-01, LIB-10, LIB-12, LIB-13, LIB-18) --------------------------------

def test_plain_directories_are_not_models(library):
    """LIB-04: a directory is a model directory iff it has a sidecar."""
    make_model(library, "Home/Kitchen/Lid rack")
    (library / "Home" / "Kitchen" / "loose.stl").write_bytes(b"x")
    assert [m.record.title for m in scan_library(library).models] == ["Lid rack"]


def test_hidden_directories_are_skipped(library):
    make_model(library, ".Trash/Old")
    assert scan_library(library).models == []


def test_files_are_listed_from_the_directory(library):
    """SUB-01, LIB-10, LIB-18, FIL-04: without sidecar and hidden files, those in sub-folders last."""
    directory = make_model(library, "Home/Clip", files=("clip.FCStd", "clip.stl", "info.pdf"))
    (directory / ".DS_Store").write_bytes(b"x")
    (directory / "sub").mkdir()
    (directory / "sub" / "part.stl").write_bytes(b"x")
    model = by_title(scan_library(library))["Clip"]
    assert [(f.name, f.category) for f in model.files] == [
        ("clip.FCStd", FileCategory.CAD),
        ("clip.stl", FileCategory.PRINTABLE),
        ("info.pdf", FileCategory.OTHER),
        ("sub/part.stl", FileCategory.PRINTABLE),
    ]
    assert model.files[1].size > 0
    assert model.files[1].modified is not None


def test_nested_model_is_reported(library):
    """LIB-13: the outer model is listed, the inner one reported."""
    make_model(library, "Home/Slatwall/Shelf")
    make_model(library, "Home/Slatwall/Shelf/Variant")
    result = scan_library(library)
    assert [m.record.title for m in result.models] == ["Shelf"]
    assert [(p.kind, p.path.name) for p in result.problems] == []
    assert [q.path.name for q in result.questions] == ["Shelf"]  # CLN-25


def test_duplicate_id_is_reported(library):
    """A copied model directory must not shadow the original silently."""
    make_model(library, "Home/A", id="11111111-1111-1111-1111-111111111111")
    make_model(library, "Home/B", id="11111111-1111-1111-1111-111111111111")
    result = scan_library(library)
    assert len(result.models) == 1
    assert [p.kind for p in result.problems] == [ProblemKind.DUPLICATE_ID]


def test_moved_directory_keeps_identity(library):
    """AC-VIS-02, AC-DET-01, LIB-10 AC-LIB-04."""
    make_model(library, "Home/Kitchen/Lid rack", keywords=["pots"])
    model_id = scan_library(library).models[0].record.id
    (library / "Home" / "Storage").mkdir()
    shutil.move(library / "Home" / "Kitchen" / "Lid rack", library / "Home" / "Storage" / "Lid rack")
    model = scan_library(library).models[0]
    assert model.record.id == model_id
    assert (model.category, model.subcategory) == ("Home", "Storage")
    assert model.record.keywords == ["pots"]


def test_umlauts_and_special_characters(library):
    """NFR-10."""
    make_model(library, "Home/Bathroom/Kräuterregal")
    make_model(library, "Toys & Gaming/Board Games/Woodland Game + 2 Expansions")
    titles = {m.record.title for m in scan_library(library).models}
    assert titles == {"Kräuterregal", "Woodland Game + 2 Expansions"}


def test_special_characters_from_end_to_end(web, library):
    """AC-VIS-05: read, previewed, renamed and moved."""
    name = "Max' clip + holder"
    make_model(library, f"Home/Küche & Bad/{name}", id=HOOK, files=(f"{name}.stl",))
    page = html.unescape(web.get(f"/models/{HOOK}").text)
    assert f"{name}.stl" in page and "Küche & Bad" in page
    source = re.search(r'data-src="([^"]*)"', web.get(f"/models/{HOOK}").text)[1]
    assert web.get(html.unescape(source)).content == STL_BYTES
    stamp = web.get(f"/models/{HOOK}/fields/title").json()["fingerprint"]
    answer = web.post(f"/models/{HOOK}/fields/title", data={"value": "Büro + Max' #1", "fingerprint": stamp})
    form = re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">', web.get(answer.json()["preview"]).text)
    assert web.post(f"/models/{HOOK}/rename", data={k: html.unescape(v) for k, v in form}).status_code == 303
    assert (library / "Home/Küche & Bad/Büro + Max' #1/Büro + Max' #1.stl").is_file()
    assert web.post(f"/models/{HOOK}/category", data={"new_path": "Straße / A+B's"}).status_code == 200
    assert (library / "Straße/A+B's/Büro + Max' #1/Büro + Max' #1.stl").is_file()
    page = html.unescape(web.get("/").text)
    assert "Büro + Max' #1" in page and "Straße / A+B's" in page


def test_a_copy_of_the_library_elsewhere(web, library, tmp_path):
    """AC-LIB-03."""
    make_model(library, "Home/Hook", id=HOOK, keywords=["gift"], description="Holds a coat.", creator_name="Ann")
    make_group(library, "Home/Shelf")
    make_model(library, "Home/Shelf/Cloud")
    copy = shutil.copytree(library, tmp_path / "elsewhere" / "Models")
    assert titles(web.get("/").text) == ["Hook", "Shelf"]
    assert web.post("/settings", data={"library_root": str(copy)}).status_code == 303
    assert titles(web.get("/").text) == ["Hook", "Shelf"]
    page = plain(web.get(f"/models/{HOOK}").text)
    assert all(text in page for text in ("gift", "Holds a coat.", "Ann", str(copy / "Home" / "Hook")))
    assert str(library / "Home") not in page


def test_scanning_changes_nothing(library):
    """LIB-12 AC-LIB-06."""
    make_model(library, "Home/Kitchen/Lid rack", files=("a.stl", "b.3mf"))
    make_model(library, "Node Panel")
    before = snapshot(library)
    scan_library(library)
    scan_library(library)
    assert snapshot(library) == before


@pytest.mark.parametrize("name", [".DS_Store", ".hidden", "Thumbs.db", "desktop.ini", "._x.stl"])
def test_hidden_and_os_files_are_ignored(name):
    """LIB-18."""
    assert is_ignored(name)


@pytest.mark.parametrize("name", ["x.stl", "README.txt", "3dbutler.json"])
def test_normal_files_are_not_ignored(name):
    assert not is_ignored(name)


# --- files in sub-folders (SUB-01) --------------------------------------------------------------------------

def test_files_at_any_depth(library):
    """AC-LIB-08."""
    directory = put_model(library, "Knight", "knight.stl", "Base/b.stl", "Base/Large/a.stl", "images/x.png",
                      ".hidden/h.stl", "Base/.DS_Store")
    assert names_of(model_files(directory)) == ["knight.stl", "Base/b.stl", "Base/Large/a.stl", "images/x.png"]
    assert names_of(Library(library).models[0].files) == names_of(model_files(directory))


def test_folders_with_their_own_record_are_left_out(library):
    directory = put_model(library, "Knight", "knight.stl")
    put_model(library, "Knight/Inner", "i.stl", "deep/d.stl")
    put(directory, "Set/s.stl")
    make_group(directory, "Set")
    assert names_of(model_files(directory)) == ["knight.stl"]
    assert [q.path for q in scan_library(library).questions] == [directory]  # CLN-25


def test_ignored_files_in_sub_folders(library):
    directory = put_model(library, "Knight", "knight.stl", "Base/a.stl", "Base/b.stl")
    ignore_files(directory / "Base", ["b.stl"])
    assert names_of(model_files(directory)) == ["knight.stl", "Base/a.stl"]


def test_a_group_has_only_its_own_files(library):
    group = library / "Set"
    put_model(library, "Set/Part", "a.stl", "Large/b.stl")
    put(group, "all.3mf")
    make_group(library, "Set")
    entry = Library(library).groups[0]
    assert names_of(entry.files) == ["all.3mf"]
    assert names_of(entry.member_files) == ["Part/a.stl", "Part/Large/b.stl"]


# --- the library folder cannot be reached (LIB-11) ----------------------------------------------------------

def test_missing_root_raises(tmp_path):
    """LIB-11."""
    with pytest.raises(LibraryNotFound):
        scan_library(tmp_path / "does-not-exist")


def test_missing_library_at_start_is_not_created(config_dir, tmp_path):
    """LIB-11, SET-19 AC-SET-10."""
    target = tmp_path / "drive" / "3D Models"
    client = client_for(config_dir, target)
    page = client.get("/")
    assert not target.exists()
    assert "Create it" in page.text
    assert re.findall(r"<li><code>([^<]*)</code>", page.text) == [str(tmp_path / "drive"), str(target)]
    response = client.post("/library/create", follow_redirects=False)
    assert response.status_code == 303
    assert target.is_dir()
    assert "There are no models yet." in client.get("/").text  # AC-OVR-20


def test_a_missing_library_for_this_run_is_not_created(config_dir, library, tmp_path):
    """AC-SET-10: with --library, nothing is offered."""
    target = tmp_path / "drive" / "3D Models"
    client = client_for(config_dir, library, follow_redirects=False, library_override=target)
    page = client.get("/")
    assert str(target) in page.text and "Create it" not in page.text
    client.post("/library/create")
    assert not target.exists()


def test_missing_library_root_is_explained(config_dir, tmp_path):
    """LIB-11 AC-LIB-05."""
    missing = tmp_path / "unplugged-drive"
    page = client_for(config_dir, missing).get("/")
    assert str(missing) in page.text
    assert 'href="/settings"' in page.text


def test_library_gone_while_running(web, library, tmp_path):
    """AC-LIB-05."""
    make_model(library, "Home/Hook", id=HOOK)
    assert titles(web.get("/").text) == ["Hook"]
    away = tmp_path / "unplugged"
    library.rename(away)
    for address in ("/", f"/models/{HOOK}", "/keywords"):
        answer = web.get(address)
        assert answer.status_code == 503 and "cannot be reached" in plain(answer.text), address
    assert web.get(web.post("/rescan").headers["location"]).status_code == 503
    assert web.post(f"/models/{HOOK}/category", data={"new_path": "X"}).status_code == 503
    assert not library.exists()
    away.rename(library)
    assert titles(web.get("/").text) == ["Hook"]
    assert web.get(f"/models/{HOOK}").status_code == 200


# --- names of folders and files (LIB-05) --------------------------------------------------------------------

@pytest.mark.parametrize(
    "title",
    ["Lid rack", "Kräuterregal", "Toys & Gaming", "Woodland Game + 2 Expansions", "Don't Panic"],
)
def test_natural_names_are_kept(title):
    """LIB-05 / Q-032: the title as typed, no slugs."""
    assert sanitize_name(title) == title


def test_invalid_characters_are_replaced():
    """LIB-05 AC-LIB-02: no characters that are invalid on any platform."""
    assert sanitize_name("Box: 10/15") == "Box- 10-15"
    assert sanitize_name('a\\b*c?d"e<f>g|h') == "a-b-c-d-e-f-g-h"


def test_control_characters_are_replaced():
    assert sanitize_name("tab\there") == "tab-here"


def test_leading_and_trailing_spaces_and_dots_are_removed():
    assert sanitize_name(" Deck Boxes ") == "Deck Boxes"
    assert sanitize_name("name.") == "name"
    assert sanitize_name("..hidden") == "hidden"


@pytest.mark.parametrize("reserved", ["CON", "nul", "Com1", "LPT9", "aux"])
def test_windows_reserved_names_get_suffix(reserved):
    assert sanitize_name(reserved) == reserved + "_"


def test_names_containing_reserved_words_are_kept():
    assert sanitize_name("Console") == "Console"


@pytest.mark.parametrize("title", ["", "   ", "...", " . "])
def test_empty_names_are_rejected(title):
    with pytest.raises(ValueError):
        sanitize_name(title)


def test_unique_dir_name_without_collision(tmp_path):
    assert unique_dir_name(tmp_path, "Cable Clip") == "Cable Clip"


def test_unique_dir_name_appends_number(tmp_path):
    """LIB-05 AC-LIB-02."""
    (tmp_path / "Cable Clip").mkdir()
    assert unique_dir_name(tmp_path, "Cable Clip") == "Cable Clip (2)"
    (tmp_path / "Cable Clip (2)").mkdir()
    assert unique_dir_name(tmp_path, "Cable Clip") == "Cable Clip (3)"


def test_unique_dir_name_ignores_case(tmp_path):
    """Case-insensitive file systems (macOS, Windows) must not collide."""
    (tmp_path / "cable clip").mkdir()
    assert unique_dir_name(tmp_path, "Cable Clip") == "Cable Clip (2)"


def test_unique_dir_name_on_missing_parent(tmp_path):
    assert unique_dir_name(tmp_path / "new", "X") == "X"


def test_names_equal_ignores_case_and_outer_spaces():
    """CAT-09."""
    assert names_equal(" Kitchen ", "kitchen")
    assert not names_equal("Kitchen", "Kitchens")


# --- the index (LIB-06) -------------------------------------------------------------------------------------

def test_get_by_id(lib):
    model = lib.search(text="hinge")[0]
    assert lib.get(model.record.id) is model
    assert lib.get("unknown") is None


def test_refresh_picks_up_changes(lib, library):
    """OVR-11, LIB-06."""
    make_model(library, "Home/New One")
    assert len(lib.search()) == 6
    lib.refresh()
    assert len(lib.search()) == 7


# --- the library folder cannot be reached (LIB-11) ----------------------------------------------------------

def test_an_index_without_its_folder_is_refused(tmp_path):
    """LIB-11."""
    with pytest.raises(LibraryNotFound):
        Library(tmp_path / "missing")
