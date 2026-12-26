"""Sorting out folders (specs/areas/sorting.md): the corrections of version 1.4.4 (Q-433 to Q-439)."""

import html
import json
import re

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler import splitting
from threedbutler.folder_fixes import plan_member_folders, plan_model_folders
from threedbutler.groups import GroupRecord, write_group_record
from threedbutler.settings import Settings, save_settings
from threedbutler.splitting import (
    DISSOLVE,
    GROUP,
    SEPARATE,
    SplitRefused,
    propose_split,
    split_model,
    stamp,
)
from threedbutler.web.app import create_app

OLD = "2024-01-01T00:00:00+00:00"


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library_root=library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url="http://127.0.0.1:8765",
                      follow_redirects=False)


def put(root, *names):
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(STL_BYTES)


def record(folder, name="3dbutler.json"):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def everything(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


def adopted(library):
    return sorted(p.parent.relative_to(library).as_posix() for p in library.rglob("3dbutler.json"))


def problems(web):
    """The list in the overview: heading -> entries."""
    page = web.get("/").text
    if 'id="problems"' not in page:
        return {}
    part = page.split('id="problems"')[1].split("</details>")[0]
    found = {}
    for head, body in re.findall(r"<h3>(.*?) · \d+</h3>(.*?)</ul>", part, re.DOTALL):
        found[html.unescape(head)] = [html.unescape(re.sub(r"<[^>]+>", "", entry)).strip()
                                      for entry in re.findall(r"<li>(<code>.*?</code>[^<]*)", body)]
    return found


# --- folders that cannot be read (Q-433) ------------------------------------------------------------------------

def test_a_folder_that_cannot_be_read_is_a_problem(web, library, locked_folder):
    """AC-SRT-25: in a model and in a category; everything else stays usable."""
    lamp = make_model(library, "Lamp")
    make_model(library, "Hook")
    put(library, "Lamp/images/photo.stl", "Secret/x.stl")
    locked_folder(lamp / "images")
    locked_folder(library / "Secret")
    page = web.get("/")
    assert page.status_code == 200 and "Lamp" in page.text and "Hook" in page.text
    assert problems(web) == {"Cannot be read": ["Lamp/images: Permission denied", "Secret: Permission denied"]}
    address = f"/models/{record(lamp)['id']}"
    for path in (address, f"{address}/edit", f"{address}/delete"):
        assert web.get(path).status_code == 200, path
    assert "model.stl" in web.get(address).text
    assert web.post("/rescan").status_code == 303 and web.get("/").status_code == 200


def test_a_model_with_such_a_folder_is_not_dissolved(web, library, locked_folder):
    bundle = make_model(library, "Bundle", files=("cat.stl", "dog.stl"))
    put(bundle, "Sub/s.stl")
    locked_folder(bundle / "Sub")
    page = web.get(f"/models/{record(bundle)['id']}/split")
    assert page.status_code == 200 and "cannot be dissolved" in page.text and "Sub" in page.text


# --- "Create model folder(s)" (Q-435) ---------------------------------------------------------------------------

def test_model_folders_follow_the_rule_of_splitting(library):
    """AC-SRT-26; the member folders of a group do not (GRP-32)."""
    names = ("goblin.stl", "goblin_supported.stl", "goblin_notes.txt", "orc.stl")
    put(library, *names)
    assert plan_model_folders(library) == [
        ("goblin", ["goblin.stl", "goblin_supported.stl", "goblin_notes.txt"]), ("orc", ["orc.stl"])]
    group = library / "Group"
    put(group, *names)
    write_group_record(group, GroupRecord.new("Group"))
    assert [name for name, _ in plan_member_folders(group)] == ["goblin", "goblin_supported", "orc"]


# --- splitting (Q-436, Q-437) -----------------------------------------------------------------------------------

@pytest.fixture
def bundle(library):
    folder = make_model(library, "Minis/Bundle", files=("cat.stl", "dog.stl"), creator_name="Jo Example", created_at=OLD,
                        keywords=["mini"], preview_file="Sub/s.stl", note="kept",
                        file_info={"Sub/s.stl": {"part_name": "tail"}, "Sub/t.stl": {"part_name": "Sub"},
                                   "Sub/Deep/d.stl": {"part_name": "Sub / Deep"}})
    put(folder, "Sub/s.stl", "Sub/t.stl", "Sub/Deep/pic.png")
    return folder


@pytest.mark.parametrize(("result", "home"), [(SEPARATE, "Minis/Bundle"), (GROUP, "Minis/Bundle"), (DISSOLVE, "Minis")])
def test_sub_folders_become_models_with_the_details(web, library, bundle, result, home):
    """AC-SRT-27."""
    web.get("/")
    split_model(bundle, propose_split(bundle, "name", result), stamp(bundle))
    sub = record(library / home / "Sub")
    assert (sub["title"], sub["creator_name"], sub["keywords"], sub["note"]) == ("Sub", "Jo Example", ["mini"], "kept")
    assert sub["preview_file"] == "s.stl" and sub["created_at"] == OLD
    assert {n: i["part_name"] for n, i in sub["file_info"].items() if "part_name" in i} == {
        "s.stl": "tail", "Deep/pic.png": "Deep"}
    for name in ("cat", "dog"):
        assert record(library / home / name)["created_at"] == OLD
    if result == GROUP:
        group = record(bundle, "3dbutler-group.json")
        assert (group["created_at"], group["note"], group["preview_file"]) == (OLD, "kept", "Sub/s.stl")


def test_all_models_are_shown_right_after_splitting(web, library, bundle):
    """AC-SRT-27, through the page."""
    web.get("/")
    address = f"/models/{record(bundle)['id']}/split"
    page = web.get(address).text
    assert "next rescan" not in page
    answer = web.post(address, data={
        "stamp": re.search(r'name="stamp" value="([^"]*)"', page)[1], "by": "name", "result": "separate",
        "model": ["m0", "m1"], "title": ["cat", "dog"], "file": ["cat.stl", "dog.stl"], "to": ["m0", "m1"]})
    assert answer.status_code == 303
    shown = web.get("/").text
    assert all(f'<span class="title">{name}</span>' in shown for name in ("cat", "dog", "Sub"))


def test_splitting_is_undone_if_a_sub_folder_gets_no_record(library, bundle, monkeypatch):
    """SPL-08."""
    before, original = everything(library), splitting.write_sidecar

    def write(folder, new):
        if folder.name == "Sub":
            raise PermissionError(13, "Permission denied")
        original(folder, new)

    monkeypatch.setattr(splitting, "write_sidecar", write)
    with pytest.raises(SplitRefused, match="Nothing was changed"):
        split_model(bundle, propose_split(bundle), stamp(bundle))
    assert everything(library) == before


def test_a_group_made_from_a_model_keeps_its_date(web, library):
    """AC-SRT-29."""
    box = make_model(library, "Box", created_at=OLD, note="kept")
    make_model(library, "Box/Lid")
    seen = re.search(r'name="stamp" value="([^"]*)"', web.get("/sort?at=Box").text)[1]
    web.post("/sort", data={"path": "Box", "answer": "group", "stamp": seen, "confirmed": "1"})
    group = record(box, "3dbutler-group.json")
    assert (group["created_at"], group["note"]) == (OLD, "kept")


# --- only the folder concerned is adopted (Q-438) ---------------------------------------------------------------

def fix(web, action, path, **more):
    return web.post("/problems/fix", data={"action": action, "path": path, "next": "/", **more})


def test_deleting_an_empty_folder_adopts_nothing(web, library):
    """AC-SRT-30, ADD-01."""
    (library / "Empty").mkdir()
    web.get("/")
    put(library, "New/new.stl")
    fix(web, "delete-folder", "Empty")
    assert not (library / "Empty").exists() and adopted(library) == []
    web.post("/rescan")
    assert adopted(library) == ["New"]


def test_creating_model_folders_adopts_only_there(web, library):
    """AC-SRT-30."""
    put(library, "goblin.stl")
    make_model(library, "Figures/Knight")
    put(library, "Figures/orc.stl")
    web.get("/")
    put(library, "New/new.stl")
    fix(web, "create-models", "Figures")
    assert adopted(library) == ["Figures/Knight", "Figures/orc"]
    fix(web, "create-models", ".")
    assert adopted(library) == ["Figures/Knight", "Figures/orc", "goblin"]


def test_answers_adopt_only_there(web, library):
    """AC-SRT-30: also after "Ask again"."""
    put(library, "Dragon/STL/a.stl", "Dragon/Supported/b.stl", "Box/box.stl", "Box/Lid/lid.stl", "Plain/p.stl")
    (library / "Plain/3dbutler-ignore.json").write_text('{"schema_version": 1, "folder": true}', encoding="utf-8")
    web.post("/rescan")
    put(library, "New/new.stl")
    seen = re.search(r'name="stamp" value="([^"]*)"', web.get("/sort?at=Dragon").text)[1]
    web.post("/sort", data={"path": "Dragon", "answer": "several", "stamp": seen})
    assert adopted(library) == ["Dragon/STL", "Dragon/Supported"]
    fix(web, "ask-again", "Plain", kind="folder", name="")
    assert adopted(library) == ["Dragon/STL", "Dragon/Supported", "Plain"]
    page = web.get("/sort/split?path=Box&result=dissolve").text
    web.post("/sort/split", data={
        "path": "Box", "stamp": re.search(r'name="stamp" value="([^"]*)"', page)[1], "by": "name", "result": "dissolve",
        "model": ["m0"], "title": ["box"], "file": ["box.stl"], "to": ["m0"]})
    assert adopted(library) == ["Dragon/STL", "Dragon/Supported", "Lid", "Plain", "box"]


# --- headings (Q-439) -------------------------------------------------------------------------------------------

def test_headings(web, library):
    """AC-SRT-31."""
    make_model(library, "A", id="6e0c7a1e-0000-4000-8000-000000000d01")
    make_model(library, "B", id="6e0c7a1e-0000-4000-8000-000000000d01")
    (make_model(library, "C") / "3dbutler.json").write_text("{broken", encoding="utf-8")
    assert list(problems(web)) == ["Details cannot be read", "Not shown: a copy with the same ID as another model"]
