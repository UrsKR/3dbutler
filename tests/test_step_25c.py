"""Step 25c: the page "Edit files", its pen icon, and deleting at the title (SPEC-063 INE-09 to INE-11)."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e81"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e82"
CLIP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e83"
EMPTY = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e84"
RACK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e85"


def make_group(folder, group_id, title):
    data = {"schema_version": 1, "id": group_id, "title": title, "description": "All of them",
            "created_at": "2026-01-01T00:00:00+00:00", "updated_at": "2026-01-01T00:00:00+00:00"}
    (folder / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], license="CC0",
               creator_name="Maker Max", description="Two hooks", source_urls=["https://example.org/x"])
    make_model(library, "Home/Clip", id=CLIP, files=("Clip.stl",))
    make_model(library, "Home/Empty", id=EMPTY, files=())
    make_model(library, "Home/Shelf/Cloud")
    make_group(library / "Home/Shelf", SHELF, "Shelf")
    (library / "Home/Shelf/screw.stl").write_bytes(b"solid x\nendsolid x\n")
    make_model(library, "Home/Rack/Bar")
    make_group(library / "Home/Rack", RACK, "Rack")
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


def main_of(page):
    return page.split("<main>")[1].split("</main>")[0]


def title_row(page):
    return re.search(r'<div class="title-row">(.*?)</div>', page, re.DOTALL).group(1)


@pytest.mark.parametrize(("address", "title", "file"), [(f"/models/{HOOK}", "Hook", "left.stl"),
                                                        (f"/groups/{SHELF}", "Shelf", "screw.stl")])
def test_edit_files(web, address, title, file):
    """AC-8, INE-09: part names and files, nothing else."""
    page = web.get(f"{address}/edit").text
    main = main_of(page)
    assert f"<h1>Edit files of {title}</h1>" in main
    assert f'aria-label="Part name for {file}"' in main and f'aria-label="Delete {file}"' in main
    names = set(re.findall(r'<(?:input|textarea|select)[^>]* name="(\w+)"', main))
    assert names == {"fingerprint", "part_file", "part_name"}
    assert "/delete\"" not in main and "All of them" not in main and "Two hooks" not in main


def test_saving_part_names_changes_nothing_else(web, library):
    path = library / "Home/Hook/3dbutler.json"
    before = json.loads(path.read_text(encoding="utf-8"))
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', web.get(f"/models/{HOOK}/edit").text).group(1)
    answer = web.post(f"/models/{HOOK}/edit", data={"fingerprint": stamp, "part_file": ["left.stl", "right.stl"],
                                                    "part_name": ["L", "R"]})
    assert answer.status_code == 303 and answer.headers["location"] == f"/models/{HOOK}"
    after = json.loads(path.read_text(encoding="utf-8"))
    assert after.pop("file_info") == {"left.stl": {"part_name": "L"}, "right.stl": {"part_name": "R"}}
    before.pop("file_info", None)
    assert {k for k in after if after[k] != before.get(k) and k != "updated_at"} <= set(after) - set(before)
    assert (library / "Home/Hook/left.stl").is_file()


def test_changed_elsewhere(web, library):
    """MOD-09: the typed names stay visible."""
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', web.get(f"/models/{HOOK}/edit").text).group(1)
    path = library / "Home/Hook/3dbutler.json"
    path.write_text(path.read_text(encoding="utf-8").replace("CC0", "MIT"), encoding="utf-8")
    before = path.read_bytes()
    answer = web.post(f"/models/{HOOK}/edit", data={"fingerprint": stamp, "part_file": "left.stl", "part_name": "L"})
    assert answer.status_code == 409 and 'value="L"' in answer.text and path.read_bytes() == before
    assert f'href="/models/{HOOK}/edit">Reload' in answer.text and ">Save<" not in answer.text


@pytest.mark.parametrize("address", [f"/models/{CLIP}", f"/groups/{RACK}", f"/models/{EMPTY}"])
def test_nothing_to_save(web, address):
    """INE-09: "Close" where there are no part names."""
    main = main_of(web.get(f"{address}/edit").text)
    assert re.search(rf'href="{address}" data-cancel>Close</a>', main) and ">Save<" not in main


@pytest.mark.parametrize(("address", "offered"), [(f"/models/{HOOK}", True), (f"/models/{CLIP}", True),
                                                  (f"/groups/{SHELF}", True), (f"/groups/{RACK}", False),
                                                  (f"/models/{EMPTY}", False)])
def test_the_pen_at_files(web, address, offered):
    """AC-8, INE-10: next to "Add files", only when there is something to edit."""
    page = web.get(address).text
    tools = re.search(r'<div class="files-tools">(.*?)</div>', page, re.DOTALL).group(1)
    assert (f'href="{address}/edit" aria-label="Edit files" title="Edit files"' in tools) == offered
    assert "/edit" not in title_row(page)


@pytest.mark.parametrize(("address", "noun"), [(f"/models/{HOOK}", "model"), (f"/groups/{SHELF}", "group")])
def test_deleting_at_the_title(web, address, noun):
    """AC-10, INE-11: the last icon; "Cancel" leads back to the details page."""
    links = re.findall(r'<a class="icon-link[^>]*>', title_row(web.get(address).text))
    assert f'href="{address}/delete"' in links[-1] and "data-dialog" in links[-1]
    assert f'aria-label="Delete {noun}" title="Delete {noun}"' in links[-1]
    assert re.search(rf'href="{address}" data-cancel', web.get(f"{address}/delete").text)
