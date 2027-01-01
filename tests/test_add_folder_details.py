"""Details that an imported folder brings along (specs/areas/adding.md, CLN-17, CLN-23, CLN-24)."""

import html
import json
import re

import pytest
from conftest import (
    NEEDS_RESERVED_CHARACTERS,
    SIDECAR,
    import_page,
    make_group,
    make_model,
    put,
    sidecar,
    snapshot,
    tree,
)

from threedbutler.bulk_import import BulkJob, preview_bulk
from threedbutler.folder_import import import_folder, preview_folder
from threedbutler.groups import (
    GROUP_RECORD_NAME,
    GroupRecord,
    read_group_record,
    write_group_record,
)
from threedbutler.sidecar import read_sidecar

LABEL = "auto-adopted"
DETAILS = {"description": "Fits all lamps", "creator_name": "Ann", "license": "CC0", "keywords": ["light", "Desk"],
           "source_urls": ["https://example.org/lamp"], "my_field": 7}
PAGE = "/models/import-folder"
LINK = b"[InternetShortcut]\nURL=https://example.org/set\n"


@pytest.fixture
def old_library(tmp_path):
    base = tmp_path / "Old library"
    make_model(base, "Lamp", title="Desk lamp", files=("lamp.stl", "shade.stl"), preview_file="shade.stl",
               file_info={"shade.stl": {"part_name": "Shade"}}, **DETAILS)
    return base


def row_of(library, old_library, name, **values):
    return next(r for r in preview_bulk(library, old_library, **values).rows if r.relative == name)


def run(library, old_library, name, answer="one", spelling=None):
    job = BulkJob(library, [row_of(library, old_library, name, answers={name: answer})], LABEL, spelling=spelling or {})
    job.run()
    assert job.errors == []
    return job


@pytest.fixture
def source(tmp_path):
    return tmp_path / "Downloads"


def result(web):
    """The page after the import, as plain text."""
    return html.unescape(import_page(web, end="<h2>Import "))  # finished or stopped


def import_list(web, path, names, **data):
    return web.post("/models/bulk-import", data={"path": str(path), "selected": names, **data})


