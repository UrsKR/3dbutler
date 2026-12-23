"""Step 15: collapsible sections on the group and model pages, as the server renders them
(SPEC-044 COL-01 to COL-09). The behaviour in the browser is tested in tests/ui/test_ui_15.py."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
GROUP = "9a1e0c6e-0000-4000-8000-000000001501"
CORE = "9a1e0c6e-0000-4000-8000-000000001502"
GEARS = "9a1e0c6e-0000-4000-8000-000000001503"
EMPTY = "9a1e0c6e-0000-4000-8000-000000001504"
BOX = "9a1e0c6e-0000-4000-8000-000000001505"


@pytest.fixture
def client(config_dir, library):
    group = library / "Workshop" / "Gear Kit"
    group.mkdir(parents=True)
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Gear Kit", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    make_model(library, "Workshop/Gear Kit/Core", id=CORE, files=("a.stl", "b.stl", "c.stl"))
    make_model(library, "Workshop/Gear Kit/Gear Set", id=GEARS, files=("gear.stl",))
    make_model(library, "Workshop/Gear Kit/Spare", id=EMPTY, files=())
    make_model(library, "Workshop/Gear Box", id=BOX, files=("box.scad", "lid.scad", "box.stl", "notes.txt"),
               file_info={"box.scad": {"part_name": "Box"}, "box.stl": {"part_name": "Box"},
                          "lid.scad": {"part_name": "Lid"}})
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url=BASE)


def member(page: str, member_id: str) -> str:
    match = re.search(rf'<details class="member" open data-member="{member_id}">(.*?)</details>', page, re.DOTALL)
    assert match, f"no expanded member section for {member_id}"
    return match.group(1)


def test_member_sections_are_disclosures_with_title_link_and_count(client):
    """COL-01, COL-02, COL-03, COL-06: a disclosure per member, open, its title a link, its count shown."""
    page = client.get(f"/groups/{GROUP}").text
    core = member(page, CORE)
    summary = re.search(r"<summary>(.*?)</summary>", core, re.DOTALL).group(1)
    assert f'<a href="/models/{CORE}">Core</a>' in summary
    assert "3 files" in summary
    assert "<table" in core.split("</summary>")[1]
    assert "1 file<" in member(page, GEARS)
    spare = member(page, EMPTY)
    assert "0 files" in spare and "No files." in spare


def test_members_carry_their_key_and_no_collapse_all(client):
    """COL-05: the members name their group; COL-04 moved to SPEC-056, so no "Collapse all" or "Expand all"."""
    page = client.get(f"/groups/{GROUP}").text
    members = re.search(r'<section class="members"[^>]*>', page).group(0)
    assert f'data-collapse-key="group:{GROUP}"' in members
    assert "Collapse all" not in page and "Expand all" not in page


@pytest.mark.parametrize("path", [f"/groups/{GROUP}", f"/models/{BOX}"])
def test_pages_load_the_section_script(client, path):
    """COL-05, COL-07, COL-08: the script is part of the group and model pages."""
    page = client.get(path).text
    assert re.search(r'<script src="/static/sections\.js(\?[^"]*)?" defer></script>', page)


def test_section_script_is_served(client):
    response = client.get("/static/sections.js")
    assert response.status_code == 200
    assert "localStorage" in response.text


def test_file_sections_carry_their_keys(client):
    """COL-07, COL-08: the table names the model and grouping; each section has a key."""
    page = client.get(f"/models/{BOX}").text
    assert f'data-collapse-key="model:{BOX}:type"' in page
    keys = re.findall(r'<tbody class="files-group[^"]*" data-section="([^"]*)">', page)
    assert keys == ["cad", "printable", "other"]
    page = client.get(f"/models/{BOX}?group=part").text
    assert f'data-collapse-key="model:{BOX}:part"' in page
    keys = re.findall(r'<tbody class="files-group[^"]*" data-section="([^"]*)">', page)
    assert keys == ["Box", "Lid", "Without part name"]


def test_file_sections_have_no_control_without_the_script(client):
    """COL-09: the page as sent shows every section expanded and offers no control."""
    page = client.get(f"/models/{BOX}").text
    assert "section-toggle" not in page
    assert "collapsed" not in re.findall(r'<tbody class="([^"]*)"', page)[0]
