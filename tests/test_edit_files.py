"""Part names, adding and deleting files in the file table (specs/areas/details.md)."""

import json
import re

import pytest
from conftest import client_for, make_group, make_model, put, save_field, save_part_names

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e81"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e82"
CLIP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e83"
EMPTY = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e84"
RACK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e85"


@pytest.fixture
def files_web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], license="CC0",
               creator_name="Maker Max", description="Two hooks", source_urls=["https://example.org/x"])
    make_model(library, "Home/Clip", id=CLIP, files=("Clip.stl", "Clip.3mf"))
    make_model(library, "Home/Empty", id=EMPTY, files=())
    make_model(library, "Home/Shelf/Cloud")
    put(make_group(library, "Home/Shelf", SHELF, description="All of them"), "screw.stl", "notes.txt")
    make_model(library, "Home/Rack/Bar")
    make_group(library, "Home/Rack", RACK, description="All of them")
    return client_for(config_dir, library, follow_redirects=False)


def tools_of(page):
    """The names of the icons at the heading of the files, without that of the thumbnail (PRV-15)."""
    tools = re.search(r'<div class="files-tools">(.*?)</div>', page, re.DOTALL).group(1)
    return [name for name in re.findall(r'aria-label="([^"]*)"', tools) if "automatic" not in name]


# --- the heading of the files (FED-01, FED-10) ------------------------------------------------------

@pytest.mark.parametrize(("address", "tools"), [
    (f"/models/{HOOK}", ["Edit part names", "Add files"]),
    (f"/models/{CLIP}", ["Add files"]),
    (f"/models/{EMPTY}", ["Add files"]),
    (f"/groups/{SHELF}", ["Edit part names", "Add files", "Move own model files into member folders"]),
    (f"/groups/{RACK}", ["Add files"]),
])
def test_the_icons_at_the_heading(files_web, address, tools):
    """FED-01 AC-DET-36, FED-10 AC-DET-44."""
    assert tools_of(files_web.get(address).text) == tools


def test_tidying_is_offered_at_the_heading(files_web):
    """FED-10, TDY-01."""
    save_part_names(files_web, f"/models/{HOOK}", {"left.stl": "L", "right.stl": "R"})
    page = files_web.get(f"/models/{HOOK}").text
    assert tools_of(page) == ["Edit part names", "Add files", "Tidy file names"]
    assert re.search(rf'<a [^>]*href="/models/{HOOK}/tidy"[^>]* data-dialog', page)


@pytest.mark.parametrize("address", [f"/models/{HOOK}", f"/groups/{SHELF}"])
@pytest.mark.parametrize(("method", "refusals"), [("GET", {404}), ("POST", {404, 405})])
def test_there_is_no_page_edit_files(files_web, address, method, refusals):
    """Q-557: it was replaced by the file table."""
    answer = files_web.request(method, f"{address}/edit")
    assert answer.status_code in refusals


@pytest.mark.parametrize("address", [f"/models/{HOOK}", f"/groups/{SHELF}"])
def test_edit_files_is_not_offered(files_web, address):
    """Q-557: it was replaced by the file table."""
    page = files_web.get(address).text
    assert "Edit files" not in page


# --- part names (FED-02, FED-04 to FED-06) ------------------------------------------------------------------

def test_what_the_fields_start_with(files_web):
    """FED-02, FED-04 (PRT-08)."""
    save_part_names(files_web, f"/models/{HOOK}", {"left.stl": "L"})
    data = files_web.get(f"/models/{HOOK}/part-names").json()
    assert data["names"] == {"left.stl": "L"} and data["counted"] == ["left.stl", "right.stl"]
    assert data["note"] == ("1 CAD or printable file has no part name yet. Renaming the model names files by part name "
                            "only when all have one.")


def test_the_note_of_a_group(files_web):
    """FED-04 (PRT-08)."""
    data = files_web.get(f"/groups/{SHELF}/part-names").json()
    assert "Renaming the group names files" in data["note"]


