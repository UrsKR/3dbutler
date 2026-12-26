"""File and part names (specs/areas/file-names.md): the corrections of version 1.3.2 (Q-401 to Q-405, PRT-05)."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.library import list_files
from threedbutler.renaming import apply_rename, plan_rename
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.tidying import plan_tidy, tidy_names, tidy_offered
from threedbutler.web.app import create_app

CLIP = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e11"


@pytest.fixture
def web(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


def named(pairs):
    return {name: {"part_name": part} for name, part in pairs.items()}


def renamed(directory, title):
    plan = plan_rename(directory, read_sidecar(directory), title)
    return {f.old: f.new for f in plan.files}


def tidied(directory):
    plan = plan_tidy(directory, read_sidecar(directory))
    return {f.old: f.new for f in plan.files}


def file_names(directory):
    return sorted(p.name for p in directory.iterdir() if p.is_file() and p.name != "3dbutler.json")


def file_info(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8")).get("file_info", {})


# --- the old title within a longer word (Q-401) ------------------------------------------------------------

def test_title_within_a_word_stays(library):
    """AC-NAM-26, LIB-14."""
    pen = make_model(library, "Pen", files=("Pencil.stl", "Pen - cap.stl", "pen_box.stl", "Pen2.stl",
                                            "Pencil case.pdf"))
    assert renamed(pen, "Desk") == {
        "Pencil.stl": "Pencil.stl", "Pen - cap.stl": "Desk - cap.stl", "pen_box.stl": "Desk_box.stl",
        "Pen2.stl": "Pen2.stl", "Pencil case.pdf": "Desk - Pencil case.pdf"}


def test_tidying_keeps_whole_words(library):
    """AC-NAM-26, TDY-02."""
    pen = make_model(library, "Pen", files=("a.stl", "b.stl", "Pencil case.pdf"))
    assert tidied(pen)["Pencil case.pdf"] == "Pen - Pencil case.pdf"


# --- numbered folders (Q-402) --------------------------------------------------------------------------------

@pytest.fixture
def second(library):
    make_model(library, "Home/Cable Clip", files=("a.stl",))
    return make_model(library, "Home/Cable Clip (2)", title="Cable Clip", files=("clip.stl",), id=CLIP)


def test_tidying_in_a_numbered_folder(second):
    """AC-NAM-27, TDY-02."""
    record = read_sidecar(second)
    plan = plan_tidy(second, record)
    assert not plan.conflicts and not plan.folder_changed
    assert tidy_offered(list_files(second), record, plan)
    apply_rename(plan, record)
    assert file_names(second) == ["Cable Clip.stl"]
    record = read_sidecar(second)
    assert not tidy_offered(list_files(second), record, plan_tidy(second, record))


def test_new_spelling_in_a_numbered_folder(second):
    """AC-NAM-27, LIB-14."""
    plan = plan_rename(second, read_sidecar(second), "Cable clip")
    assert not plan.conflicts and plan.new_directory.name == "Cable Clip (2)"


def test_number_is_dropped_when_the_name_is_free(library):
    """AC-NAM-27."""
    directory = make_model(library, "Home/Cable Clip (2)", title="Cable Clip", files=("Cable Clip.stl",))
    assert plan_tidy(directory, read_sidecar(directory)).new_directory.name == "Cable Clip"


def test_title_of_another_model_is_still_refused(library, second):
    """AC-NAM-27, LIB-16."""
    hook = make_model(library, "Home/Hook", files=("hook.stl",))
    assert plan_rename(hook, read_sidecar(hook), "Cable Clip").conflicts


# --- G-code files named like a model file (Q-403, GCO-09) --------------------------------------------------

@pytest.mark.parametrize(("files", "info", "expected"), [
    (("clip.stl", "Clip.gcode"), {}, {"clip.stl": "Desk clip.stl", "Clip.gcode": "Desk clip.gcode"}),
    (("clip.stl", "holder.stl", "clip.gcode"), {},
     {"clip.stl": "clip.stl", "holder.stl": "holder.stl", "clip.gcode": "clip.gcode"}),
    (("clip.stl", "holder.stl", "clip.gcode"), {"clip.stl": "body", "holder.stl": "holder", "clip.gcode": "print"},
     {"clip.stl": "Desk clip - body.stl", "holder.stl": "Desk clip - holder.stl",
      "clip.gcode": "Desk clip - body.gcode"}),
    # a printable file goes before a CAD file
    (("clip.stl", "clip.FCStd", "holder.stl", "clip.gcode"), {},
     {"clip.stl": "clip.stl", "clip.FCStd": "Desk clip.FCStd", "holder.stl": "holder.stl", "clip.gcode": "clip.gcode"}),
    # not named like a model file: as any other file
    (("clip.stl", "holder.stl", "print.gcode"), {},
     {"clip.stl": "clip.stl", "holder.stl": "holder.stl", "print.gcode": "Desk clip.gcode"}),
])
def test_gcode_is_named_like_its_model_file(library, files, info, expected):
    """AC-NAM-28: for tidying and for a new title; a second tidying changes nothing more."""
    directory = make_model(library, "Desk clip", files=files, file_info=named(info))
    assert tidied(directory) == expected
    assert renamed(directory, "Table clip") == {
        old: new.replace("Desk clip", "Table clip") for old, new in expected.items()}
    record = read_sidecar(directory)
    apply_rename(plan_tidy(directory, record), record)
    assert not plan_tidy(directory, read_sidecar(directory)).changes


def test_gcode_keeps_the_old_name_as_part_name_like_its_model_file(library):
    """AC-NAM-28, LIB-14 (3)."""
    directory = make_model(library, "Desk clip", files=("clip.3mf", "a.stl", "b.stl", "clip.gcode"))
    record = read_sidecar(directory)
    apply_rename(plan_tidy(directory, record), record)
    assert file_info(directory) == named({"Desk clip.3mf": "clip", "Desk clip.gcode": "clip"})


def test_part_name_of_a_second_gcode_file(library):
    """AC-NAM-28: the old name is kept however many G-code files there are, but only if the name changes."""
    directory = make_model(library, "Desk clip", files=("clip.3mf", "a.stl", "b.stl", "clip.gcode", "a.gcode"))
    record = read_sidecar(directory)
    apply_rename(plan_tidy(directory, record), record)
    assert file_info(directory) == named({"Desk clip.3mf": "clip", "Desk clip.gcode": "clip"})


def test_no_part_name_for_a_gcode_file_that_keeps_its_name(library):
    """AC-NAM-28."""
    directory = make_model(library, "Desk clip", files=("clip.stl", "holder.stl", "clip.gcode"))
    record = read_sidecar(directory)
    assert file_info(apply_rename(plan_rename(directory, record, "Table clip"), record)) == {}


def test_tidy_name_in_the_row_takes_the_gcode_file_along(web, library):
    """AC-NAM-29, TDY-04, TDY-05: the G-code file has no action of its own."""
    directory = make_model(library, "Desk clip", id=CLIP, files=("clip.stl", "holder.stl", "clip.gcode"),
                           file_info=named({"clip.stl": "body", "clip.gcode": "print"}))
    assert tidy_names(directory, read_sidecar(directory)) == {"clip.stl": "Desk clip - body.stl"}
    page = web.get(f"/models/{CLIP}").text
    question = re.search(r'data-confirm="(Rename clip\.stl[^"]*)"', page).group(1)
    assert question == "Rename clip.stl to Desk clip - body.stl? clip.gcode is renamed with it."
    answer = web.post(f"/models/{CLIP}/tidy-file", data={"name": "clip.stl", "new_name": "Desk clip - body.stl"})
    assert answer.status_code == 303
    assert file_names(directory) == ["Desk clip - body.gcode", "Desk clip - body.stl", "holder.stl"]
    assert file_info(directory) == named({"Desk clip - body.stl": "body", "Desk clip - body.gcode": "print"})


def test_tidying_a_gcode_file_alone_is_refused(web, library):
    """AC-NAM-29: also when it is asked for without the page."""
    directory = make_model(library, "Desk clip", id=CLIP, files=("clip.stl", "holder.stl", "clip.gcode"),
                           file_info=named({"clip.gcode": "print"}))
    web.post(f"/models/{CLIP}/tidy-file", data={"name": "clip.gcode", "new_name": "Desk clip - print.gcode"})
    assert file_names(directory) == ["clip.gcode", "clip.stl", "holder.stl"]


# --- a part name that is shown is not removed (Q-404) --------------------------------------------------------

def test_part_name_is_kept_when_sub_folders_have_model_files(library):
    """AC-NAM-30, LIB-14 (7)."""
    box = make_model(library, "Box", files=("box.3mf", "manual.pdf"),
                     file_info=named({"manual.pdf": "assembly guide"}))
    (box / "Lid").mkdir()
    (box / "Lid" / "lid.stl").write_bytes(b"solid a\nendsolid a\n")
    record = read_sidecar(box)
    case = apply_rename(plan_rename(box, record, "Case"), record)
    assert file_names(case) == ["Case - assembly guide.pdf", "Case.3mf"]
    assert file_info(case)["Case - assembly guide.pdf"] == {"part_name": "assembly guide"}


def test_sub_folder_with_pictures_only_changes_nothing(library):
    """AC-NAM-30: the model is still single-part."""
    box = make_model(library, "Box", files=("box.3mf", "assembly guide.pdf"))
    (box / "images").mkdir()
    (box / "images" / "photo.jpg").write_bytes(b"x")
    assert renamed(box, "Case") == {"box.3mf": "Case.3mf", "assembly guide.pdf": "Case.pdf"}


# --- part names of missing files (PRT-05, Q-405) ---------------------------------------------------------------

def test_missing_file_is_not_mentioned_and_gets_its_part_name_back(web, library):
    """AC-NAM-07."""
    directory = make_model(library, "Hook", id=CLIP, files=("a.stl", "b.stl"), file_info=named({"a.stl": "left"}))
    content = (directory / "a.stl").read_bytes()
    (directory / "a.stl").unlink()
    (directory / "c.stl").write_bytes(content)
    web.post("/rescan", data={"next": "/"})
    for address in (f"/models/{CLIP}", f"/models/{CLIP}/edit"):
        page = web.get(address).text
        assert "rphaned" not in page and "a.stl" not in page
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', web.get(f"/models/{CLIP}/edit").text).group(1)
    saved = web.post(f"/models/{CLIP}/edit", data={"fingerprint": stamp, "part_file": ["b.stl", "c.stl"],
                                                   "part_name": ["right", ""]})
    assert saved.status_code == 303
    assert file_info(directory) == named({"a.stl": "left", "b.stl": "right"})
    (directory / "a.stl").write_bytes(content)
    web.post("/rescan", data={"next": "/"})
    assert "<td>left</td>" in web.get(f"/models/{CLIP}").text


def test_renamed_file_does_not_get_the_part_name_of_a_missing_one(library):
    """AC-NAM-31, PRT-05."""
    clip = make_model(library, "Clip", files=("a.stl",), file_info=named({"Case.stl": "old part"}))
    record = read_sidecar(clip)
    case = apply_rename(plan_rename(clip, record, "Case"), record)
    assert file_info(case) == {}


def test_exchanged_names_keep_their_part_names(library):
    """PRT-02: names of files that are there are no left-overs."""
    clip = make_model(library, "Clip", files=("Clip - a.stl", "Clip - b.stl"),
                      file_info=named({"Clip - a.stl": "b", "Clip - b.stl": "a"}))
    record = read_sidecar(clip)
    apply_rename(plan_tidy(clip, record), record)
    assert file_info(clip) == named({"Clip - a.stl": "a", "Clip - b.stl": "b"})
