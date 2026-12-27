"""Groups (specs/areas/groups.md): the corrections of version 1.4.1 (Q-410 to Q-415)."""

import html
import json
import re
from pathlib import Path

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import folder_fixes
from threedbutler.folder_fixes import FixError, create_member_folders, plan_member_folders
from threedbutler.groups import read_group_record
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

KIT = "9a1e0c6e-0000-4000-8000-000000000a01"
CLIP = "9a1e0c6e-0000-4000-8000-000000000a02"
TRAY = "9a1e0c6e-0000-4000-8000-000000000a03"
HOOK = "9a1e0c6e-0000-4000-8000-000000000a04"
STL = b"solid a\nendsolid a\n"


def make_group(library, *files, **fields):
    directory = library / "Home" / "Kit"
    directory.mkdir(parents=True)
    data = {"schema_version": 1, "id": KIT, "title": "Kit", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00", **fields}
    (directory / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    for name in files:
        (directory / name).write_bytes(STL)
    return directory


def named(parts):
    return {name: {"part_name": part} for name, part in parts.items()}


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library_root=library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url="http://127.0.0.1:8765",
                      follow_redirects=False)


def fail_for(monkeypatch, *names):
    original = Path.rename

    def rename(self, target):
        if self.name in names:
            raise PermissionError(13, "Permission denied")
        return original(self, target)

    monkeypatch.setattr(Path, "rename", rename)


# --- moving own files into member folders: completely or not at all (Q-410) ----------------------------------

def test_a_failed_move_is_undone(library, monkeypatch):
    """AC-GRP-26, GRP-36."""
    kit = make_group(library, "a.stl", "b.3mf", "b.stl", preview_file="a.stl", file_info=named({"a.stl": "arm"}))
    before = snapshot(kit)
    fail_for(monkeypatch, "b.stl")
    with pytest.raises(FixError) as error:
        create_member_folders(kit)
    assert str(error.value) == "b.stl could not be moved into b: Permission denied. Nothing was changed."
    assert snapshot(kit) == before
    assert not (kit / "a").exists() and not (kit / "b").exists()


@pytest.mark.parametrize("step", ["write_sidecar", "write_group_record"])
def test_a_record_that_cannot_be_written_undoes_the_move(library, monkeypatch, step):
    """GRP-36: the files alone are not enough."""
    kit = make_group(library, "a.stl", "b.stl")
    before = snapshot(kit)

    def full(*_):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(folder_fixes, step, full)
    with pytest.raises(FixError, match="No space left on device. Nothing was changed."):
        create_member_folders(kit)
    assert snapshot(kit) == before
    assert not (kit / "a").exists() and not (kit / "b").exists()


def test_what_cannot_be_undone_is_named(library, monkeypatch):
    """GRP-36: never "Nothing was changed" if that is not true."""
    kit = make_group(library, "a.stl", "b.stl")
    original = Path.rename

    def rename(self, target):
        if self.name == "b.stl" or self.parent.name == "a":
            raise PermissionError(13, "Permission denied")
        return original(self, target)

    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(FixError) as error:
        create_member_folders(kit)
    assert "Nothing was changed" not in str(error.value)
    assert "a.stl could not be moved back and is still in a." in str(error.value)
    assert (kit / "a" / "a.stl").is_file()


# --- the names of the new members (Q-411) ---------------------------------------------------------------------

def test_new_members_are_named_without_the_title_of_the_group(library):
    """AC-GRP-25, GRP-32: also in the preview, as it uses the same plan."""
    kit = make_group(library, "Kit - frame.stl", "Kit - frame.txt", "Kit.stl", "Kit 2.stl", "Kitchen.stl")
    assert plan_member_folders(kit) == [
        ("frame", ["Kit - frame.stl", "Kit - frame.txt"]), ("Kit", ["Kit.stl"]), ("Kit 2", ["Kit 2.stl"]),
        ("Kitchen", ["Kitchen.stl"])]
    create_member_folders(kit)
    assert read_sidecar(kit / "frame").title == "frame"
    assert (kit / "frame" / "Kit - frame.stl").is_file()


def test_a_shortened_name_that_is_taken_gets_a_number(library):
    """GRP-32, LIB-05."""
    kit = make_group(library, "Kit - frame.stl")
    make_model(library, "Home/Kit/Frame", files=("old.stl",))
    assert plan_member_folders(kit) == [("frame (2)", ["Kit - frame.stl"])]


# --- "Tidy name" for the group's own files (Q-412) --------------------------------------------------------------

def test_tidy_name_in_the_row_of_an_own_file(web, library):
    """AC-GRP-27, GRP-16, TDY-04, TDY-05."""
    kit = make_group(library, "x1.stl", "x1.gcode", preview_file="x1.stl", file_info=named({"x1.stl": "frame"}))
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl",))
    page = web.get(f"/groups/{KIT}").text
    assert re.findall(r'data-confirm="(Rename [^"]*)"', page) == [
        "Rename x1.stl to Kit - frame.stl? x1.gcode is renamed with it."]
    answer = web.post(f"/groups/{KIT}/tidy-file", data={"name": "x1.stl", "new_name": "Kit - frame.stl"})
    assert answer.status_code == 303 and answer.headers["location"] == f"/groups/{KIT}"
    assert (kit / "Kit - frame.stl").is_file() and (kit / "Kit - frame.gcode").is_file()
    assert (kit / "Clip" / "c1.stl").is_file()
    record = read_group_record(kit)
    assert record.file_info["Kit - frame.stl"] == {"part_name": "frame"} and record.preview_file == "Kit - frame.stl"
    assert "/tidy-file" not in web.get(f"/groups/{KIT}").text


def test_tidy_name_of_an_own_file_is_refused(web, library):
    """TDY-05: a name that is taken, a name the user did not see, a file of a member, an unknown group."""
    kit = make_group(library, "x1.stl", "Kit - Frame.stl", file_info=named({"x1.stl": "frame"}))
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl",))
    before = snapshot(kit)
    address = f"/groups/{KIT}/tidy-file"
    assert web.post(address, data={"name": "x1.stl", "new_name": "Kit - frame.stl"}).status_code == 400
    assert web.post(address, data={"name": "x1.stl", "new_name": "other.stl"}).status_code == 409
    assert web.post(address, data={"name": "Clip/c1.stl", "new_name": "Clip.stl"}).status_code == 404
    assert web.post(f"/groups/{TRAY}/tidy-file", data={"name": "x1.stl", "new_name": "x"}).status_code == 404
    assert snapshot(kit) == before


def test_a_failed_tidy_name_says_which_file(web, library, monkeypatch):
    """TDY-05, LIB-16."""
    make_group(library, "x1.stl", file_info=named({"x1.stl": "frame"}))
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl",))

    def refuse(*_):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr("threedbutler.renaming._rename", refuse)
    answer = web.post(f"/groups/{KIT}/tidy-file", data={"name": "x1.stl", "new_name": "Kit - frame.stl"})
    assert answer.status_code == 500 and "x1.stl could not be renamed: Permission denied" in html.unescape(answer.text)


# --- the chosen thumbnail (Q-413) -------------------------------------------------------------------------------

@pytest.mark.parametrize("choice", ["all", "forget"])
def test_the_thumbnail_is_automatic_when_its_member_is_gone(web, library, choice):
    """AC-GRP-20, MEM-07."""
    kit = make_group(library, preview_file="Clip/c1.stl")
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl",))
    make_model(library, "Home/Kit/Tray", id=TRAY, files=("t1.stl",))
    assert web.post(f"/models/{CLIP}/delete", data={"choice": choice}).status_code == 303
    assert read_group_record(kit).preview_file is None
    assert "Clip/c1.stl" not in web.get(f"/groups/{KIT}").text


@pytest.mark.parametrize("choice", ["all", "forget"])
def test_the_thumbnail_of_another_member_stays(web, library, choice):
    """MEM-07: only the choice of the member that is gone is removed; otherwise the record is not touched."""
    kit = make_group(library, preview_file="Tray/t1.stl")
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl",))
    make_model(library, "Home/Kit/Tray", id=TRAY, files=("t1.stl",))
    before = (kit / "3dbutler-group.json").read_bytes()
    web.post(f"/models/{CLIP}/delete", data={"choice": choice})
    assert (kit / "3dbutler-group.json").read_bytes() == before


@pytest.mark.parametrize(("deleted", "left"), [("c1.stl", None), ("c2.stl", "Clip/c1.stl")])
def test_the_thumbnail_is_automatic_when_its_file_is_deleted(web, library, deleted, left):
    """AC-GRP-20, MEM-07 (Q-415): the member stays; another file of it changes nothing."""
    kit = make_group(library, preview_file="Clip/c1.stl")
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl", "c2.stl"))
    web.get(f"/groups/{KIT}")
    assert web.post(f"/models/{CLIP}/delete-file", data={"name": deleted}).status_code == 303
    assert read_group_record(kit).preview_file == left
    assert ("Clip/c1.stl" in web.get(f"/groups/{KIT}").text) == bool(left)


# --- the folder of a new group (Q-414) ----------------------------------------------------------------------------

def start(web, model, title):
    return web.post(f"/models/{model}/group", data={"target": "new-group", "group_title": title})


def test_a_new_group_gets_a_number_if_the_folder_is_taken(web, library):
    """AC-GRP-14, MEM-06, LIB-05."""
    make_group(library)
    make_model(library, "Home/Kit/Clip", id=CLIP)
    make_model(library, "Home/Hook", id=HOOK)
    before = snapshot(library / "Home" / "Kit")
    assert start(web, HOOK, "kit").status_code == 303
    group = library / "Home" / "kit (2)"
    assert read_group_record(group).title == "kit"
    assert (group / "Hook" / "3dbutler.json").is_file() and not (library / "Home" / "Hook").exists()
    assert snapshot(library / "Home" / "Kit") == before


def test_a_new_group_takes_the_place_of_a_numbered_model(web, library):
    """MEM-01, LIB-05: the model's own folder does not count as taken."""
    make_model(library, "Home/Hook", id=CLIP)
    make_model(library, "Home/Hook (2)", id=HOOK, title="Hook")
    assert start(web, HOOK, "Hook").status_code == 303
    assert (library / "Home" / "Hook (2)" / "Hook (2)" / "3dbutler.json").is_file()
    assert read_group_record(library / "Home" / "Hook (2)").title == "Hook"


# --- a folder with the records of a model and a group is a model (GRP-09, Q-496) ------------------------------

@pytest.fixture
def both(library, web):
    """The model "Clip" with a group record copied into its folder."""
    directory = make_model(library, "Home/Clip", id=CLIP, title="Clip", files=("clip.stl", "lid.stl"))
    (directory / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": KIT, "title": "Kit", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    return directory


def only_the_model(web, directory):
    """The library shows one card, and the group record is as it was."""
    assert [card.id for card in web.app.state.butler.library().cards] == [CLIP]
    assert json.loads((directory / "3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Kit"
    assert "description" not in json.loads((directory / "3dbutler-group.json").read_text(encoding="utf-8"))


def stamp_of(web):
    return web.get(f"/models/{CLIP}/fields/title").json()["fingerprint"]


def test_a_field_is_saved_in_the_record_of_the_model(web, both):
    answer = web.post(f"/models/{CLIP}/fields/description", data={"value": "Holds", "fingerprint": stamp_of(web)})
    assert answer.json()["saved"]
    assert read_sidecar(both).description == "Holds"
    only_the_model(web, both)


def test_part_names_are_saved_in_the_record_of_the_model(web, both):
    web.post(f"/models/{CLIP}/edit", data={"fingerprint": stamp_of(web), "part_file": ["clip.stl", "lid.stl"],
                                           "part_name": ["Clip", "Lid"]})
    assert read_sidecar(both).file_info["lid.stl"] == {"part_name": "Lid"}
    only_the_model(web, both)


def test_renaming_changes_the_record_of_the_model(web, both):
    page = web.get(f"/models/{CLIP}/rename", params={"title": "Hook", "fingerprint": stamp_of(web)}).text
    signature = re.search(r'name="signature" value="([^"]*)"', page)[1]
    web.post(f"/models/{CLIP}/rename", data={"title": "Hook", "fingerprint": stamp_of(web),
                                             "signature": html.unescape(signature)})
    assert read_sidecar(both.parent / "Hook").title == "Hook"
    only_the_model(web, both.parent / "Hook")


def test_it_can_become_a_member(library, web, both):
    answer = web.post(f"/models/{CLIP}/group", data={"target": "new-group", "group_title": "Fasteners"})
    assert answer.status_code == 303
    group, = web.app.state.butler.library().groups
    assert (group.title, group.members) == ("Fasteners", [CLIP])
