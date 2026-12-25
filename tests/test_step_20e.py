"""Step 20e: "What is this folder?" in "Add folder" (SPEC-050 CLN-10, CLN-11, CLN-14 to CLN-16, CLN-18, AC-8,
AC-10 to AC-13)."""

import re
import time
from html import unescape

import pytest
from conftest import SIDECAR, STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.bulk_import import BulkJob, Progress, preview_bulk
from threedbutler.groups import GROUP_RECORD_NAME, GroupRecord, write_group_record
from threedbutler.ignoring import ignore_files, ignore_folder, kept_separate
from threedbutler.library import Reason, model_files, scan_library
from threedbutler.parts import part_names
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

HINT = "can be split or combined later"


def put(root, *names):
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(STL_BYTES)


def files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                  if p.is_file() and not p.name.startswith("3dbutler"))


def models(root):
    return sorted(p.parent.relative_to(root).as_posix() for p in root.rglob(SIDECAR))


@pytest.fixture
def source(tmp_path):
    """The folders of SPEC-050's table, outside the library."""
    base = tmp_path / "Downloads"
    put(base, "Dragon/STL/d.stl", "Dragon/Supported/d.stl", "Box/box.3mf", "Box/Lid/lid.stl",
        "Bundle/cat.stl", "Bundle/dog.stl", "Bundle/readme.txt", "Lamp/lamp.stl", "Lamp/images/a.png")
    return base


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url="http://127.0.0.1:8765")


def rows(preview):
    return {r.relative: r for r in preview.rows}


def run(library, source, answers, selected=None, progress=None, **values):
    preview = preview_bulk(library, source, answers=answers, selected=selected, progress=progress, **values)
    job = BulkJob(library, [r for r in preview.rows if r.selected and r.imports], "auto-adopted", progress=progress)
    job.run()
    return job


def finished(web):
    for _ in range(300):
        page = web.get("/models/bulk-import/progress").text
        if "Import finished" in page:
            return page
        time.sleep(0.02)
    raise AssertionError("import did not finish")


def options(page, relative):
    """The answers offered in a row and the one selected."""
    field = re.search(rf'<select name="answer:{re.escape(relative)}".*?</select>', page, re.DOTALL)
    if not field:
        return None
    found = re.findall(r'<option value="(\w*)"( selected)?', field.group())
    return [value for value, _ in found], next((value for value, on in found if on), None)


# --- the rows (CLN-10, CLN-14, CLN-16) ---------------------------------------------------------------

def test_every_folder_is_a_row(library, source):
    """CLN-10: nothing is skipped; unclear folders are marked, with the preselection of CLN-04."""
    preview = preview_bulk(library, source)
    found = rows(preview)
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


def test_preview_only_reads(library, source):
    make_model(source, "Set/STL")
    make_model(source, "Set/3MF")
    before = snapshot(source), snapshot(library)
    preview_bulk(library, source)
    assert (snapshot(source), snapshot(library)) == before


def test_loose_file_next_to_models_is_asked_about(library, source):
    """In the library this stays a problem (SPEC-041); an import would leave everything out."""
    make_model(source, "Minis/Orc")
    put(source, "Minis/dice.stl")
    row = rows(preview_bulk(library, source))["Minis"]
    assert row.reason is Reason.OWN_FILES and row.answer == ""


def test_models_and_groups_in_the_source(library, source):
    """Records in the source count for the test: a model with models in it, models named after kinds, a group."""
    make_model(source, "Outer")
    make_model(source, "Outer/Inner")
    make_model(source, "Set/STL")
    make_model(source, "Set/3MF")
    make_model(source, "Team/Ann")
    write_group_record(source / "Team", GroupRecord.new("Team"))
    found = rows(preview_bulk(library, source))
    assert found["Outer"].reason is Reason.INNER_MODEL and found["Set"].reason is Reason.MODELS
    assert found["Team"].reason is None and found["Team"].answers == ["group"]
    assert not {"Outer/Inner", "Set/STL", "Team/Ann"} & set(found)


