""""Edit files" (specs/areas/details.md, INE-09, INE-17 to INE-19, INE-26)."""

import json
import re

import pytest
from conftest import client_for, make_group, make_model, put

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e81"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e82"
CLIP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e83"
EMPTY = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e84"
RACK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e85"


@pytest.fixture
def model(library):
    return make_model(library, "Home/Lid rack", id=ID, keywords=["kitchen"], custom_field="kept",
                      original_title="Old", license="CC0")


@pytest.fixture
def rack_client(config_dir, library, model):
    return client_for(config_dir, library)


@pytest.fixture
def shelf_web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], license="CC0",
               creator_name="Maker Max", description="Two hooks", source_urls=["https://example.org/x"])
    make_model(library, "Home/Clip", id=CLIP, files=("Clip.stl",))
    make_model(library, "Home/Empty", id=EMPTY, files=())
    make_model(library, "Home/Shelf/Cloud")
    make_group(library, "Home/Shelf", SHELF, description="All of them")
    (library / "Home/Shelf/screw.stl").write_bytes(b"solid x\nendsolid x\n")
    make_model(library, "Home/Rack/Bar")
    make_group(library, "Home/Rack", RACK, description="All of them")
    return client_for(config_dir, library, follow_redirects=False)


def title_row(page):
    return re.search(r'<div class="title-row">(.*?)</div>', page, re.DOTALL).group(1)


def main_of(page):
    return page.split("<main>")[1].split("</main>")[0]


@pytest.fixture
def members_web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], description="Two hooks")
    for name in ("Cloud", "Rain"):
        make_model(library, f"Home/Shelf/{name}", keywords=["wall"])
    folder = put(make_group(library, "Home/Shelf", SHELF, description="Both"), "screw.stl")
    (folder / "notes.txt").write_text("x", encoding="utf-8")
    return client_for(config_dir, library, follow_redirects=False)


# --- the dialog (INE-09, INE-17) ----------------------------------------------------------------------------

def test_details_page_has_edit_link(rack_client):
    assert f'href="/models/{ID}/edit"' in rack_client.get(f"/models/{ID}").text


def test_edit_unknown_model(rack_client):
    assert rack_client.get("/models/unknown/edit").status_code == 404
    assert rack_client.post("/models/unknown/edit", data={}).status_code == 404


@pytest.mark.parametrize("address", [f"/models/{HOOK}", f"/models/{CLIP}", f"/groups/{SHELF}", f"/groups/{RACK}", f"/models/{EMPTY}"])
def test_the_pen_at_files(shelf_web, address):
    """AC-DET-10 (DET-11, INE-09): always there, since files are added there too (INE-26)."""
    page = shelf_web.get(address).text
    tools = re.search(r'<div class="files-tools">(.*?)</div>', page, re.DOTALL).group(1)
    assert f'href="{address}/edit" aria-label="Edit files" title="Edit files"' in tools
    assert "/edit" not in title_row(page)


@pytest.mark.parametrize(("address", "title", "file"), [(f"/models/{HOOK}", "Hook", "left.stl"),
                                                        (f"/groups/{SHELF}", "Shelf", "screw.stl")])
def test_edit_files_has_part_names_and_files(shelf_web, address, title, file):
    """AC-DET-22, INE-09: part names and files, nothing else."""
    page = shelf_web.get(f"{address}/edit").text
    main = main_of(page)
    assert f"<h1>Edit files of {title}</h1>" in main
    assert f'aria-label="Part name for {file}"' in main and f'aria-label="Delete {file}"' in main
    names = set(re.findall(r'<(?:input|textarea|select)[^>]* name="(\w+)"', main))
    assert names == {"files", "fingerprint", "part_file", "part_name"}
    assert "/delete\"" not in main and "All of them" not in main and "Two hooks" not in main


@pytest.mark.parametrize("address", [f"/models/{CLIP}", f"/groups/{RACK}", f"/models/{EMPTY}"])
def test_nothing_to_save(shelf_web, address):
    """INE-09: "Close" where there are no part names."""
    main = main_of(shelf_web.get(f"{address}/edit").text)
    assert re.search(rf'href="{address}" data-cancel autofocus>Close</a>', main) and ">Save<" not in main


