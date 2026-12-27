""""What is this folder?" in "Add folder" (specs/areas/adding.md, CLN-14 to CLN-16, CLN-18)."""

import html
import json
import plistlib
import re
from html import unescape

import pytest
from conftest import (
    GROUP_FILE,
    SIDECAR,
    STL_BYTES,
    import_page,
    make_model,
    put,
    sidecar,
    snapshot,
)

from threedbutler.bulk_import import BulkJob, Progress, preview_bulk
from threedbutler.group_import import find_members, import_group
from threedbutler.groups import GROUP_RECORD_NAME, GroupRecord, write_group_record
from threedbutler.ignoring import ignore_files, ignore_folder, kept_separate
from threedbutler.library import Library, Reason, model_files, scan_library
from threedbutler.parts import part_names
from threedbutler.sidecar import read_sidecar

LABEL = "auto-adopted"
HINT = "can be split or combined later"
PAGE = "/models/import-folder"
NOT_READ = "all details, since the record cannot be read"


@pytest.fixture
def downloads(tmp_path):
    """A clear folder and three unclear ones, outside the library."""
    base = tmp_path / "Downloads"
    put(base, "Dragon/STL/d.stl", "Dragon/Supported/d.stl", "Box/box.3mf", "Box/Lid/lid.stl",
        "Bundle/cat.stl", "Bundle/dog.stl", "Bundle/readme.txt", "Lamp/lamp.stl", "Lamp/images/a.png")
    return base


def rows_by_name(preview):
    return {r.relative: r for r in preview.rows}


def files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                  if p.is_file() and not p.name.startswith("3dbutler"))


def run_answers(library, downloads, answers, selected=None, progress=None, **values):
    preview = preview_bulk(library, downloads, answers=answers, selected=selected, progress=progress, **values)
    job = BulkJob(library, [r for r in preview.rows if r.selected and r.imports], "auto-adopted", progress=progress)
    job.run()
    return job


def models(root):
    return sorted(p.parent.relative_to(root).as_posix() for p in root.rglob(SIDECAR))


@pytest.fixture
def outside(tmp_path):
    """The user's old collection, outside the library."""
    base = tmp_path / "3D Models"
    base.mkdir()
    return base


def droid7(base):
    """G-3: model files directly in the folder, and member folders."""
    group = put(base / "Toys & Gaming/Miniatures/Droid7", "droid7.3mf")
    put(group / "Core", "parts, frame.stl")
    put(group / "Fitted Torso", "frame-chest-a.stl")
    (group / "Fitted Torso" / "guide.pdf").write_bytes(b"%PDF")
    gym = put(group / "Gear Set", "gear setup.stl")
    (gym / "Printables.webloc").write_bytes(plistlib.dumps({"URL": "https://www.printables.com/model/2"}))
    return group


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def shelf(base, rel="Home/Slatwall/Shelf"):
    """G-1: only member folders."""
    group = base / rel
    for name in ("4mm Hooks Spacer", "5mm Hooks Spacer", "Cloud"):
        put(group / name, "80 x 80 x 30mm.stl")
    return group


def parts_of(directory):
    return {name: info.get("part_name") for name, info in read_sidecar(directory).file_info.items()}


def names_of(files):
    return [f.name for f in files]


@pytest.fixture
def lamp(tmp_path):
    folder = tmp_path / "source" / "Lamp"
    put(folder, "lamp.stl", "images/photo.jpg", "images/raw/photo.jpg", ".git/config", "docs/.DS_Store")
    return folder


def options(page, relative):
    """The answers offered in a row and the one selected."""
    field = re.search(rf'<select name="answer:{re.escape(relative)}".*?</select>', page, re.DOTALL)
    if not field:
        return None
    found = re.findall(r'<option value="(\w*)"( selected)?', field.group())
    return [value for value, _ in found], next((value for value, on in found if on), None)


def chosen(client, folder, **data):
    return client.post("/models/import-folder", data={
        "path": str(folder), "previewed": str(folder), "title": folder.name, "category": "Home", **data})