def test_a_model_with_files_only_in_sub_folders(library, source):
    """As combining makes it (step 20d)."""
    make_model(source, "Whole", files=())
    put(source, "Whole/STL/a.stl", "Whole/3MF/a.3mf")
    assert rows(preview_bulk(library, source))["Whole"].files == 2
    run(library, source, {}, {"Whole"})
    assert files(library / "Whole") == ["3MF/a.3mf", "STL/a.stl"]


def test_an_unreadable_record_does_not_hide_a_folder(library, source):
    (source / "Lamp" / SIDECAR).write_text("{", encoding="utf-8")
    assert "Lamp" in rows(preview_bulk(library, source))
    run(library, source, {}, {"Lamp"})
    assert files(library / "Lamp") == ["images/a.png", "lamp.stl"]


def test_ignored_is_not_imported(library, source):
    """AC-13 (CLN-16)."""
    ignore_folder(source / "Lamp")
    ignore_files(source / "Bundle", ["dog.stl"])
    preview = preview_bulk(library, source)
    assert sorted(preview.skipped) == [("Bundle/dog.stl", "ignored"), ("Lamp", "ignored")]
    assert "Lamp" not in rows(preview) and rows(preview)["Bundle"].answers == ["one"]
    run(library, source, {}, {"Bundle"})
    assert files(library / "Bundle") == ["cat.stl", "readme.txt"]


# --- the answers (CLN-10, CLN-11, CLN-15) ---------------------------------------------------------------

def test_ac_8(library, source):
    before = snapshot(source)
    job = run(library, source, {"Dragon": "one", "Box": "one", "Bundle": "several"}, {"Dragon", "Box", "Bundle"})
    assert job.errors == [] and len(job.imported) == 4 and job.done == 3
    assert models(library) == ["Box", "Bundle/cat", "Bundle/dog", "Dragon"]
    assert files(library) == ["Box/Lid/lid.stl", "Box/box.3mf", "Bundle/cat/cat.stl", "Bundle/dog/dog.stl",
                              "Dragon/STL/d.stl", "Dragon/Supported/d.stl"]
    assert part_names(read_sidecar(library / "Dragon").file_info) == {"STL/d.stl": "STL", "Supported/d.stl": "Supported"}
    assert read_sidecar(library / "Dragon").keywords == ["auto-adopted"]
    assert ("Bundle/readme.txt", "belongs to none of the models") in job.skipped
    result = scan_library(library)
    assert result.questions == [] and result.problems == []
    assert snapshot(source) == before


def test_a_group(library, source):
    job = run(library, source, {"Box": "group", "Dragon": "group"}, {"Box", "Dragon"})
    assert [(rel, count) for rel, _, count in job.imported_groups] == [("Box", 1), ("Dragon", 2)]
    assert (library / "Box" / GROUP_RECORD_NAME).is_file() and (library / "Box/box.3mf").is_file()
    assert models(library) == ["Box/Lid", "Dragon/STL", "Dragon/Supported"]
    assert scan_library(library).questions == []


def test_several_models_named_after_kinds_are_not_asked_about_again(library, source):
    """As "Several models" and "Keep them separate" in the library (CLN-03, CLN-12)."""
    run(library, source, {"Dragon": "several"}, {"Dragon"})
    assert models(library) == ["Dragon/STL", "Dragon/Supported"]
    assert kept_separate(library / "Dragon") and scan_library(library).questions == []


def test_no_note_where_none_is_needed(library, source):
    run(library, source, {"Box": "several", "Bundle": "several"}, {"Box", "Bundle"})
    assert models(library) == ["Box/Lid", "Box/box", "Bundle/cat", "Bundle/dog"]
    assert not list(library.rglob("3dbutler-ignore.json"))


def test_one_model_holds_the_models_inside(library, source):
    make_model(source, "Outer")
    make_model(source, "Outer/Inner/Deep")
    run(library, source, {"Outer": "one"}, {"Outer"})
    assert models(library) == ["Outer"] and files(library) == ["Outer/Inner/Deep/model.stl", "Outer/model.stl"]
    assert [f.name for f in model_files(library / "Outer")] == ["model.stl", "Inner/Deep/model.stl"]


