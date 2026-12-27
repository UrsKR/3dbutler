"""The own files of a group (specs/areas/groups.md, GRP-16, GRP-32 to GRP-36)."""

import html
import re
from pathlib import Path

import pytest
from conftest import (
    GROUP_FILE,
    client_for,
    make_group,
    make_model,
    put,
    rename_entry,
    save_field,
    snapshot,
)

from threedbutler import folder_fixes
from threedbutler.folder_fixes import FixError, create_member_folders, plan_member_folders
from threedbutler.groups import read_group_record
from threedbutler.renaming import plan_rename
from threedbutler.sidecar import read_sidecar

G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"
KIT = "9a1e0c6e-0000-4000-8000-000000000a01"
CLIP = "9a1e0c6e-0000-4000-8000-000000000a02"
TRAY = "9a1e0c6e-0000-4000-8000-000000000a03"
G_SAMPLES = "9a1e0c6e-0000-4000-8000-0000000005a1"
URL = "https://example.com/filament-samples"


@pytest.fixture
def collection(library):
    """G-3 (Droid7 with an own file) and G-1 (Shelf, members only)."""
    dummy = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY, description="Print the 3MF.")
    (dummy / "droid7_v2.3mf").write_bytes(b"3mf")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", id=CORE, files=("frame.stl",))
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Gear Set", id=GYM, files=("gear setup.stl",))
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=("Cloud 80 x 80.stl",))
    make_model(library, "Home/Slatwall/Shelf/Hooks", files=("hooks.stl",))
    make_model(library, "Home/Slatwall/Hook", files=("hook.stl",))
    return library


@pytest.fixture
def client(config_dir, collection):
    return client_for(config_dir, collection)


def hidden(page, name):
    marker = f'name="{name}" value="'
    start = page.index(marker) + len(marker)
    return page[start:page.index('"', start)]


def save_parts(client, group_id, **names):
    """Save part names on the page "Edit files" of a group."""
    page = client.get(f"/groups/{group_id}/edit").text
    return client.post(f"/groups/{group_id}/edit", follow_redirects=False, data={
        "fingerprint": hidden(page, "fingerprint"), "part_file": list(names["parts"]),
        "part_name": list(names["parts"].values())})


def cards(page):
    return re.findall(r'<span class="title">([^<]*)</span>', page)


def make_kit(library, *files, **fields):
    return put(make_group(library, "Home/Kit", KIT, **fields), *files)


def named(parts):
    return {name: {"part_name": part} for name, part in parts.items()}


def webloc(path, url):
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict><key>URL</key>'
                    f"<string>{url}</string></dict></plist>\n", encoding="utf-8")


@pytest.fixture
def samples(library):
    """AC-GRP-23: one SCAD file and a link file of the group, two members."""
    group = make_group(library, "Printing/Filament/Samples", G_SAMPLES,
                       file_info={"FilamentTester.scad": {"part": "Generator"}})
    (group / "FilamentTester.scad").write_text("cube(10);", encoding="utf-8")
    webloc(group / "Filament Samples.webloc", URL)
    make_model(library, "Printing/Filament/Samples/Box", files=("box.stl",))
    make_model(library, "Printing/Filament/Samples/Sample Tiles", files=("card.stl",))
    return group


@pytest.fixture
def dummy(library):
    group = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY, preview_file="droid7.3mf")
    for name in ("droid7.3mf", "droid7.stl", "droid7.txt", "base.stl", "notes.txt"):
        (group / name).write_bytes(b"data")
    webloc(group / "Droid.webloc", URL)
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", files=("frame.stl",))
    return group


def fail_for(monkeypatch, *names):
    original = Path.rename

    def rename(self, target):
        if self.name in names:
            raise PermissionError(13, "Permission denied")
        return original(self, target)

    monkeypatch.setattr(Path, "rename", rename)


@pytest.fixture
def samples_client(config_dir, library, samples, dummy):
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", files=("cloud.stl",))
    return client_for(config_dir, library)


