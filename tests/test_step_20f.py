"""Step 20f: taking over details when importing (SPEC-050 CLN-17, AC-14, AC-15; Q-348 to Q-351)."""

import json
import re
import time

import pytest
from conftest import NEEDS_RESERVED_CHARACTERS, SIDECAR, STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.bulk_import import BulkJob, preview_bulk
from threedbutler.folder_import import import_folder, preview_folder
from threedbutler.groups import (
    GROUP_RECORD_NAME,
    GroupRecord,
    read_group_record,
    write_group_record,
)
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

LABEL = "auto-adopted"
DETAILS = {"description": "Fits all lamps", "creator_name": "Ann", "license": "CC0", "keywords": ["light", "Desk"],
           "source_urls": ["https://example.org/lamp"], "my_field": 7}


def put(root, *names):
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(STL_BYTES)


@pytest.fixture
def source(tmp_path):
    base = tmp_path / "Old library"
    make_model(base, "Lamp", title="Desk lamp", files=("lamp.stl", "shade.stl"), preview_file="shade.stl",
               file_info={"shade.stl": {"part_name": "Shade"}}, **DETAILS)
    return base


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url="http://127.0.0.1:8765")


def row_of(library, source, name, **values):
    return next(r for r in preview_bulk(library, source, **values).rows if r.relative == name)


def run(library, source, name, answer="one", spelling=None):
    job = BulkJob(library, [row_of(library, source, name, answers={name: answer})], LABEL, spelling=spelling or {})
    job.run()
    assert job.errors == []
    return job


def finished(web):
    for _ in range(300):
        page = web.get("/models/bulk-import/progress").text
        if "Import finished" in page:
            return page
        time.sleep(0.02)
    raise AssertionError("import did not finish")


# --- one folder with a record -----------------------------------------------------------------------------

def test_ac_14(library, source):
    before = snapshot(source)
    job = run(library, source, "Lamp")
    old, new = read_sidecar(source / "Lamp"), read_sidecar(library / "Desk lamp")
    assert new.id != old.id and new.created_at > old.created_at and new.updated_at == new.created_at
    for name in ("title", "description", "creator_name", "license", "keywords", "source_urls", "preview_file",
                 "file_info", "extra"):
        assert getattr(new, name) == getattr(old, name), name
    assert job.with_details == 1 and job.not_taken_over == []
    assert snapshot(source) == before


def test_ac_15(library, source):
    (source / "Lamp" / SIDECAR).write_text("{", encoding="utf-8")
    job = run(library, source, "Lamp")
    assert read_sidecar(library / "Lamp").keywords == [LABEL] and job.with_details == 0
    assert job.not_taken_over == [("Lamp", "all details, since the record cannot be read")]


def test_values_of_a_wrong_kind_are_left_out(library, source):
    """A record made or changed by hand."""
    path = source / "Lamp" / SIDECAR
    path.write_text(json.dumps(json.loads(path.read_text()) | {
        "description": 5, "keywords": "light", "source_urls": ["javascript:alert(1)", 3, "https://example.org/b"],
        "creator_name": ["Ann"], "file_info": {"lamp.stl": "odd", "shade.stl": {"part_name": "Shade"}},
        "preview_file": 1}), encoding="utf-8")
    run(library, source, "Lamp")
    new = read_sidecar(library / "Desk lamp")
    assert (new.description, new.keywords, new.creator_name, new.preview_file) == ("", [], None, None)
    assert new.source_urls == ["https://example.org/b"] and new.file_info == {"shade.stl": {"part_name": "Shade"}}


def test_links_deleted_by_the_user_do_not_return(library, source):
    """The link files were read when the model was made; the record is what counts now."""
    (source / "Lamp" / "Link.url").write_text("[InternetShortcut]\nURL=https://example.org/old\n", encoding="utf-8")
    run(library, source, "Lamp")
    assert read_sidecar(library / "Desk lamp").source_urls == ["https://example.org/lamp"]


def test_keywords_take_the_spelling_of_the_library(library, source):
    """KEY-04a."""
    run(library, source, "Lamp", spelling={"desk": "desk"})
    assert read_sidecar(library / "Desk lamp").keywords == ["light", "desk"]


@NEEDS_RESERVED_CHARACTERS
def test_part_name_and_thumbnail_follow_a_changed_file_name(library, source):
    """LIB-05."""
    make_model(source, "Odd", files=("a:b.stl",), preview_file="a:b.stl", file_info={"a:b.stl": {"part_name": "Foot"}})
    run(library, source, "Odd")
    new = read_sidecar(library / "Odd")
    assert new.preview_file == "a-b.stl" and new.file_info == {"a-b.stl": {"part_name": "Foot"}}