def test_unclear_sub_folders_come_back_after_several_models(library, source):
    """CLN-03: they are asked about if unclear."""
    put(source, "Minis/dice.stl", "Minis/Orc/o.stl", "Minis/Elf/STL/e.stl", "Minis/Elf/3MF/e.3mf")
    progress = Progress(source)
    plan = rows(preview_bulk(library, source))["Minis"].plans["several"]
    assert plan.titles == ["dice", "Orc"] and plan.later == ["Minis/Elf"]
    run(library, source, {"Minis": "several"}, {"Minis"}, progress)
    assert models(library) == ["Minis/Orc", "Minis/dice"]
    found = rows(preview_bulk(library, source, progress=progress))
    assert "Minis" not in found and found["Minis/Elf"].reason is Reason.KINDS
    run(library, source, {"Minis/Elf": "one"}, {"Minis/Elf"}, progress)
    assert models(library) == ["Minis/Elf", "Minis/Orc", "Minis/dice"]
    assert not [name for name in rows(preview_bulk(library, source, progress=progress)) if name.startswith("Minis")]


def test_a_failing_row_leaves_nothing_behind(library, source, unreadable):
    """ADD-45 for "Several models"; the row comes back with the reason (CLN-14)."""
    unreadable(source / "Bundle" / "dog.stl")
    progress = Progress(source)
    job = run(library, source, {"Bundle": "several"}, {"Bundle", "Lamp"}, progress)
    assert models(library) == ["Lamp"] and not (library / "Bundle").exists()
    assert [rel for rel, _ in job.errors] == ["Bundle"]
    left = rows(preview_bulk(library, source, progress=progress))
    assert "Lamp" not in left and "Permission denied" in left["Bundle"].error


def test_category_for_all(library, source):
    run(library, source, {"Bundle": "several", "Dragon": "several"}, {"Bundle", "Dragon"}, category="New / Today")
    assert models(library) == ["New/Today/STL", "New/Today/Supported", "New/Today/cat", "New/Today/dog"]


def test_as_one_group(library, source):
    """GRP-28: the listed folders become members; a member is one model (CLN-03)."""
    preview = preview_bulk(library, source, as_group=True)
    assert {r.relative: r.answers for r in preview.rows} == {
        "Box": ["one", "ignore"], "Bundle": ["one"], "Dragon": ["one", "ignore"], "Lamp": ["one"]}


# --- piece by piece on the page (CLN-14, CLN-15) ----------------------------------------------------------

def test_the_list_page(web, source):
    """AC-12 (CLN-15): the hint stands once, above the list."""
    page = web.get("/models/import-folder", params={"path": str(source)}).text
    assert options(page, "Box") == (["", "one", "several", "group", "ignore"], "")
    assert options(page, "Dragon") == (["one", "several", "group", "ignore"], "one")
    assert options(page, "Bundle") == (["one", "several"], "one") and options(page, "Lamp") is None
    assert page.count("What is this folder?") == 2 and "cat, dog" in page
    assert page.count(HINT) == 1 and page.index(HINT) < page.index("<table")


def test_no_hint_without_a_choice(web, tmp_path):
    put(tmp_path / "new", "Clip/clip.stl")
    assert HINT not in web.get("/models/import-folder", params={"path": str(tmp_path / "new")}).text