# --- editing them (GRP-16) ----------------------------------------------------------------------------------

def test_edit_page_shows_own_files(client):
    """AC-GRP-21, GRP-16: own files with part names, even with a single 3MF (no single-part setting for groups)."""
    page = client.get(f"/groups/{G_DUMMY}/edit").text
    assert 'aria-label="Part name for droid7_v2.3mf"' in page
    assert "frame.stl" not in page  # member files are edited on the members' pages
    assert "Renaming the group names files by part name only when all have one." in page
    assert 'data-noun="group"' in page


def test_edit_part_names_of_own_files(client, collection):
    """GRP-09, GRP-16: part names of the group's own files are stored in the group record."""
    response = save_parts(client, G_DUMMY, parts={"droid7_v2.3mf": "body"})
    assert response.status_code == 303
    record = read_group_record(collection / "Toys & Gaming/Miniatures/Droid7")
    assert record.file_info == {"droid7_v2.3mf": {"part_name": "body"}}


def test_concurrent_change_is_refused(client, collection):
    """MOD-09 for groups."""
    stamp = hidden(client.get(f"/groups/{G_DUMMY}/edit").text, "fingerprint")
    save_field(client, f"/groups/{G_DUMMY}", "description", "elsewhere")
    response = client.post(f"/groups/{G_DUMMY}/edit", data={"part_file": "droid7_v2.3mf", "part_name": "mine",
                                                            "fingerprint": stamp})
    assert response.status_code == 409 and "changed elsewhere" in response.text and 'value="mine"' in response.text
    record = read_group_record(collection / "Toys & Gaming/Miniatures/Droid7")
    assert record.description == "elsewhere" and "droid7_v2.3mf" not in record.file_info


def test_title_change_renames_group_folder_and_own_files_only(client, collection):
    """AC-GRP-11, GRP-16: the group folder and its own files follow the title; members keep their names."""
    page = client.get(save_field(client, f"/groups/{G_DUMMY}", "title", "Lucky Droid").json()["preview"]).text
    assert "Folder Droid7" in page and "Folder Lucky Droid" in page and "Lucky Droid.3mf" in page
    assert "frame.stl" not in page
    response = rename_entry(client, f"/groups/{G_DUMMY}", "Lucky Droid")
    assert response.status_code == 303
    group = collection / "Toys & Gaming/Miniatures/Lucky Droid"
    assert not (collection / "Toys & Gaming/Miniatures/Droid7").exists()
    assert (group / "Lucky Droid.3mf").is_file()
    assert (group / "Core" / "frame.stl").is_file() and (group / "Gear Set" / "gear setup.stl").is_file()
    assert read_group_record(group).title == "Lucky Droid"
    assert read_group_record(group).file_info == {"Lucky Droid.3mf": {"part_name": "droid7_v2"}}  # LIB-14
    assert "Lucky Droid" in client.get(f"/groups/{G_DUMMY}").text
    member = client.get(f"/models/{CORE}")
    assert member.status_code == 200 and "Lucky Droid" in member.text
    assert cards(client.get("/").text) == ["Hook", "Lucky Droid", "Shelf"]


def test_title_change_of_group_without_own_files(client, collection):
    """AC-GRP-11: "Shelf" -> "Slatwall Shelf"; no member folder or file is renamed."""
    assert rename_entry(client, f"/groups/{G_SHELF}", "Slatwall Shelf").status_code == 303
    group = collection / "Home/Slatwall/Slatwall Shelf"
    assert (group / "Cloud" / "Cloud 80 x 80.stl").is_file() and (group / "Hooks" / "hooks.stl").is_file()
    assert not (collection / "Home/Slatwall/Shelf").exists()


def test_rename_plan_of_a_group_is_never_single_part(collection):
    """GRP-16: a group's own single STL gets a part name like in a multi-part model (LIB-14)."""
    from threedbutler.groups import read_group_record as read

    directory = collection / "Toys & Gaming/Miniatures/Droid7"
    plan = plan_rename(directory, read(directory), "Lucky")
    assert [(f.old, f.new, f.part_after) for f in plan.files] == [("droid7_v2.3mf", "Lucky.3mf", "droid7_v2")]