@pytest.fixture
def source(tmp_path):
    return tmp_path / "Downloads"


@pytest.fixture
def broken(source):
    """Box/ with a record that cannot be read, and the model Lid in it."""
    make_model(source, "Box", files=("box.stl",))
    make_model(source, "Box/Lid", files=("lid.stl",), creator_name="Jo Example",
               file_info={"lid.stl": {"part_name": "cap"}})
    (source / "Box/3dbutler.json").write_text("{x", encoding="utf-8")
    return source / "Box"


def everything(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def import_list(web, path, names, **data):
    return web.post("/models/bulk-import", data={"path": str(path), "selected": names, **data})


def result(web):
    """The page after the import, as plain text."""
    return html.unescape(import_page(web, end="<h2>Import "))  # finished or stopped


# --- the rows (CLN-10, CLN-14, CLN-16) ----------------------------------------------------------------------

def test_every_folder_is_a_row(library, downloads):
    """CLN-10: nothing is skipped; unclear folders are marked, with the preselection of CLN-04."""
    preview = preview_bulk(library, downloads)
    found = rows_by_name(preview)
    assert {name: (r.reason, r.answers, r.answer) for name, r in found.items()} == {
        "Box": (Reason.OWN_FILES, ["one", "several", "group", "ignore"], ""),
        "Bundle": (None, ["one", "several"], "one"),
        "Dragon": (Reason.KINDS, ["one", "several", "group", "ignore"], "one"),
        "Lamp": (None, ["one"], "one")}
    assert preview.skipped == []
    assert found["Bundle"].plans["several"].titles == ["cat", "dog"]
    assert found["Bundle"].plans["several"].left == ["readme.txt"]
    assert found["Box"].plans["several"].titles == ["box", "Lid"]
    assert found["Box"].files == 2


def test_preview_only_reads(library, downloads):
    make_model(downloads, "Set/STL")
    make_model(downloads, "Set/3MF")
    before = snapshot(downloads), snapshot(library)
    preview_bulk(library, downloads)
    assert (snapshot(downloads), snapshot(library)) == before


def test_loose_file_next_to_models_is_asked_about(library, downloads):
    """AC-FLD-03, CLN-10: in the library this stays a problem (ADD-50); an import would leave everything out."""
    make_model(downloads, "Minis/Orc")
    put(downloads, "Minis/dice.stl")
    row = rows_by_name(preview_bulk(library, downloads))["Minis"]
    assert row.reason is Reason.OWN_FILES and row.answer == ""


def test_models_and_groups_in_the_source(library, downloads):
    """Records in the source count for the test: a model with models in it, models named after kinds, a group."""
    make_model(downloads, "Outer")
    make_model(downloads, "Outer/Inner")
    make_model(downloads, "Set/STL")
    make_model(downloads, "Set/3MF")
    make_model(downloads, "Team/Ann")
    write_group_record(downloads / "Team", GroupRecord.new("Team"))
    found = rows_by_name(preview_bulk(library, downloads))
    assert found["Outer"].reason is Reason.INNER_MODEL and found["Set"].reason is Reason.MODELS
    assert found["Team"].reason is None and found["Team"].answers == ["group"]
    assert not {"Outer/Inner", "Set/STL", "Team/Ann"} & set(found)


def test_a_model_with_files_only_in_sub_folders(library, downloads):
    """As combining makes it (CLN-28)."""
    make_model(downloads, "Whole", files=())
    put(downloads, "Whole/STL/a.stl", "Whole/3MF/a.3mf")
    assert rows_by_name(preview_bulk(library, downloads))["Whole"].files == 2
    run_answers(library, downloads, {}, {"Whole"})
    assert files(library / "Whole") == ["3MF/a.3mf", "STL/a.stl"]


def test_an_unreadable_record_does_not_hide_a_folder(library, downloads):
    (downloads / "Lamp" / SIDECAR).write_text("{", encoding="utf-8")
    assert "Lamp" in rows_by_name(preview_bulk(library, downloads))
    run_answers(library, downloads, {}, {"Lamp"})
    assert files(library / "Lamp") == ["images/a.png", "lamp.stl"]


def test_ignored_is_not_imported(library, downloads):
    """AC-ADD-25 (CLN-16)."""
    ignore_folder(downloads / "Lamp")
    ignore_files(downloads / "Bundle", ["dog.stl"])
    preview = preview_bulk(library, downloads)
    assert sorted(preview.skipped) == [("Bundle/dog.stl", "ignored"), ("Lamp", "ignored")]
    assert "Lamp" not in rows_by_name(preview) and rows_by_name(preview)["Bundle"].answers == ["one"]
    run_answers(library, downloads, {}, {"Bundle"})
    assert files(library / "Bundle") == ["cat.stl", "readme.txt"]


# --- the answers (CLN-10, CLN-15) ---------------------------------------------------------------------------

def test_several_models_from_one_row(library, downloads):
    """CLN-10, CLN-15: each row is imported as answered, and what belongs to no model is named."""
    before = snapshot(downloads)
    job = run_answers(library, downloads, {"Dragon": "one", "Box": "one", "Bundle": "several"}, {"Dragon", "Box", "Bundle"})
    assert job.errors == [] and len(job.imported) == 4 and job.done == 3
    assert models(library) == ["Box", "Bundle/cat", "Bundle/dog", "Dragon"]
    assert files(library) == ["Box/Lid/lid.stl", "Box/box.3mf", "Bundle/cat/cat.stl", "Bundle/dog/dog.stl",
                              "Dragon/STL/d.stl", "Dragon/Supported/d.stl"]
    assert part_names(read_sidecar(library / "Dragon").file_info) == {"STL/d.stl": "STL", "Supported/d.stl": "Supported"}
    assert read_sidecar(library / "Dragon").keywords == ["auto-adopted"]
    assert ("Bundle/readme.txt", "belongs to none of the models") in job.skipped
    result = scan_library(library)
    assert result.questions == [] and result.problems == []
    assert snapshot(downloads) == before


def test_what_belongs_to_no_model_is_named(client, library, tmp_path):
    """AC-ADD-19: before and after the import."""
    put(tmp_path / "Downloads", "Set/a.stl", "Set/b.stl", "Set/notes.txt", "Set/Base/base.stl")
    page = client.get(PAGE, params={"path": str(tmp_path / "Downloads" / "Set")}).text
    assert "notes.txt" in page
    client.post("/models/bulk-import", data={"path": str(tmp_path / "Downloads"), "selected": ["Set"],
                                             "answer:Set": "several"})
    page = import_page(client)
    assert models(library) == ["Set/Base", "Set/a", "Set/b"]
    assert re.search(r"Set/notes\.txt.*belongs to none of the models", page, re.DOTALL)


def test_a_group(library, downloads):
    job = run_answers(library, downloads, {"Box": "group", "Dragon": "group"}, {"Box", "Dragon"})
    assert [(rel, count) for rel, _, count in job.imported_groups] == [("Box", 1), ("Dragon", 2)]
    assert (library / "Box" / GROUP_RECORD_NAME).is_file() and (library / "Box/box.3mf").is_file()
    assert models(library) == ["Box/Lid", "Dragon/STL", "Dragon/Supported"]
    assert scan_library(library).questions == []


def test_several_models_named_after_kinds_are_not_asked_about_again(library, downloads):
    """As "Several models" and "Keep them separate" in the library (CLN-03, CLN-12)."""
    run_answers(library, downloads, {"Dragon": "several"}, {"Dragon"})
    assert models(library) == ["Dragon/STL", "Dragon/Supported"]
    assert kept_separate(library / "Dragon") and scan_library(library).questions == []


def test_no_note_where_none_is_needed(library, downloads):
    run_answers(library, downloads, {"Box": "several", "Bundle": "several"}, {"Box", "Bundle"})
    assert models(library) == ["Box/Lid", "Box/box", "Bundle/cat", "Bundle/dog"]
    assert not list(library.rglob("3dbutler-ignore.json"))


def test_one_model_holds_the_models_inside(library, downloads):
    make_model(downloads, "Outer")
    make_model(downloads, "Outer/Inner/Deep")
    run_answers(library, downloads, {"Outer": "one"}, {"Outer"})
    assert models(library) == ["Outer"] and files(library) == ["Outer/Inner/Deep/model.stl", "Outer/model.stl"]
    assert [f.name for f in model_files(library / "Outer")] == ["model.stl", "Inner/Deep/model.stl"]


def test_unclear_sub_folders_come_back_after_several_models(library, downloads):
    """CLN-03: they are asked about if unclear."""
    put(downloads, "Minis/dice.stl", "Minis/Orc/o.stl", "Minis/Elf/STL/e.stl", "Minis/Elf/3MF/e.3mf")
    progress = Progress(downloads)
    plan = rows_by_name(preview_bulk(library, downloads))["Minis"].plans["several"]
    assert plan.titles == ["dice", "Orc"] and plan.later == ["Minis/Elf"]
    run_answers(library, downloads, {"Minis": "several"}, {"Minis"}, progress)
    assert models(library) == ["Minis/Orc", "Minis/dice"]
    found = rows_by_name(preview_bulk(library, downloads, progress=progress))
    assert "Minis" not in found and found["Minis/Elf"].reason is Reason.KINDS
    run_answers(library, downloads, {"Minis/Elf": "one"}, {"Minis/Elf"}, progress)
    assert models(library) == ["Minis/Elf", "Minis/Orc", "Minis/dice"]
    assert not [name for name in rows_by_name(preview_bulk(library, downloads, progress=progress)) if name.startswith("Minis")]


def test_a_failing_row_leaves_nothing_behind(library, downloads, unreadable):
    """ADD-45 for "Several models"; the row comes back with the reason (CLN-14)."""
    unreadable(downloads / "Bundle" / "dog.stl")
    progress = Progress(downloads)
    job = run_answers(library, downloads, {"Bundle": "several"}, {"Bundle", "Lamp"}, progress)
    assert models(library) == ["Lamp"] and not (library / "Bundle").exists()
    assert [rel for rel, _ in job.errors] == ["Bundle"]
    left = rows_by_name(preview_bulk(library, downloads, progress=progress))
    assert "Lamp" not in left and "Permission denied" in left["Bundle"].error


def test_category_for_all(library, downloads):
    run_answers(library, downloads, {"Bundle": "several", "Dragon": "several"}, {"Bundle", "Dragon"}, category="New / Today")
    assert models(library) == ["New/Today/STL", "New/Today/Supported", "New/Today/cat", "New/Today/dog"]


def test_as_one_group(library, downloads):
    """GRP-28: the listed folders become members; a member is one model (CLN-03)."""
    preview = preview_bulk(library, downloads, as_group=True)
    assert {r.relative: r.answers for r in preview.rows} == {
        "Box": ["one", "ignore"], "Bundle": ["one"], "Dragon": ["one", "ignore"], "Lamp": ["one"]}


# --- a folder as a group (CLN-10, CLN-26) -------------------------------------------------------------------

def test_which_sub_folders_become_members(outside):
    """The sub-folders with model files, with everything in them; the others are not imported."""
    group = droid7(outside)
    put(group / "Core/Variant", "v.stl")  # below a member: belongs to it (SUB-08)
    (group / "Docs").mkdir()
    (group / "Docs" / "notes.txt").write_text("x")
    members, skipped = find_members(group)
    assert [(m.name, m.files) for m in members] == [("Core", 2), ("Fitted Torso", 2), ("Gear Set", 2)]
    assert skipped == ["Docs"]


def test_import_group(library, outside):
    """CLN-10, CLN-26: the group with its members and its own files."""
    source = droid7(outside)
    before = snapshot(outside)
    group = import_group(library, source, "Droid7", "Toys & Gaming", "Miniatures", label=LABEL)
    assert group == library / "Toys & Gaming" / "Miniatures" / "Droid7"
    assert read_json(group / GROUP_FILE)["title"] == "Droid7"
    assert (group / "droid7.3mf").read_bytes() == STL_BYTES
    assert not (group / "3dbutler.json").exists()
    for name in ("Core", "Fitted Torso", "Gear Set"):
        member = read_json(group / name / "3dbutler.json")
        assert member["title"] == name and member["keywords"] == [LABEL]
    assert (group / "Fitted Torso" / "guide.pdf").exists()
    assert read_json(group / "Gear Set" / "3dbutler.json")["source_urls"] == ["https://www.printables.com/model/2"]
    assert snapshot(outside) == before
    lib = Library(library)
    assert [g.record.title for g in lib.groups] == ["Droid7"] and len(lib.groups[0].members) == 3
    assert lib.problems == []


def test_import_group_with_chosen_members(library, outside):
    """GRP-28: only the selected folders become members."""
    source = shelf(outside)
    group = import_group(library, source, "Shelf", "Home", "Slatwall", label=LABEL,
                         members=[m for m in find_members(source)[0] if m.name in ("Cloud", "4mm Hooks Spacer")])
    assert sorted(p.name for p in group.iterdir() if p.is_dir()) == ["4mm Hooks Spacer", "Cloud"]


def test_import_group_all_or_nothing(library, outside, unreadable):
    """ADD-45: nothing of the group remains, not even new category folders."""
    source = droid7(outside)
    locked = source / "Gear Set" / "gear setup.stl"
    unreadable(locked)
    with pytest.raises(OSError):
        import_group(library, source, "Droid7", "Toys & Gaming", "Miniatures", label=LABEL)
    assert list(library.iterdir()) == []


def test_group_name_collision(library, outside):
    """LIB-05: a collision suffix, as for models."""
    put(library / "Toys & Gaming/Miniatures/Droid7", "other.stl")
    group = import_group(library, droid7(outside), "Droid7", "Toys & Gaming", "Miniatures", label=LABEL)
    assert group.name != "Droid7" and group.name.startswith("Droid7")


def test_import_of_a_group(library, tmp_path):
    lamp = tmp_path / "Set"
    put(lamp, "all.3mf", "Core/core.stl", "Core/Large/core.stl", "Docs/a.txt")
    members, skipped = find_members(lamp)
    assert [m.files for m in members] == [2] and skipped == ["Docs"]
    target = import_group(library, lamp, "Set", None, None, label="x")
    assert names_of(model_files(target / "Core")) == ["core.stl", "Large/core.stl"]
    assert parts_of(target / "Core") == {"Large/core.stl": "Large"}


# --- piece by piece on the page (CLN-14, CLN-15) ------------------------------------------------------------

def test_the_list_page(client, downloads):
    """AC-ADD-21 (CLN-15): the hint stands once, above the list."""
    page = client.get("/models/import-folder", params={"path": str(downloads)}).text
    assert options(page, "Box") == (["", "one", "several", "group", "ignore"], "")
    assert options(page, "Dragon") == (["one", "several", "group", "ignore"], "one")
    assert options(page, "Bundle") == (["one", "several"], "one") and options(page, "Lamp") is None
    assert page.count("What is this folder?") == 2 and "cat, dog" in page
    assert page.count(HINT) == 1 and page.index(HINT) < page.index("<table")


def test_no_hint_without_a_choice(client, tmp_path):
    put(tmp_path / "new", "Clip/clip.stl")
    assert HINT not in client.get("/models/import-folder", params={"path": str(tmp_path / "new")}).text


def test_piece_by_piece(client, library, downloads):
    """AC-ADD-21 (CLN-14)."""
    data = {"path": str(downloads), "selected": ["Box", "Dragon", "Bundle"], "answer:Box": "", "answer:Dragon": "ignore",
            "answer:Bundle": "several"}
    client.post("/models/bulk-import", data=data)
    page = import_page(client)
    assert models(library) == ["Bundle/cat", "Bundle/dog"]
    assert "2 folders left" in page
    assert re.search(r'value="Box" checked', page) and re.search(r'value="Lamp"(?! checked)', page)
    assert 'name="answer:Dragon"' not in page and 'name="selected" value="Bundle"' not in page
    again = client.get("/models/import-folder", params={"path": str(downloads)}).text  # left and opened again
    assert "2 folders left" in again and "Show all folders again" in again
    client.post("/models/bulk-import", data={"path": str(downloads), "selected": ["Box", "Lamp"], "answer:Box": "group"})
    page = import_page(client)
    assert models(library) == ["Box/Lid", "Bundle/cat", "Bundle/dog", "Lamp"]
    assert "left" not in page.split("<h1>")[1] and "<select" not in page
    assert "4 folders found" in client.get("/models/import-folder", params={"path": str(downloads)}).text


def test_show_all_again_and_another_folder(client, downloads, tmp_path):
    client.post("/models/bulk-import", data={"path": str(downloads), "selected": ["Lamp"]})
    import_page(client)
    assert "3 folders left" in client.get("/models/import-folder", params={"path": str(downloads)}).text
    assert "4 folders found" in client.get("/models/import-folder", params={"path": str(downloads), "all": "1"}).text
    assert "4 folders found" in client.get("/models/import-folder", params={"path": str(downloads)}).text


def test_nothing_answered(client, library, downloads):
    page = client.post("/models/bulk-import", data={"path": str(downloads), "selected": ["Box"], "answer:Box": ""})
    assert page.status_code == 400 and "Please select at least one folder and say what it is." in page.text
    assert re.search(r'value="Lamp"(?! checked)', page.text) and files(library) == []


def test_only_do_not_import(client, library, downloads):
    page = client.post("/models/bulk-import", data={"path": str(downloads), "selected": ["Box"], "answer:Box": "ignore"})
    assert page.status_code == 200 and "3 folders left" in page.text and files(library) == []


def test_do_not_import_the_last_one(client, library, tmp_path):
    put(tmp_path / "new", "Box/box.3mf", "Box/Lid/lid.stl")
    page = client.post("/models/bulk-import", data={"path": str(tmp_path / "new"), "selected": ["Box"],
                                                 "answer:Box": "ignore"})
    assert page.url.path == "/" and "Nothing is left to import from new." in page.text and files(library) == []


def test_update_list_keeps_ticks_and_answers(client, library, downloads):
    page = client.post("/models/bulk-import", data={
        "path": str(downloads), "update": "1", "category": "New", "selected": ["Box", "Bundle"], "answer:Box": "group",
        "answer:Bundle": "several"}).text
    assert options(page, "Box")[1] == "group" and options(page, "Bundle")[1] == "several"
    assert re.search(r'value="Box" checked', page) and re.search(r'value="Lamp"(?! checked)', page)
    assert "<td>New</td>" in page and files(library) == []


def test_an_answer_that_is_not_offered(client, library, downloads):
    page = client.post("/models/bulk-import", data={"path": str(downloads), "selected": ["Lamp"], "answer:Lamp": "group"})
    assert page.status_code == 400 and files(library) == []


def test_names_are_escaped(client, tmp_path):
    put(tmp_path / "new", "R&D 'x'/box.3mf", "R&D 'x'/Lid #1/lid.stl")
    page = client.get("/models/import-folder", params={"path": str(tmp_path / "new")}).text
    assert "R&amp;D" in page and "R&D" not in page
    name = unescape(re.search(r'<select name="(answer:[^"]*)"', page).group(1))
    client.post("/models/bulk-import", data={"path": str(tmp_path / "new"), "selected": [name[7:]], name: "group"})
    assert "1 group was imported" in import_page(client)


# --- the chosen folder itself (CLN-18) ----------------------------------------------------------------------

def test_the_chosen_folder_is_asked_about(client, downloads):
    """AC-ADD-17 (CLN-18): the answers offered, and the one preselected (CLN-04)."""
    page = client.get("/models/import-folder", params={"path": str(downloads / "Box")}).text
    assert "What is this folder?" in page and "Group with" not in page
    assert re.findall(r'name="answer" value="(\w+)"( checked)?', page) == [("one", ""), ("several", ""), ("group", "")]
    assert page.count(HINT) == 1
    page = client.get("/models/import-folder", params={"path": str(downloads / "Dragon")}).text
    assert ("one", " checked") in re.findall(r'name="answer" value="(\w+)"( checked)?', page)


def test_a_clear_folder_is_not_asked_about(client, downloads):
    page = client.get("/models/import-folder", params={"path": str(downloads / "Lamp")}).text
    assert "What is this folder?" not in page and "Will be created" not in page  # DLG-33


def test_the_chosen_folder_needs_an_answer(client, library, downloads):
    page = chosen(client, downloads / "Box")
    assert page.status_code == 400 and "Please choose what the folder is." in page.text and files(library) == []


def test_the_chosen_folder_as_one_model(client, library, downloads):
    page = chosen(client, downloads / "Dragon", title="Big dragon", answer="one")
    assert page.url.path.startswith("/models/") and models(library) == ["Home/Big dragon"]
    assert files(library / "Home/Big dragon") == ["STL/d.stl", "Supported/d.stl"]
    assert read_sidecar(library / "Home/Big dragon").keywords == []  # as any single model (ADD-48)


def test_the_chosen_folder_as_a_group(client, library, downloads):
    chosen(client, downloads / "Box", answer="group")
    assert "1 group was imported: Box (1 member)" in import_page(client)
    assert models(library) == ["Home/Box/Lid"] and (library / "Home/Box" / GROUP_RECORD_NAME).is_file()


def test_the_chosen_folder_as_several_models(client, library, downloads):
    """Its title becomes the last level of the category; unclear sub-folders are asked about afterwards."""
    put(downloads, "Box/Feet/STL/f.stl", "Box/Feet/3MF/f.3mf")
    chosen(client, downloads / "Box", title="Boxes", answer="several")
    page = import_page(client)
    assert models(library) == ["Home/Boxes/Lid", "Home/Boxes/box"]
    assert "1 folder left" in page and options(page, "Feet") == (["one", "several", "group", "ignore"], "one")
    client.post("/models/bulk-import", data={"path": str(downloads / "Box"), "selected": ["Feet"], "answer:Feet": "one"})
    assert "left" not in import_page(client).split("<h1>")[1]
    assert models(library) == ["Home/Boxes/Feet", "Home/Boxes/Lid", "Home/Boxes/box"]
    assert "What is this folder?" in client.get("/models/import-folder", params={"path": str(downloads / "Box")}).text


def test_update_preview_keeps_the_answer(client, downloads):
    page = client.get("/models/import-folder", params={"path": str(downloads / "Box"), "previewed": str(downloads / "Box"),
                                                    "title": "Box", "category": "New", "answer": "group"}).text
    assert 'value="group" checked' in page and "New: New." in page


def test_the_chosen_folder_into_a_group(client, library, downloads):
    """DLG-23: only as one model."""
    make_model(library, "Set/A")
    group = GroupRecord.new("Set")
    write_group_record(library / "Set", group)
    client.post("/rescan")
    page = client.get("/models/import-folder", params={"path": str(downloads / "Box"), "group": group.id}).text
    assert re.findall(r'name="answer" value="(\w+)"', page) == ["one"]
    page = chosen(client, downloads / "Box", answer="group", group=group.id)
    assert page.status_code == 400 and "cannot be imported into a group" in unescape(page.text)
    chosen(client, downloads / "Box", answer="one", group=group.id)
    assert models(library) == ["Set/A", "Set/Box"]


def test_an_ignored_folder_is_explained(client, downloads):
    ignore_folder(downloads / "Lamp")
    page = client.get("/models/import-folder", params={"path": str(downloads / "Lamp")})
    assert "ignored" in page.text and "Import selected" not in page.text


def test_an_import_that_finishes_while_the_page_is_built(client, library):
    """The page must not say "finished" without the list of what is left, since it is not fetched again then."""
    class Job(BulkJob):
        asked = 0

        @property
        def finished(self):
            self.asked += 1
            return self.asked > 1

        @finished.setter
        def finished(self, value):
            pass

    client.app.state.butler.bulk_job = Job(library, [], "auto-adopted")
    page = client.get("/models/bulk-import/progress").text
    assert "Import finished" not in page and 'hx-trigger="every 1s"' in page


def test_group_preview_page(client, outside):
    """CLN-18: on the page, as an answer to "What is this folder?"."""
    source = droid7(outside)
    page = client.get("/models/import-folder", params={"path": str(source)}).text
    assert 'id="title"' in page and 'value="Droid7"' in page
    assert "What is this folder?" in page and "3 members: Core, Fitted Torso, Gear Set" in page


def test_group_import_from_the_page(client, library, outside):
    """CLN-18, ADD-28: runs as the list import does; the result names the group."""
    source = droid7(outside)
    response = client.post("/models/import-folder", data={
        "path": str(source), "previewed": str(source), "title": "Droid7",
        "category": "Toys & Gaming / Miniatures", "answer": "group"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/models/bulk-import/progress"
    page = import_page(client)
    assert "1 group was imported: Droid7 (3 members)" in page
    assert (library / "Toys & Gaming" / "Miniatures" / "Droid7" / GROUP_FILE).exists()
    lib = client.app.state.butler.library()
    assert [g.record.title for g in lib.groups] == ["Droid7"]  # in the index without a rescan
    assert len(lib.groups[0].members) == 3 and len(lib.models) == 3


# --- a model in a model whose own record cannot be read (CLN-25) --------------------------------------------

def test_the_list_asks_about_a_model_with_an_unreadable_record(web, source, broken):
    """AC-FLD-11."""
    put(source, "Pot/pot.stl")
    page = html.unescape(web.get(PAGE, params={"path": str(source)}).text)
    assert "What is this folder?" in page and "A model with other models in it" in page
    assert f"Not taken over: {NOT_READ}" in page and "it could not be read" not in page


@pytest.mark.parametrize(("answer", "models"), [("one", ["Box"]), ("several", ["Box/Lid", "Box/box"]),
                                                ("group", ["Box/Lid"])])
def test_a_model_with_an_unreadable_record_is_imported_as_answered(web, library, source, broken, answer, models):
    """AC-FLD-11: Lid keeps what the answer lets it keep."""
    put(source, "Pot/pot.stl")
    before = everything(source)
    import_list(web, source, ["Box"], **{"answer:Box": answer})
    assert NOT_READ in result(web)
    assert sorted(p.parent.relative_to(library).as_posix() for p in library.rglob("3dbutler.json")) == models
    if answer == "one":
        assert sidecar(library / "Box")["file_info"]["Lid/lid.stl"]["part_name"] == "cap"
    else:
        assert sidecar(library / "Box/Lid")["creator_name"] == "Jo Example"
    assert everything(source) == before


def test_a_chosen_folder_with_an_unreadable_record_is_asked_about(web, library, broken):
    """AC-FLD-11: chosen by itself, too."""
    page = html.unescape(web.get(PAGE, params={"path": str(broken)}).text)
    assert "It is a model and contains other models: Lid." in page and NOT_READ in page
    assert "Its 3D Butler details are taken over" not in page
    web.post(PAGE, data={"path": str(broken), "previewed": str(broken), "title": "Box", "category": "", "answer": "one"})
    assert sidecar(library / "Box")["title"] == "Box"