def test_piece_by_piece(web, library, source):
    """AC-10 (CLN-14)."""
    data = {"path": str(source), "selected": ["Box", "Dragon", "Bundle"], "answer:Box": "", "answer:Dragon": "ignore",
            "answer:Bundle": "several"}
    web.post("/models/bulk-import", data=data)
    page = finished(web)
    assert models(library) == ["Bundle/cat", "Bundle/dog"]
    assert "2 folders left" in page
    assert re.search(r'value="Box" checked', page) and re.search(r'value="Lamp"(?! checked)', page)
    assert 'name="answer:Dragon"' not in page and 'name="selected" value="Bundle"' not in page
    again = web.get("/models/import-folder", params={"path": str(source)}).text  # left and opened again
    assert "2 folders left" in again and "Show all folders again" in again
    web.post("/models/bulk-import", data={"path": str(source), "selected": ["Box", "Lamp"], "answer:Box": "group"})
    page = finished(web)
    assert models(library) == ["Box/Lid", "Bundle/cat", "Bundle/dog", "Lamp"]
    assert "left" not in page.split("<h1>")[1] and "<select" not in page
    assert "4 folders found" in web.get("/models/import-folder", params={"path": str(source)}).text


def test_show_all_again_and_another_folder(web, source, tmp_path):
    web.post("/models/bulk-import", data={"path": str(source), "selected": ["Lamp"]})
    finished(web)
    assert "3 folders left" in web.get("/models/import-folder", params={"path": str(source)}).text
    assert "4 folders found" in web.get("/models/import-folder", params={"path": str(source), "all": "1"}).text
    assert "4 folders found" in web.get("/models/import-folder", params={"path": str(source)}).text


def test_nothing_answered(web, library, source):
    page = web.post("/models/bulk-import", data={"path": str(source), "selected": ["Box"], "answer:Box": ""})
    assert page.status_code == 400 and "Please select at least one folder and say what it is." in page.text
    assert re.search(r'value="Lamp"(?! checked)', page.text) and files(library) == []


def test_only_do_not_import(web, library, source):
    page = web.post("/models/bulk-import", data={"path": str(source), "selected": ["Box"], "answer:Box": "ignore"})
    assert page.status_code == 200 and "3 folders left" in page.text and files(library) == []


def test_do_not_import_the_last_one(web, library, tmp_path):
    put(tmp_path / "new", "Box/box.3mf", "Box/Lid/lid.stl")
    page = web.post("/models/bulk-import", data={"path": str(tmp_path / "new"), "selected": ["Box"],
                                                 "answer:Box": "ignore"})
    assert page.url.path == "/" and "Nothing is left to import from new." in page.text and files(library) == []


def test_update_list_keeps_ticks_and_answers(web, library, source):
    page = web.post("/models/bulk-import", data={
        "path": str(source), "update": "1", "category": "New", "selected": ["Box", "Bundle"], "answer:Box": "group",
        "answer:Bundle": "several"}).text
    assert options(page, "Box")[1] == "group" and options(page, "Bundle")[1] == "several"
    assert re.search(r'value="Box" checked', page) and re.search(r'value="Lamp"(?! checked)', page)
    assert "<td>New</td>" in page and files(library) == []


def test_an_answer_that_is_not_offered(web, library, source):
    page = web.post("/models/bulk-import", data={"path": str(source), "selected": ["Lamp"], "answer:Lamp": "group"})
    assert page.status_code == 400 and files(library) == []


def test_names_are_escaped(web, tmp_path):
    put(tmp_path / "new", "R&D 'x'/box.3mf", "R&D 'x'/Lid #1/lid.stl")
    page = web.get("/models/import-folder", params={"path": str(tmp_path / "new")}).text
    assert "R&amp;D" in page and "R&D" not in page
    name = unescape(re.search(r'<select name="(answer:[^"]*)"', page).group(1))
    web.post("/models/bulk-import", data={"path": str(tmp_path / "new"), "selected": [name[7:]], name: "group"})
    assert "1 group was imported" in finished(web)


# --- the chosen folder itself (CLN-18) ------------------------------------------------------------------------

def chosen(web, folder, **data):
    return web.post("/models/import-folder", data={
        "path": str(folder), "previewed": str(folder), "title": folder.name, "category": "Home", **data})