def test_title_change_conflict_with_member_folder(client, collection):
    """LIB-14a: an own file would get the name of an existing entry in the group folder."""
    (collection / "Toys & Gaming/Miniatures/Droid7/Core.3mf").mkdir()  # a folder in the way, not a member
    page = client.get(save_field(client, f"/groups/{G_DUMMY}", "title", "Core").json()["preview"]).text
    assert "The group cannot be renamed" in page and "Rename and save" not in page


def test_tidy_own_files(client, collection):
    """GRP-16, TDY-01: offered once every own CAD and printable file has a part name (a group is never
    single-part); tidied with the group's title."""
    assert f'href="/groups/{G_DUMMY}/tidy"' not in client.get(f"/groups/{G_DUMMY}/edit").text
    save_parts(client, G_DUMMY, parts={"droid7_v2.3mf": "body"})
    assert f'href="/groups/{G_DUMMY}/tidy"' in client.get(f"/groups/{G_DUMMY}/edit").text
    page = client.get(f"/groups/{G_DUMMY}/tidy").text
    assert "Droid7 - body.3mf" in page and "frame.stl" not in page
    response = client.post(f"/groups/{G_DUMMY}/tidy", data={"signature": hidden(page, "signature")},
                           follow_redirects=False)
    assert response.status_code == 303
    group = collection / "Toys & Gaming/Miniatures/Droid7"
    assert (group / "Droid7 - body.3mf").is_file() and (group / "Core" / "frame.stl").is_file()