def everything(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def former_library(root):
    """A library with everything 3D Butler writes: models, a group with a member, an ignored file and folder."""
    make_model(root, "Home/Hook", title="Wall hook", files=("hook.stl", "old.stl"), keywords=["gift"])
    (root / "Home/Hook/3dbutler-ignore.json").write_text(
        json.dumps({"schema_version": 1, "files": ["old.stl"]}), encoding="utf-8")
    make_model(root, "Home/Shelf/Board", title="Long board", creator_name="Jo Example")
    make_group(root, "Home/Shelf", "9a1e0c6e-0000-4000-8000-000000000c01", title="Shelf system")
    put(root, "Junk/junk.stl")
    (root / "Junk/3dbutler-ignore.json").write_text(json.dumps({"schema_version": 1, "folder": True}), encoding="utf-8")


# --- one folder with a record (CLN-17) ----------------------------------------------------------------------

def test_a_record_is_taken_over(library, old_library):
    """AC-ADD-26 (CLN-17)."""
    before = snapshot(old_library)
    job = run(library, old_library, "Lamp")
    old, new = read_sidecar(old_library / "Lamp"), read_sidecar(library / "Desk lamp")
    assert new.id != old.id and new.created_at > old.created_at and new.updated_at == new.created_at
    for name in ("title", "description", "creator_name", "license", "keywords", "source_urls", "preview_file",
                 "file_info", "extra"):
        assert getattr(new, name) == getattr(old, name), name
    assert job.with_details == 1 and job.not_taken_over == []
    assert snapshot(old_library) == before


def test_an_unreadable_record_is_reported(library, old_library):
    """AC-ADD-27 (CLN-24)."""
    (old_library / "Lamp" / SIDECAR).write_text("{", encoding="utf-8")
    job = run(library, old_library, "Lamp")
    assert read_sidecar(library / "Lamp").keywords == [LABEL] and job.with_details == 0
    assert job.not_taken_over == [("Lamp", "all details, since the record cannot be read")]


def test_values_of_a_wrong_kind_are_left_out(library, old_library):
    """A record made or changed by hand."""
    path = old_library / "Lamp" / SIDECAR
    path.write_text(json.dumps(json.loads(path.read_text()) | {
        "description": 5, "keywords": "light", "source_urls": ["javascript:alert(1)", 3, "https://example.org/b"],
        "creator_name": ["Ann"], "file_info": {"lamp.stl": "odd", "shade.stl": {"part_name": "Shade"}},
        "preview_file": 1}), encoding="utf-8")
    run(library, old_library, "Lamp")
    new = read_sidecar(library / "Desk lamp")
    assert (new.description, new.keywords, new.creator_name, new.preview_file) == ("", [], None, None)
    assert new.source_urls == ["https://example.org/b"] and new.file_info == {"shade.stl": {"part_name": "Shade"}}


def test_links_deleted_by_the_user_do_not_return(library, old_library):
    """The link files were read when the model was made; the record is what counts now."""
    (old_library / "Lamp" / "Link.url").write_text("[InternetShortcut]\nURL=https://example.org/old\n", encoding="utf-8")
    run(library, old_library, "Lamp")
    assert read_sidecar(library / "Desk lamp").source_urls == ["https://example.org/lamp"]


def test_keywords_take_the_spelling_of_the_library(library, old_library):
    """AC-KEY-17, KEY-04a."""
    run(library, old_library, "Lamp", spelling={"desk": "desk"})
    assert read_sidecar(library / "Desk lamp").keywords == ["light", "desk"]


@NEEDS_RESERVED_CHARACTERS
def test_part_name_and_thumbnail_follow_a_changed_file_name(library, old_library):
    """LIB-05."""
    make_model(old_library, "Odd", files=("a:b.stl",), preview_file="a:b.stl", file_info={"a:b.stl": {"part_name": "Foot"}})
    run(library, old_library, "Odd")
    new = read_sidecar(library / "Odd")
    assert new.preview_file == "a-b.stl" and new.file_info == {"a-b.stl": {"part_name": "Foot"}}


def test_models_without_a_record_are_labelled_as_before(library, old_library):
    put(old_library, "Clip/clip.stl")
    job = run(library, old_library, "Clip")
    assert read_sidecar(library / "Clip").keywords == [LABEL] and job.with_details == 0
    assert job.not_taken_over == []


# --- the answers (CLN-23) -----------------------------------------------------------------------------------

def test_one_model_from_several(library, old_library):
    """CLN-12, Q-350: joined; what differs is left out and named."""
    make_model(old_library, "Dragon/STL", files=("d.stl",), creator_name="Ann", license="CC0", keywords=["red"],
               file_info={"d.stl": {"part_name": "Body"}})
    make_model(old_library, "Dragon/3MF", files=("d.3mf",), creator_name="Bob", keywords=["big"], description="Huge",
               preview_file="d.3mf")
    job = run(library, old_library, "Dragon")
    new = read_sidecar(library / "Dragon")
    assert (new.creator_name, new.license, new.description) == (None, "CC0", "Huge")
    assert sorted(new.keywords) == ["big", "red"] and new.preview_file == "3MF/d.3mf"
    assert new.file_info == {"STL/d.stl": {"part_name": "Body"}, "3MF/d.3mf": {"part_name": "3MF"}}
    assert job.not_taken_over == [("Dragon", "the creator, which differs between the models")]


def test_one_model_with_a_model_inside(library, old_library):
    """CLN-07: the inner model's part names stay, its other details do not."""
    make_model(old_library, "Lamp/Foot", title="Lamp foot", files=("foot.stl",), creator_name="Bob",
               file_info={"foot.stl": {"part_name": "Base"}})
    job = run(library, old_library, "Lamp")
    new = read_sidecar(library / "Desk lamp")
    assert new.creator_name == "Ann"
    assert new.file_info == {"shade.stl": {"part_name": "Shade"}, "Foot/foot.stl": {"part_name": "Base"}}
    assert job.not_taken_over == [("Lamp", "the details of Lamp foot")]


def test_several_models_get_the_details_of_the_folder(library, old_library):
    """SPL-07; a sub-folder keeps its own."""
    make_model(old_library, "Lamp/Foot", title="Lamp foot", files=("foot.stl",), creator_name="Bob")
    job = run(library, old_library, "Lamp", "several")
    lamp, shade, foot = (read_sidecar(library / "Lamp" / name) for name in ("lamp", "shade", "Lamp foot"))
    assert (lamp.title, lamp.creator_name, lamp.preview_file, lamp.file_info) == ("lamp", "Ann", None, {})
    assert (shade.creator_name, shade.preview_file, shade.file_info) == (
        "Ann", "shade.stl", {"shade.stl": {"part_name": "Shade"}})
    assert foot.creator_name == "Bob" and job.with_details == 3 and LABEL not in foot.keywords


def test_the_only_model_of_the_folder_keeps_its_title(library, old_library):
    make_model(old_library, "Set", title="My set", files=("s1.stl",))
    make_model(old_library, "Set/Inner")
    run(library, old_library, "Set", "several")
    assert read_sidecar(library / "Set/My set").title == "My set"


def test_a_group_from_a_model(library, old_library):
    """As in the library: the group takes what it can hold."""
    make_model(old_library, "Lamp/Foot", title="Lamp foot", files=("foot.stl",), creator_name="Bob")
    job = run(library, old_library, "Lamp", "group")
    group = read_group_record(library / "Desk lamp")
    assert (group.title, group.description, group.preview_file) == ("Desk lamp", "Fits all lamps", "shade.stl")
    assert group.file_info == {"shade.stl": {"part_name": "Shade"}}
    assert read_sidecar(library / "Desk lamp/Lamp foot").creator_name == "Bob"
    assert job.not_taken_over == [("Lamp", "keywords, creator, license and source links, which a group does not have")]


def test_a_recorded_group(library, old_library):
    make_model(old_library, "Team/Ann", title="Ann: the model", files=("a.stl",), creator_name="Bob")
    put(old_library, "Team/New/n.stl", "Team/plate.stl")
    old = GroupRecord.new("The team")
    old.description, old.preview_file = "All of them", "Ann/a.stl"
    old.file_info = {"plate.stl": {"part_name": "Plate"}}
    write_group_record(old_library / "Team", old)
    job = run(library, old_library, "Team", "group")
    group = read_group_record(library / "The team")
    assert group.id != old.id and group.created_at >= old.created_at
    assert (group.description, group.preview_file, group.file_info) == (
        "All of them", "Ann- the model/a.stl", {"plate.stl": {"part_name": "Plate"}})
    assert read_sidecar(library / "The team/Ann- the model").creator_name == "Bob"
    assert read_sidecar(library / "The team/New").keywords == [LABEL]
    assert job.member_details == 1 and job.not_taken_over == []


def test_an_unreadable_group_record(library, old_library):
    make_model(old_library, "Team/Ann")
    (old_library / "Team" / GROUP_RECORD_NAME).write_text("{", encoding="utf-8")
    job = run(library, old_library, "Team", "group")
    assert read_group_record(library / "Team").title == "Team"
    assert job.not_taken_over == [("Team", "all details, since the record cannot be read")]


def test_the_list_as_one_group(library, old_library):
    """GRP-28: the members keep their details."""
    put(old_library, "Clip/clip.stl")
    group = preview_bulk(library, old_library, as_group=True, title="Old library", category="").as_group
    job = BulkJob(library, [group], LABEL)
    job.run()
    assert read_sidecar(library / "Old library/Desk lamp").creator_name == "Ann" and job.member_details == 1
    assert read_sidecar(library / "Old library/Clip").keywords == [LABEL]


# --- one chosen folder and the pages (CLN-24) ---------------------------------------------------------------

def test_one_chosen_folder(library, old_library):
    preview = preview_folder(library, old_library / "Lamp")
    assert preview.title == "Desk lamp" and preview.target.name == "Desk lamp"
    new = read_sidecar(import_folder(library, old_library / "Lamp", "My lamp", "Home"))
    assert (new.title, new.creator_name, new.keywords) == ("My lamp", "Ann", ["light", "Desk"])


def test_the_page_of_one_chosen_folder(client, library, old_library):
    make_model(library, "Old", keywords=["desk"])
    page = client.get("/models/import-folder", params={"path": str(old_library / "Lamp")}).text
    assert 'value="Desk lamp"' in page and "Its 3D Butler details are taken over" in page
    client.post("/models/import-folder", data={"path": str(old_library / "Lamp"), "previewed": str(old_library / "Lamp"),
                                            "title": "Desk lamp", "category": "Home"})
    assert read_sidecar(library / "Home/Desk lamp").keywords == ["light", "desk"]
    (old_library / "Lamp" / SIDECAR).write_text("{", encoding="utf-8")
    page = client.get("/models/import-folder", params={"path": str(old_library / "Lamp")}).text
    assert "Not taken over: all details, since the record cannot be read." in page


def test_the_page_of_an_unclear_chosen_folder(client, library, old_library):
    make_model(old_library, "Lamp/Foot", title="Lamp foot")
    page = client.get("/models/import-folder", params={"path": str(old_library / "Lamp")}).text
    assert 'value="Desk lamp"' in page and "Not taken over: the details of Lamp foot" in page
    client.post("/models/import-folder", data={"path": str(old_library / "Lamp"), "previewed": str(old_library / "Lamp"),
                                            "title": "Lamp 2", "category": "", "answer": "one"})
    assert read_sidecar(library / "Lamp 2").creator_name == "Ann"


def test_the_list_and_the_result(client, library, old_library):
    """Q-351: the list says which folders bring their details along."""
    put(old_library, "Clip/clip.stl")
    make_model(old_library, "Dragon/STL", creator_name="Ann <b>")
    make_model(old_library, "Dragon/3MF", creator_name="Bob")
    page = client.get("/models/import-folder", params={"path": str(old_library)}).text
    assert page.count("Brings 3D Butler details along") == 2
    assert "Not taken over: the creator, which differs between the models" in page
    client.post("/models/bulk-import", data={"path": str(old_library), "selected": ["Lamp", "Clip", "Dragon"]})
    page = re.sub(r"\s+", " ", import_page(client))
    assert "3 models were imported: 2 with their details, 1 labelled “auto-adopted”." in page.replace(
        "&ldquo;", "“").replace("&rdquo;", "”")
    assert "<code>Dragon</code>: the creator, which differs between the models" in page


def test_the_result_when_all_have_details(client, old_library):
    client.post("/models/bulk-import", data={"path": str(old_library), "selected": ["Lamp"]})
    page = import_page(client)
    assert "1 model was imported with its details." in page and "auto-adopted" not in page.split("<h1>")[1]


def test_the_list_names_groups_and_notes_without_any_choice(client, tmp_path):
    """Also when no row has a choice, the list says what each becomes and what is not taken over."""
    old_library = tmp_path / "Other library"
    make_model(old_library, "Team/a", title="Ann")
    make_model(old_library, "Team/b", title="Bob")
    write_group_record(old_library / "Team", GroupRecord.new("Team"))
    (old_library / "Broken").mkdir()
    put(old_library, "Broken/b.stl")
    (old_library / "Broken" / SIDECAR).write_text("{", encoding="utf-8")
    page = client.get("/models/import-folder", params={"path": str(old_library)}).text
    assert "<select" not in page.split("<h1>")[1] and "can be split or combined later" not in page
    assert "A group of related models" in page and "Members: Ann, Bob" in page
    assert "Not taken over: all details, since the record cannot be read" in page


# --- what each of several models takes over (ADD-06, CLN-15, CLN-17) ----------------------------------------

def test_several_models_get_the_source_links(web, library, source):
    """AC-ADD-35."""
    put(source, "Set/a.stl", "Set/b.stl", "Set/Base/base.stl")
    put(source, "Set/page.url", content=LINK)
    web.post(PAGE, data={"path": str(source / "Set"), "previewed": str(source / "Set"), "title": "Set",
                         "category": "", "answer": "several"})
    result(web)
    links = {name: sidecar(library / "Set" / name).get("source_urls", []) for name in ("a", "b", "Base")}
    assert links == {"a": ["https://example.org/set"], "b": ["https://example.org/set"], "Base": []}


def test_sub_folders_get_the_details_of_the_record_too(web, library, source):
    """AC-FLD-07, CLN-15 (Q-436)."""
    make_model(source, "All/Set", files=("a.stl", "b.stl"), creator_name="Jo Example", preview_file="Base/base.stl",
               file_info={"Base/base.stl": {"part_name": "foot"}})
    put(source, "All/Set/Base/base.stl", "All/Set/Box/box.stl", "All/Set/Box/Lid/lid.stl", "All/Pot/pot.stl")
    import_list(web, source / "All", ["Set"], **{"answer:Set": "several"})
    page = result(web)
    assert "Set/Box" in page  # unclear: asked about afterwards, as in CLN-15
    base = sidecar(library / "Set" / "Base")
    assert base["creator_name"] == "Jo Example" and base["title"] == "Base" and base["preview_file"] == "base.stl"
    assert base["file_info"]["base.stl"]["part_name"] == "foot" and "auto-adopted" not in base["keywords"]


def test_a_record_decides_about_the_source_links(web, library, source):
    """CLN-17: also when the folder becomes several models."""
    make_model(source, "All/Set", files=("a.stl", "b.stl"), source_urls=["https://example.org/record"])
    put(source, "All/Set/page.url", content=LINK)
    put(source, "All/Pot/pot.stl")
    import_list(web, source / "All", ["Set"], **{"answer:Set": "several"})
    result(web)
    assert sidecar(library / "Set" / "a")["source_urls"] == ["https://example.org/record"]


# --- a whole library (CLN-17) -------------------------------------------------------------------------------

def test_a_former_library_is_imported_with_its_details(web, library, source):
    """CLN-17: with "Add folder", the records of the source are read and taken over."""
    former_library(source)
    before = tree(source)
    page = web.get(PAGE, params={"path": str(source)}).text
    import_list(web, source, re.findall(r'name="selected" value="([^"]+)"', page))
    result(web)
    hook = next(p.parent for p in library.rglob("3dbutler.json") if sidecar(p.parent)["title"] == "Wall hook")
    board = next(p.parent for p in library.rglob("3dbutler.json") if sidecar(p.parent)["title"] == "Long board")
    assert sidecar(hook)["keywords"] == ["gift"] and sidecar(board)["creator_name"] == "Jo Example"
    assert json.loads((board.parent / "3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Shelf system"
    assert "old.stl" not in everything(hook) and not list(library.rglob("junk.stl"))
    assert tree(source) == before