def test_the_chosen_folder_is_asked_about(web, source):
    """AC-11: no longer always a group (GRP-27)."""
    page = web.get("/models/import-folder", params={"path": str(source / "Box")}).text
    assert "What is this folder?" in page and "Group with" not in page
    assert re.findall(r'name="answer" value="(\w+)"( checked)?', page) == [("one", ""), ("several", ""), ("group", "")]
    assert page.count(HINT) == 1
    page = web.get("/models/import-folder", params={"path": str(source / "Dragon")}).text
    assert ("one", " checked") in re.findall(r'name="answer" value="(\w+)"( checked)?', page)


def test_a_clear_folder_is_not_asked_about(web, source):
    page = web.get("/models/import-folder", params={"path": str(source / "Lamp")}).text
    assert "What is this folder?" not in page and "Will be created" not in page  # SPEC-061 DLG-33


def test_the_chosen_folder_needs_an_answer(web, library, source):
    page = chosen(web, source / "Box")
    assert page.status_code == 400 and "Please choose what the folder is." in page.text and files(library) == []


def test_the_chosen_folder_as_one_model(web, library, source):
    page = chosen(web, source / "Dragon", title="Big dragon", answer="one")
    assert page.url.path.startswith("/models/") and models(library) == ["Home/Big dragon"]
    assert files(library / "Home/Big dragon") == ["STL/d.stl", "Supported/d.stl"]
    assert read_sidecar(library / "Home/Big dragon").keywords == []  # as any single model (ADD-48)


def test_the_chosen_folder_as_a_group(web, library, source):
    chosen(web, source / "Box", answer="group")
    assert "1 group was imported: Box (1 member)" in finished(web)
    assert models(library) == ["Home/Box/Lid"] and (library / "Home/Box" / GROUP_RECORD_NAME).is_file()


def test_the_chosen_folder_as_several_models(web, library, source):
    """Its title becomes the last level of the category; unclear sub-folders are asked about afterwards."""
    put(source, "Box/Feet/STL/f.stl", "Box/Feet/3MF/f.3mf")
    chosen(web, source / "Box", title="Boxes", answer="several")
    page = finished(web)
    assert models(library) == ["Home/Boxes/Lid", "Home/Boxes/box"]
    assert "1 folder left" in page and options(page, "Feet") == (["one", "several", "group", "ignore"], "one")
    web.post("/models/bulk-import", data={"path": str(source / "Box"), "selected": ["Feet"], "answer:Feet": "one"})
    assert "left" not in finished(web).split("<h1>")[1]
    assert models(library) == ["Home/Boxes/Feet", "Home/Boxes/Lid", "Home/Boxes/box"]
    assert "What is this folder?" in web.get("/models/import-folder", params={"path": str(source / "Box")}).text


def test_update_preview_keeps_the_answer(web, source):
    page = web.get("/models/import-folder", params={"path": str(source / "Box"), "previewed": str(source / "Box"),
                                                    "title": "Box", "category": "New", "answer": "group"}).text
    assert 'value="group" checked' in page and "New: New." in page


def test_the_chosen_folder_into_a_group(web, library, source):
    """SPEC-035 MEM-04: only as one model."""
    make_model(library, "Set/A")
    group = GroupRecord.new("Set")
    write_group_record(library / "Set", group)
    web.post("/rescan")
    page = web.get("/models/import-folder", params={"path": str(source / "Box"), "group": group.id}).text
    assert re.findall(r'name="answer" value="(\w+)"', page) == ["one"]
    page = chosen(web, source / "Box", answer="group", group=group.id)
    assert page.status_code == 400 and "cannot be imported into a group" in unescape(page.text)
    chosen(web, source / "Box", answer="one", group=group.id)
    assert models(library) == ["Set/A", "Set/Box"]


def test_an_ignored_folder_is_explained(web, source):
    ignore_folder(source / "Lamp")
    page = web.get("/models/import-folder", params={"path": str(source / "Lamp")})
    assert "ignored" in page.text and "Import selected" not in page.text


def test_an_import_that_finishes_while_the_page_is_built(web, library):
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

    web.app.state.butler.bulk_job = Job(library, [], "auto-adopted")
    page = web.get("/models/bulk-import/progress").text
    assert "Import finished" not in page and 'hx-trigger="every 1s"' in page