def test_delete_own_file(client, collection):
    response = client.post(f"/groups/{G_DUMMY}/delete-file", data={"name": "droid7_v2.3mf"},
                           follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/groups/{G_DUMMY}/edit"
    assert not (collection / "Toys & Gaming/Miniatures/Droid7/droid7_v2.3mf").exists()
    assert "droid7_v2.3mf" not in client.get(f"/groups/{G_DUMMY}").text


def test_member_files_cannot_be_deleted_from_the_group(client, collection):
    response = client.post(f"/groups/{G_DUMMY}/delete-file", data={"name": "Core/frame.stl"})
    assert response.status_code == 400
    assert (collection / "Toys & Gaming/Miniatures/Droid7/Core/frame.stl").is_file()


def test_add_own_files(client, collection):
    """AC-GRP-21."""
    response = client.post(f"/groups/{G_SHELF}/files", files={"files": ("Assembly.pdf", b"pdf")},
                           follow_redirects=False)
    assert response.status_code == 303
    assert (collection / "Home/Slatwall/Shelf/Assembly.pdf").is_file()
    assert "Assembly.pdf" in client.get(f"/groups/{G_SHELF}").text


# --- "Tidy name" for a single file (GRP-16, TDY-04, TDY-05) -------------------------------------------------

def test_tidy_name_in_the_row_of_an_own_file(web, library):
    """AC-GRP-27, GRP-16, TDY-04, TDY-05."""
    kit = make_kit(library, "x1.stl", "x1.gcode", preview_file="x1.stl", file_info=named({"x1.stl": "frame"}))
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
    kit = make_kit(library, "x1.stl", "Kit - Frame.stl", file_info=named({"x1.stl": "frame"}))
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
    make_kit(library, "x1.stl", file_info=named({"x1.stl": "frame"}))
    make_model(library, "Home/Kit/Clip", id=CLIP, files=("c1.stl",))

    def refuse(*_):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr("threedbutler.renaming._rename", refuse)
    answer = web.post(f"/groups/{KIT}/tidy-file", data={"name": "x1.stl", "new_name": "Kit - frame.stl"})
    assert answer.status_code == 500 and "x1.stl could not be renamed: Permission denied" in html.unescape(answer.text)


# --- into member folders: what is moved (GRP-32 to GRP-34) --------------------------------------------------

def test_plan_for_the_samples_group(samples):
    """GRP-32, GRP-33: one member; the link file goes along because only one member is created."""
    assert plan_member_folders(samples) == [("FilamentTester", ["Filament Samples.webloc", "FilamentTester.scad"])]


def test_samples_become_a_member(samples):
    """AC-GRP-22, AC-GRP-23 (GRP-32 to GRP-34)."""
    created = create_member_folders(samples)
    member = samples / "FilamentTester"
    assert created == [member]
    assert (member / "FilamentTester.scad").is_file()
    assert (member / "Filament Samples.webloc").is_file()
    assert not (samples / "FilamentTester.scad").exists()
    record = read_sidecar(member)
    assert record.title == "FilamentTester"
    assert record.source_urls == [URL]
    assert record.keywords == []  # Q-202: no "auto-adopted"
    assert record.file_info == {"FilamentTester.scad": {"part": "Generator"}}  # taken over
    assert read_group_record(samples).file_info == {}
    assert (samples / "Box" / "3dbutler.json").is_file()  # existing members untouched


def test_several_members_by_name(dummy):
    """AC-GRP-22 (GRP-32): grouped by name without extension; other files stay, link files too (GRP-33)."""
    assert plan_member_folders(dummy) == [("base", ["base.stl"]),
                                         ("droid7", ["droid7.3mf", "droid7.stl", "droid7.txt"])]
    create_member_folders(dummy)
    assert sorted(p.name for p in (dummy / "droid7").iterdir()) == [
        "3dbutler.json", "droid7.3mf", "droid7.stl", "droid7.txt"]
    assert (dummy / "notes.txt").is_file() and (dummy / "Droid.webloc").is_file()
    assert read_sidecar(dummy / "base").source_urls == []


def test_collision_with_existing_member(dummy, library):
    """AC-GRP-22 (GRP-32): an existing folder is never merged into."""
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Base", files=("old.stl",))
    before = snapshot(dummy / "Base")
    names = [name for name, _ in plan_member_folders(dummy)]
    assert names == ["base (2)", "droid7"]
    create_member_folders(dummy)
    assert snapshot(dummy / "Base") == before
    assert (dummy / "base (2)" / "base.stl").is_file()


def test_chosen_thumbnail_follows(dummy):
    """AC-GRP-22 (GRP-34)."""
    create_member_folders(dummy)
    assert read_group_record(dummy).preview_file == "droid7/droid7.3mf"


def test_group_without_own_files_stays_a_group(samples):
    """GRP-01, GRP-26."""
    (samples / "Filament Samples.webloc").unlink()
    create_member_folders(samples)
    assert (samples / GROUP_FILE).is_file()
    assert read_group_record(samples).id == G_SAMPLES


def test_nothing_to_do_without_own_model_files(library):
    group = make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    (group / "notes.txt").write_text("x", encoding="utf-8")
    make_model(library, "Home/Slatwall/Shelf/Cloud", files=("cloud.stl",))
    assert plan_member_folders(group) == []


def test_new_members_are_named_without_the_title_of_the_group(library):
    """AC-GRP-25, GRP-32: also in the preview, as it uses the same plan."""
    kit = make_kit(library, "Kit - frame.stl", "Kit - frame.txt", "Kit.stl", "Kit 2.stl", "Kitchen.stl")
    assert plan_member_folders(kit) == [
        ("frame", ["Kit - frame.stl", "Kit - frame.txt"]), ("Kit", ["Kit.stl"]), ("Kit 2", ["Kit 2.stl"]),
        ("Kitchen", ["Kitchen.stl"])]
    create_member_folders(kit)
    assert read_sidecar(kit / "frame").title == "frame"
    assert (kit / "frame" / "Kit - frame.stl").is_file()


def test_a_shortened_name_that_is_taken_gets_a_number(library):
    """GRP-32, LIB-05."""
    kit = make_kit(library, "Kit - frame.stl")
    make_model(library, "Home/Kit/Frame", files=("old.stl",))
    assert plan_member_folders(kit) == [("frame (2)", ["Kit - frame.stl"])]


# --- into member folders: completely or not at all (GRP-36) -------------------------------------------------

def test_a_failure_is_undone_and_reported(dummy, monkeypatch):
    """GRP-36 (Q-410)."""
    original = Path.rename

    def rename(self, target):
        if self.name == "droid7.stl":
            raise PermissionError(13, "Permission denied")
        return original(self, target)

    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(FixError) as error:
        create_member_folders(dummy)
    message = str(error.value)
    assert "droid7.stl could not be moved into droid7" in message and "Nothing was changed." in message
    assert (dummy / "base.stl").is_file() and not (dummy / "base").exists()
    assert (dummy / "droid7.stl").is_file()


def test_a_failed_move_is_undone(library, monkeypatch):
    """AC-GRP-26, GRP-36."""
    kit = make_kit(library, "a.stl", "b.3mf", "b.stl", preview_file="a.stl", file_info=named({"a.stl": "arm"}))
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
    kit = make_kit(library, "a.stl", "b.stl")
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
    kit = make_kit(library, "a.stl", "b.stl")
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


# --- into member folders: on the page (GRP-32, GRP-35) ------------------------------------------------------

def test_edit_page_offers_the_action(samples_client):
    """GRP-32, GRP-35: the preview names the members, their files and what stays (INE-17)."""
    assert f'href="/groups/{G_DUMMY}/member-folders"' in samples_client.get(f"/groups/{G_DUMMY}/edit").text
    page = html.unescape(samples_client.get(f"/groups/{G_DUMMY}/member-folders").text)
    assert "2 new members of the group “Droid7”, each in a folder of its own:" in page
    assert "<td>base</td><td>base.stl</td>" in page
    assert "<td>droid7</td><td>droid7.3mf, droid7.stl, droid7.txt</td>" in page
    assert "Staying with the group: Droid.webloc, notes.txt." in page


def test_preview_for_one_member(samples_client):
    page = html.unescape(samples_client.get(f"/groups/{G_SAMPLES}/member-folders").text)
    assert "1 new member of the group “Samples”, in a folder of its own:" in page
    assert "<td>FilamentTester</td><td>Filament Samples.webloc, FilamentTester.scad</td>" in page


def test_not_offered_without_own_model_files(samples_client):
    """AC-GRP-24 (GRP-32)."""
    page = samples_client.get(f"/groups/{G_SHELF}/edit").text
    assert "/member-folders" not in page


def test_run_from_the_edit_page(samples_client, samples):
    """AC-GRP-22 through the web: the group page then lists three members."""
    response = samples_client.post(f"/groups/{G_SAMPLES}/member-folders", follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/groups/{G_SAMPLES}"
    page = html.unescape(samples_client.get(f"/groups/{G_SAMPLES}").text)
    for title in ("Box", "FilamentTester", "Sample Tiles"):
        assert title in page
    assert "3 members" in html.unescape(samples_client.get("/").text)
    member = read_sidecar(samples / "FilamentTester")
    assert samples_client.get(f"/models/{member.id}").status_code == 200


def test_without_own_model_files_nothing_changes(samples_client, library):
    before = snapshot(library)
    response = samples_client.post(f"/groups/{G_SHELF}/member-folders", follow_redirects=False)
    assert response.status_code == 400
    assert snapshot(library) == before


def test_failure_is_reported_on_the_edit_page(samples_client, dummy, monkeypatch):
    """GRP-36 through the web."""
    original = Path.rename

    def rename(self, target):
        if self.name == "droid7.stl":
            raise PermissionError(13, "Permission denied")
        return original(self, target)

    monkeypatch.setattr(Path, "rename", rename)
    response = samples_client.post(f"/groups/{G_DUMMY}/member-folders")
    assert response.status_code == 500
    assert "droid7.stl could not be moved into droid7" in html.unescape(response.text)


def test_unknown_group(samples_client):
    assert samples_client.post("/groups/00000000-0000-4000-8000-000000000000/member-folders").status_code == 404