def test_the_names_are_those_on_the_disk(files_web, library):
    """FED-02: a change by hand is not overwritten unseen (MOD-09)."""
    files_web.get(f"/models/{HOOK}")  # the library is read
    path = library / "Home/Hook/3dbutler.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**record, "file_info": {"left.stl": {"part_name": "by hand"}}}), encoding="utf-8")
    data = files_web.get(f"/models/{HOOK}/part-names").json()
    assert data["names"] == {"left.stl": "by hand"}


def test_saving_part_names_changes_nothing_else(files_web, library):
    """FED-06."""
    path = library / "Home/Hook/3dbutler.json"
    before = json.loads(path.read_text(encoding="utf-8"))
    answer = save_part_names(files_web, f"/models/{HOOK}", {"left.stl": "L", "right.stl": "R"})
    assert answer.json() == {"saved": True}
    after = json.loads(path.read_text(encoding="utf-8"))
    assert after.pop("file_info") == {"left.stl": {"part_name": "L"}, "right.stl": {"part_name": "R"}}
    before.pop("file_info", None)
    assert {k for k in after if after[k] != before.get(k) and k != "updated_at"} <= set(after) - set(before)
    assert (library / "Home/Hook/left.stl").is_file()


def test_swapping_two_part_names(files_web, library):
    """AC-DET-38."""
    save_part_names(files_web, f"/models/{HOOK}", {"left.stl": "left", "right.stl": "right"})
    answer = save_part_names(files_web, f"/models/{HOOK}", {"left.stl": "right", "right.stl": "left"})
    assert answer.status_code == 200
    info = json.loads((library / "Home/Hook/3dbutler.json").read_text(encoding="utf-8"))["file_info"]
    assert info == {"left.stl": {"part_name": "right"}, "right.stl": {"part_name": "left"}}


def test_part_names_that_are_not_possible(files_web, library):
    """FED-05 AC-DET-38: refused as a whole, with a reason for each file."""
    path = library / "Home/Hook/3dbutler.json"
    before = path.read_bytes()
    answer = save_part_names(files_web, f"/models/{HOOK}", {"left.stl": "a", "right.stl": "A"})
    assert answer.status_code == 400 and path.read_bytes() == before
    assert set(answer.json()["problems"]) == {"left.stl", "right.stl"}
    assert answer.json()["error"] == "Nothing was saved. See the reasons below the fields."


def test_part_names_changed_elsewhere(files_web, library):
    """FED-04, MOD-09."""
    stamp = files_web.get(f"/models/{HOOK}/part-names").json()["fingerprint"]
    save_field(files_web, f"/models/{HOOK}", "license", "MIT")
    before = (library / "Home/Hook/3dbutler.json").read_bytes()
    answer = save_part_names(files_web, f"/models/{HOOK}", {"left.stl": "L"}, stamp)
    assert answer.status_code == 409 and "Changed elsewhere meanwhile" in answer.json()["error"]
    assert (library / "Home/Hook/3dbutler.json").read_bytes() == before


@pytest.fixture
def stamp_of_the_moved(files_web, library):
    """The folder of Hook was moved after its page was opened. Returns the fingerprint from before."""
    stamp = files_web.get(f"/models/{HOOK}/part-names").json()["fingerprint"]
    (library / "Home/Hook").rename(library / "Home/Gone")
    return stamp


def test_a_record_that_cannot_be_read(files_web, stamp_of_the_moved):
    """FED-04 (INE-34)."""
    answer = files_web.get(f"/models/{HOOK}/part-names")
    assert answer.status_code == 500 and "is no longer there" in answer.json()["error"]


def test_a_record_that_cannot_be_written(files_web, stamp_of_the_moved):
    """FED-04 (INE-34)."""
    answer = save_part_names(files_web, f"/models/{HOOK}", {"left.stl": "L"}, stamp_of_the_moved)
    assert answer.status_code == 500 and "is no longer there" in answer.json()["error"]