def test_models_without_a_record_are_labelled_as_before(library, source):
    put(source, "Clip/clip.stl")
    job = run(library, source, "Clip")
    assert read_sidecar(library / "Clip").keywords == [LABEL] and job.with_details == 0
    assert job.not_taken_over == []


# --- the answers ----------------------------------------------------------------------------------------------

def test_one_model_from_several(library, source):
    """CLN-12, Q-350: joined; what differs is left out and named."""
    make_model(source, "Dragon/STL", files=("d.stl",), creator_name="Ann", license="CC0", keywords=["red"],
               file_info={"d.stl": {"part_name": "Body"}})
    make_model(source, "Dragon/3MF", files=("d.3mf",), creator_name="Bob", keywords=["big"], description="Huge",
               preview_file="d.3mf")
    job = run(library, source, "Dragon")
    new = read_sidecar(library / "Dragon")
    assert (new.creator_name, new.license, new.description) == (None, "CC0", "Huge")
    assert sorted(new.keywords) == ["big", "red"] and new.preview_file == "3MF/d.3mf"
    assert new.file_info == {"STL/d.stl": {"part_name": "Body"}, "3MF/d.3mf": {"part_name": "3MF"}}
    assert job.not_taken_over == [("Dragon", "the creator, which differs between the models")]


def test_one_model_with_a_model_inside(library, source):
    """CLN-07: the inner model's part names stay, its other details do not."""
    make_model(source, "Lamp/Foot", title="Lamp foot", files=("foot.stl",), creator_name="Bob",
               file_info={"foot.stl": {"part_name": "Base"}})
    job = run(library, source, "Lamp")
    new = read_sidecar(library / "Desk lamp")
    assert new.creator_name == "Ann"
    assert new.file_info == {"shade.stl": {"part_name": "Shade"}, "Foot/foot.stl": {"part_name": "Base"}}
    assert job.not_taken_over == [("Lamp", "the details of Lamp foot")]


def test_several_models_get_the_details_of_the_folder(library, source):
    """SPL-07; a sub-folder keeps its own."""
    make_model(source, "Lamp/Foot", title="Lamp foot", files=("foot.stl",), creator_name="Bob")
    job = run(library, source, "Lamp", "several")
    lamp, shade, foot = (read_sidecar(library / "Lamp" / name) for name in ("lamp", "shade", "Lamp foot"))
    assert (lamp.title, lamp.creator_name, lamp.preview_file, lamp.file_info) == ("lamp", "Ann", None, {})
    assert (shade.creator_name, shade.preview_file, shade.file_info) == (
        "Ann", "shade.stl", {"shade.stl": {"part_name": "Shade"}})
    assert foot.creator_name == "Bob" and job.with_details == 3 and LABEL not in foot.keywords


def test_the_only_model_of_the_folder_keeps_its_title(library, source):
    make_model(source, "Set", title="My set", files=("s1.stl",))
    make_model(source, "Set/Inner")
    run(library, source, "Set", "several")
    assert read_sidecar(library / "Set/My set").title == "My set"


def test_a_group_from_a_model(library, source):
    """As in the library: the group takes what it can hold."""
    make_model(source, "Lamp/Foot", title="Lamp foot", files=("foot.stl",), creator_name="Bob")
    job = run(library, source, "Lamp", "group")
    group = read_group_record(library / "Desk lamp")
    assert (group.title, group.description, group.preview_file) == ("Desk lamp", "Fits all lamps", "shade.stl")
    assert group.file_info == {"shade.stl": {"part_name": "Shade"}}
    assert read_sidecar(library / "Desk lamp/Lamp foot").creator_name == "Bob"
    assert job.not_taken_over == [("Lamp", "keywords, creator, license and source links, which a group does not have")]


def test_a_recorded_group(library, source):
    make_model(source, "Team/Ann", title="Ann: the model", files=("a.stl",), creator_name="Bob")
    put(source, "Team/New/n.stl", "Team/plate.stl")
    old = GroupRecord.new("The team")
    old.description, old.preview_file = "All of them", "Ann/a.stl"
    old.file_info = {"plate.stl": {"part_name": "Plate"}}
    write_group_record(source / "Team", old)
    job = run(library, source, "Team", "group")
    group = read_group_record(library / "The team")
    assert group.id != old.id and group.created_at >= old.created_at
    assert (group.description, group.preview_file, group.file_info) == (
        "All of them", "Ann- the model/a.stl", {"plate.stl": {"part_name": "Plate"}})
    assert read_sidecar(library / "The team/Ann- the model").creator_name == "Bob"
    assert read_sidecar(library / "The team/New").keywords == [LABEL]
    assert job.member_details == 1 and job.not_taken_over == []