@pytest.mark.parametrize("address", [f"/models/{HOOK}", f"/groups/{SHELF}"])
def test_edit_files_is_a_dialog(members_web, address):
    """INE-17, INE-19."""
    page = members_web.get(address).text
    assert re.search(rf'<a [^>]*href="{address}/edit"[^>]* data-dialog', page) and "edit.js" in page
    edit = members_web.get(f"{address}/edit").text
    assert f'data-path="{address}/edit"' in edit
    assert re.search(r'<p class="[^"]*form-status[^"]*" role="status"></p>', edit)


# --- part names (INE-09, INE-19) ----------------------------------------------------------------------------

def test_saving_part_names_changes_nothing_else(shelf_web, library):
    path = library / "Home/Hook/3dbutler.json"
    before = json.loads(path.read_text(encoding="utf-8"))
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', shelf_web.get(f"/models/{HOOK}/edit").text).group(1)
    answer = shelf_web.post(f"/models/{HOOK}/edit", data={"fingerprint": stamp, "part_file": ["left.stl", "right.stl"],
                                                    "part_name": ["L", "R"]})
    assert answer.status_code == 303 and answer.headers["location"] == f"/models/{HOOK}"
    after = json.loads(path.read_text(encoding="utf-8"))
    assert after.pop("file_info") == {"left.stl": {"part_name": "L"}, "right.stl": {"part_name": "R"}}
    before.pop("file_info", None)
    assert {k for k in after if after[k] != before.get(k) and k != "updated_at"} <= set(after) - set(before)
    assert (library / "Home/Hook/left.stl").is_file()


def test_part_names_of_a_model_changed_elsewhere(shelf_web, library):
    """MOD-09: the typed names stay visible."""
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', shelf_web.get(f"/models/{HOOK}/edit").text).group(1)
    path = library / "Home/Hook/3dbutler.json"
    path.write_text(path.read_text(encoding="utf-8").replace("CC0", "MIT"), encoding="utf-8")
    before = path.read_bytes()
    answer = shelf_web.post(f"/models/{HOOK}/edit", data={"fingerprint": stamp, "part_file": "left.stl", "part_name": "L"})
    assert answer.status_code == 409 and 'value="L"' in answer.text and path.read_bytes() == before
    assert f'href="/models/{HOOK}/edit" data-dialog>Reload' in answer.text and ">Save<" not in answer.text


def test_a_refused_saving_counts_as_changed(members_web):
    """INE-19."""
    page = members_web.get(f"/models/{HOOK}/edit").text
    assert "data-dirty" not in page
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', page).group(1)
    answer = members_web.post(f"/models/{HOOK}/edit", data={"fingerprint": stamp, "part_file": ["left.stl", "right.stl"],
                                                    "part_name": ["a", "a"]})
    assert answer.status_code == 400 and "data-dirty" in answer.text


# --- adding and moving files (INE-26, GRP-32) ---------------------------------------------------------------

@pytest.mark.parametrize("address", [f"/models/{HOOK}", f"/groups/{SHELF}"])
def test_adding_files_in_the_dialog(members_web, address):
    """AC-DET-24, INE-26: the answer leads back to "Edit files", also a refusal."""
    assert 'type="file"' not in members_web.get(address).text
    edit = members_web.get(f"{address}/edit").text
    assert f'action="{address}/files"' in edit and 'type="file"' in edit and ">Add files</button>" in edit
    answer = members_web.post(f"{address}/files", files=[("files", ("new.stl", b"solid x\nendsolid x\n"))])
    assert answer.status_code == 303 and answer.headers["location"] == f"{address}/edit"
    assert "new.stl" in members_web.get(f"{address}/edit").text
    refused = members_web.post(f"{address}/files", data={})
    assert refused.status_code == 400 and "<h1>Edit files of" in refused.text and "at least one file" in refused.text


def test_moving_is_previewed(members_web, library):
    """INE-17, GRP-35."""
    address = f"/groups/{SHELF}/member-folders"
    assert re.search(rf'<a [^>]*href="{address}"[^>]* data-needs-saved data-dialog', members_web.get(f"/groups/{SHELF}/edit").text)
    page = members_web.get(address).text
    assert "<td>screw</td><td>screw.stl</td>" in page and "Staying with the group: notes.txt" in page
    assert re.search(rf'href="/groups/{SHELF}/edit" data-cancel data-back', page)
    assert (library / "Home/Shelf/screw.stl").is_file()
    assert members_web.post(address).headers["location"] == f"/groups/{SHELF}"
    assert (library / "Home/Shelf/screw/screw.stl").is_file()
    assert "no model files of its own" in members_web.get(address).text  # nothing left to move
    assert members_web.get("/groups/none/member-folders").status_code == 404