@pytest.mark.parametrize("path", ["part-names", "files", "delete-file"])
def test_a_model_that_is_gone(files_web, path):
    """FED-04 (INE-34)."""
    answer = files_web.post(f"/models/unknown/{path}", data={})
    assert answer.status_code == 404 and answer.json() == {"error": "No longer exists."}


# --- deleting (FED-07) --------------------------------------------------------------------------------------

@pytest.mark.parametrize(("address", "names"), [(f"/models/{HOOK}", {"left.stl", "right.stl"}),
                                                (f"/models/{CLIP}", {"Clip.3mf", "Clip.stl"}),
                                                (f"/groups/{SHELF}", {"screw.stl", "notes.txt"})])
def test_every_row_has_delete(files_web, address, names):
    """FED-07 AC-DET-44: the own files of a group, too, but not those of its members."""
    page = files_web.get(address).text
    assert set(re.findall(r'<button [^>]*aria-label="Delete ([^"]*)"', page)) == names


def test_the_order_of_the_icons(files_web):
    """FED-14: also for the keyboard."""
    page = files_web.get(f"/groups/{SHELF}").text
    order = ["Delete", "Unpack", "Tidy name", "Preview", "Open"]
    cells = re.findall(r'<td class="file-actions">(.*?)</td>', page, re.DOTALL)
    assert len(cells) == 3
    for cell in cells:
        places = [next(i for i, name in enumerate(order) if label.startswith(name)) for label in re.findall(r'aria-label="([^"]*)"', cell)]
        assert places == sorted(places) and len(places) >= 2


# --- adding and moving (FED-11, FED-12) ---------------------------------------------------------------------

MOVING = f"/groups/{SHELF}/member-folders"


@pytest.mark.parametrize("address", [f"/models/{HOOK}", f"/groups/{SHELF}"])
def test_adding_files(files_web, address):
    """FED-11."""
    answer = files_web.post(f"{address}/files", files=[("files", ("new.stl", b"solid x\nendsolid x\n"))])
    assert answer.status_code == 200 and answer.json() == {"left_out": []}
    assert "new.stl" in files_web.get(address).text


@pytest.mark.parametrize("address", [f"/models/{HOOK}", f"/groups/{SHELF}"])
def test_adding_no_file(files_web, address):
    """FED-11."""
    answer = files_web.post(f"{address}/files", data={})
    assert answer.status_code == 400 and "at least one file" in answer.json()["error"]


def test_moving_is_offered_as_a_dialog(files_web):
    """FED-12."""
    page = files_web.get(f"/groups/{SHELF}").text
    assert re.search(rf'<a [^>]*href="{MOVING}"[^>]* data-dialog', page)


def test_moving_is_previewed(files_web, library):
    """FED-12, GRP-35."""
    page = files_web.get(MOVING).text
    assert "<td>screw</td><td>screw.stl</td>" in page and "Staying with the group: notes.txt" in page
    assert f'href="/groups/{SHELF}" data-cancel' in page
    assert (library / "Home/Shelf/screw.stl").is_file()


def test_moving_own_files_into_member_folders(files_web, library):
    """FED-12, GRP-35."""
    answer = files_web.post(MOVING)
    assert answer.headers["location"] == f"/groups/{SHELF}"
    assert (library / "Home/Shelf/screw/screw.stl").is_file()


def test_nothing_left_to_move(files_web):
    """FED-12."""
    files_web.post(MOVING)
    page = files_web.get(MOVING).text
    assert "no model files of its own" in page


def test_moving_in_a_group_that_is_gone(files_web):
    """FED-12."""
    answer = files_web.get("/groups/none/member-folders")
    assert answer.status_code == 404


def test_cancelling_the_tidying_leads_to_the_page(files_web):
    """FED-12 AC-DET-43."""
    page = files_web.get(f"/models/{HOOK}/tidy").text
    assert f'href="/models/{HOOK}" data-cancel' in page