def test_an_unreadable_group_record(library, source):
    make_model(source, "Team/Ann")
    (source / "Team" / GROUP_RECORD_NAME).write_text("{", encoding="utf-8")
    job = run(library, source, "Team", "group")
    assert read_group_record(library / "Team").title == "Team"
    assert job.not_taken_over == [("Team", "all details, since the record cannot be read")]


def test_the_list_as_one_group(library, source):
    """GRP-28: the members keep their details."""
    put(source, "Clip/clip.stl")
    group = preview_bulk(library, source, as_group=True, title="Old library", category="").as_group
    job = BulkJob(library, [group], LABEL)
    job.run()
    assert read_sidecar(library / "Old library/Desk lamp").creator_name == "Ann" and job.member_details == 1
    assert read_sidecar(library / "Old library/Clip").keywords == [LABEL]


# --- one chosen folder and the pages ---------------------------------------------------------------------------

def test_one_chosen_folder(library, source):
    preview = preview_folder(library, source / "Lamp")
    assert preview.title == "Desk lamp" and preview.target.name == "Desk lamp"
    new = read_sidecar(import_folder(library, source / "Lamp", "My lamp", "Home"))
    assert (new.title, new.creator_name, new.keywords) == ("My lamp", "Ann", ["light", "Desk"])


def test_the_page_of_one_chosen_folder(web, library, source):
    make_model(library, "Old", keywords=["desk"])
    page = web.get("/models/import-folder", params={"path": str(source / "Lamp")}).text
    assert 'value="Desk lamp"' in page and "Its 3D Butler details are taken over" in page
    web.post("/models/import-folder", data={"path": str(source / "Lamp"), "previewed": str(source / "Lamp"),
                                            "title": "Desk lamp", "category": "Home"})
    assert read_sidecar(library / "Home/Desk lamp").keywords == ["light", "desk"]
    (source / "Lamp" / SIDECAR).write_text("{", encoding="utf-8")
    page = web.get("/models/import-folder", params={"path": str(source / "Lamp")}).text
    assert "Not taken over: all details, since the record cannot be read." in page


def test_the_page_of_an_unclear_chosen_folder(web, library, source):
    make_model(source, "Lamp/Foot", title="Lamp foot")
    page = web.get("/models/import-folder", params={"path": str(source / "Lamp")}).text
    assert 'value="Desk lamp"' in page and "Not taken over: the details of Lamp foot" in page
    web.post("/models/import-folder", data={"path": str(source / "Lamp"), "previewed": str(source / "Lamp"),
                                            "title": "Lamp 2", "category": "", "answer": "one"})
    assert read_sidecar(library / "Lamp 2").creator_name == "Ann"


def test_the_list_and_the_result(web, library, source):
    """Q-351: the list says which folders bring their details along."""
    put(source, "Clip/clip.stl")
    make_model(source, "Dragon/STL", creator_name="Ann <b>")
    make_model(source, "Dragon/3MF", creator_name="Bob")
    page = web.get("/models/import-folder", params={"path": str(source)}).text
    assert page.count("Brings 3D Butler details along") == 2
    assert "Not taken over: the creator, which differs between the models" in page
    web.post("/models/bulk-import", data={"path": str(source), "selected": ["Lamp", "Clip", "Dragon"]})
    page = re.sub(r"\s+", " ", finished(web))
    assert "3 models were imported: 2 with their details, 1 labelled “auto-adopted”." in page.replace(
        "&ldquo;", "“").replace("&rdquo;", "”")
    assert "<code>Dragon</code>: the creator, which differs between the models" in page


def test_the_result_when_all_have_details(web, source):
    web.post("/models/bulk-import", data={"path": str(source), "selected": ["Lamp"]})
    page = finished(web)
    assert "1 model was imported with its details." in page and "auto-adopted" not in page.split("<h1>")[1]


def test_the_list_names_groups_and_notes_without_any_choice(web, tmp_path):
    """Also when no row has a choice, the list says what each becomes and what is not taken over."""
    source = tmp_path / "Other library"
    make_model(source, "Team/a", title="Ann")
    make_model(source, "Team/b", title="Bob")
    write_group_record(source / "Team", GroupRecord.new("Team"))
    (source / "Broken").mkdir()
    put(source, "Broken/b.stl")
    (source / "Broken" / SIDECAR).write_text("{", encoding="utf-8")
    page = web.get("/models/import-folder", params={"path": str(source)}).text
    assert "<select" not in page.split("<h1>")[1] and "can be split or combined later" not in page
    assert "A group of related models" in page and "Members: Ann, Bob" in page
    assert "Not taken over: all details, since the record cannot be read" in page
