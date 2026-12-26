"""Step 25d: refinements from the review of all pages (SPEC-063 INE-17 to INE-30)."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e91"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e92"


@pytest.fixture
def web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], description="Two hooks")
    for name in ("Cloud", "Rain"):
        make_model(library, f"Home/Shelf/{name}", keywords=["wall"])
    folder = library / "Home/Shelf"
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "description": "Both", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (folder / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    (folder / "screw.stl").write_bytes(b"solid x\nendsolid x\n")
    (folder / "notes.txt").write_text("x", encoding="utf-8")
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


@pytest.mark.parametrize("address", [f"/models/{HOOK}", f"/groups/{SHELF}"])
def test_edit_files_is_a_dialog(web, address):
    """INE-17, INE-19."""
    page = web.get(address).text
    assert re.search(rf'<a [^>]*href="{address}/edit"[^>]* data-dialog', page) and "edit.js" in page
    edit = web.get(f"{address}/edit").text
    assert f'data-path="{address}/edit"' in edit
    assert re.search(r'<p class="[^"]*form-status[^"]*" role="status"></p>', edit)


@pytest.mark.parametrize(("address", "folder"), [(f"/models/{HOOK}", "Hook"), (f"/groups/{SHELF}", "Shelf")])
def test_description_and_directory(web, library, address, folder):
    """INE-21, INE-22, INE-28: "More information" ends the page; the directory is its last entry."""
    page = web.get(address).text
    assert page.index('class="details-main"') < page.index("description-block") < page.index('class="viewer')
    more = page[page.index('class="more-info"'):]
    assert "<section" not in more and "<table" not in more
    last = re.findall(r"<dt>([^<]*)</dt><dd>(.*?)</dd>", more, re.DOTALL)[-1]
    assert last == ("Directory", f"<code>{library / 'Home' / folder}</code>")
    assert page.count("Directory") == 1 and "Added files are copied" not in page


def test_moving_is_previewed(web, library):
    """INE-17, SPEC-043 OWN-06."""
    address = f"/groups/{SHELF}/member-folders"
    assert re.search(rf'<a [^>]*href="{address}"[^>]* data-needs-saved data-dialog', web.get(f"/groups/{SHELF}/edit").text)
    page = web.get(address).text
    assert "<td>screw</td><td>screw.stl</td>" in page and "Staying with the group: notes.txt" in page
    assert re.search(rf'href="/groups/{SHELF}/edit" data-cancel data-back', page)
    assert (library / "Home/Shelf/screw.stl").is_file()
    assert web.post(address).headers["location"] == f"/groups/{SHELF}"
    assert (library / "Home/Shelf/screw/screw.stl").is_file()
    assert "no model files of its own" in web.get(address).text  # nothing left to move
    assert web.get("/groups/none/member-folders").status_code == 404


def test_a_refused_saving_counts_as_changed(web):
    """INE-19."""
    page = web.get(f"/models/{HOOK}/edit").text
    assert "data-dirty" not in page
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', page).group(1)
    answer = web.post(f"/models/{HOOK}/edit", data={"fingerprint": stamp, "part_file": ["left.stl", "right.stl"],
                                                    "part_name": ["a", "a"]})
    assert answer.status_code == 400 and "data-dirty" in answer.text


def test_headings_of_members_once(web):
    """INE-23."""
    page = web.get(f"/groups/{SHELF}").text
    members = page[page.index('<section class="members"'):]
    assert members.count('class="files member-headings" aria-hidden="true"') == 1
    assert members.count('<thead class="visually-hidden">') == 2


def test_keywords_page(web, library):
    """INE-25: click to rename, the number leads to the overview."""
    page = web.get("/keywords").text
    assert '<a href="/?kw=wall">3 models</a>' in page and "<th>Rename</th>" not in page
    form = re.search(r'<form method="post" action="/keywords/rename".*?</form>', page, re.DOTALL).group(0)
    assert " hidden" in form.split(">")[0] and 'value="wall"' in form and "merges" in form
    assert web.post("/keywords/rename", data={"old": "wall", "new": "metal"}).status_code == 200
    assert json.loads((library / "Home/Hook/3dbutler.json").read_text(encoding="utf-8"))["keywords"] == ["metal"]


@pytest.mark.parametrize("address", [f"/models/{HOOK}", f"/groups/{SHELF}"])
def test_adding_files_in_the_dialog(web, address):
    """AC-19, INE-26: the answer leads back to "Edit files", also a refusal."""
    assert 'type="file"' not in web.get(address).text
    edit = web.get(f"{address}/edit").text
    assert f'action="{address}/files"' in edit and 'type="file"' in edit and ">Add files</button>" in edit
    answer = web.post(f"{address}/files", files=[("files", ("new.stl", b"solid x\nendsolid x\n"))])
    assert answer.status_code == 303 and answer.headers["location"] == f"{address}/edit"
    assert "new.stl" in web.get(f"{address}/edit").text
    refused = web.post(f"{address}/files", data={})
    assert refused.status_code == 400 and "<h1>Edit files of" in refused.text and "at least one file" in refused.text


def test_one_icon_for_adding_to_a_group(web):
    """INE-29."""
    page = web.get(f"/groups/{SHELF}").text
    assert "Add model to this group" in page and "Add folder to this group" not in page
