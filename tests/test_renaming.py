"""Renaming a model with its folder and files (specs/areas/file-names.md, LIB-14, LIB-14a, PRT-02, PRT-05)."""

import json

import pytest
from conftest import (
    client_for,
    make_group,
    make_model,
    put_model,
    rename_entry,
    save_field,
    sidecar,
    snapshot,
    tree,
)

from threedbutler import renaming
from threedbutler.groups import read_group_record
from threedbutler.library import model_files
from threedbutler.renaming import RenameFailed, apply_rename, plan_rename
from threedbutler.sidecar import read_sidecar
from threedbutler.tidying import plan_tidy

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
LINK = "gear set for lucky_droid 7 by maker _ Printables.com.webloc"
CLIP = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e11"


def mapping(directory, title):
    plan = plan_rename(directory, read_sidecar(directory), title)
    return {f.old: f.new for f in plan.files}, {f.new: f.part_after for f in plan.files}, plan


def parts(info):
    return {name: {"part_name": part} for name, part in info.items()}


def renamed(directory, title):
    plan = plan_rename(directory, read_sidecar(directory), title)
    return {f.old: f.new for f in plan.files}


def parts_of(directory):
    return {name: info.get("part_name") for name, info in read_sidecar(directory).file_info.items()}


def names_of(files):
    return [f.name for f in files]


def plan_for(directory, title):
    plan = plan_rename(directory, read_sidecar(directory), title)
    return {f.old: (f.new, f.part_after) for f in plan.files}


@pytest.fixture
def gym(library):
    """AC-NAM-13: a single-part model with a long link file, a README and two long-named PDFs."""
    directory = make_model(library, "Toys/Gear Set", id=ID,
                           files=("gear.stl", LINK, "README.txt", "a long name.pdf", "b long name.pdf"))
    return directory


def named(pairs):
    return {name: {"part_name": part} for name, part in pairs.items()}


def file_names(directory):
    return sorted(p.name for p in directory.iterdir() if p.is_file() and p.name != "3dbutler.json")


def file_info(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8")).get("file_info", {})


def tidied(directory):
    plan = plan_tidy(directory, read_sidecar(directory))
    return {f.old: f.new for f in plan.files}


@pytest.fixture
def second(library):
    make_model(library, "Home/Cable Clip", files=("a.stl",))
    return make_model(library, "Home/Cable Clip (2)", title="Cable Clip", files=("clip.stl",), id=CLIP)


@pytest.fixture
def lid(library):
    return make_model(library, "Home/Lid rack", id=ID, files=("lid.FCStd", "lid.stl"))


@pytest.fixture
def client(config_dir, library, lid):
    return client_for(config_dir, library)


# --- the new names (LIB-14) ---------------------------------------------------------------------------------

def test_only_file_of_a_type_and_names_with_the_old_title(library):
    """AC-NAM-15."""
    model = make_model(library, "Pen Tray", files=("Tray.3mf", "Pen Tray - left.stl", "Pen Tray - right.stl",
                                                     "bracket.stl"))
    names, part_names, _ = mapping(model, "Desk Tray")
    assert names == {"Tray.3mf": "Desk Tray.3mf", "Pen Tray - left.stl": "Desk Tray - left.stl",
                     "Pen Tray - right.stl": "Desk Tray - right.stl", "bracket.stl": "bracket.stl"}
    assert part_names["Desk Tray.3mf"] == "Tray"  # LIB-14 (3): the old name is kept
    assert part_names["Desk Tray - left.stl"] is None  # LIB-14 (4): no part name


def test_single_part_model_gets_the_title(library):
    """AC-NAM-13, Q-096, Q-097."""
    model = make_model(library, "Clip", files=("clip_v2.FCStd", "info.pdf"))
    names, part_names, _ = mapping(model, "Cable Clip")
    assert names == {"clip_v2.FCStd": "Cable Clip.FCStd", "info.pdf": "Cable Clip - info.pdf"}
    assert part_names == {"Cable Clip.FCStd": None, "Cable Clip - info.pdf": "info"}


def test_only_file_of_a_type_keeps_the_old_name_as_part_name(library):
    """AC-NAM-15."""
    model = make_model(library, "Clip", files=("clip_v2.FCStd", "a.stl", "b.stl"))
    names, part_names, _ = mapping(model, "Cable Clip")
    assert names == {"clip_v2.FCStd": "Cable Clip.FCStd", "a.stl": "a.stl", "b.stl": "b.stl"}
    assert part_names["Cable Clip.FCStd"] == "clip_v2"


def test_no_part_name_if_the_old_name_is_the_old_title(library):
    """AC-NAM-15, LIB-14: case ignored."""
    model = make_model(library, "Clip", files=("clip.FCStd", "a.stl", "b.stl"))
    _, part_names, _ = mapping(model, "Cable Clip")
    assert part_names["Cable Clip.FCStd"] is None


def test_only_file_of_a_type_keeps_its_part_name(library):
    model = make_model(library, "Clip", files=("x.FCStd", "a.stl", "b.stl"), file_info=parts({"x.FCStd": "body"}))
    _, part_names, _ = mapping(model, "Cable Clip")
    assert part_names["Cable Clip.FCStd"] == "body"


def test_all_files_with_part_names(library):
    """AC-NAM-14, LIB-14."""
    model = make_model(library, "Pen Tray", files=("a.stl", "b.stl", "c.FCStd"),
                       file_info=parts({"a.stl": "left", "b.stl": "right", "c.FCStd": "left"}))
    names, part_names, _ = mapping(model, "Desk Tray")
    assert names == {"a.stl": "Desk Tray - left.stl", "b.stl": "Desk Tray - right.stl", "c.FCStd": "Desk Tray - left.FCStd"}
    assert part_names["Desk Tray - left.stl"] == "left"


def test_part_names_do_not_count_in_a_single_part_model(library):
    """LIB-14: single-part models use rules 1 and 2."""
    model = make_model(library, "Clip", files=("a.stl", "a.3mf"), file_info=parts({"a.stl": "x", "a.3mf": "y"}))
    names, _, _ = mapping(model, "Cable Clip")
    assert names == {"a.stl": "Cable Clip.stl", "a.3mf": "Cable Clip.3mf"}


def test_other_files(library):
    """AC-NAM-16."""
    model = make_model(library, "Pen Tray", files=("LICENSE.txt", "README.txt", "Pen Tray.pdf", "Pen Tray_notes.md"))
    names, part_names, _ = mapping(model, "Desk Tray")
    assert names == {"LICENSE.txt": "Desk Tray - LICENSE.txt", "README.txt": "Desk Tray - README.txt",
                     "Pen Tray.pdf": "Desk Tray.pdf", "Pen Tray_notes.md": "Desk Tray - notes.md"}
    assert part_names["Desk Tray - LICENSE.txt"] == "LICENSE" and part_names["Desk Tray.pdf"] is None


def test_other_file_with_part_name(library):
    model = make_model(library, "Pen Tray", files=("x.pdf",), file_info=parts({"x.pdf": "manual"}))
    names, _, _ = mapping(model, "Desk Tray")
    assert names == {"x.pdf": "Desk Tray - manual.pdf"}


def test_extension_spelling_and_naming_rule(library):
    """LIB-14 "for all files": the old title also matches after the naming rule."""
    model = make_model(library, "Box", title="Box: 10/15", files=("Box- 10-15 - a.STL", "Box- 10-15 - b.STL"))
    names, _, _ = mapping(model, "Bin: 5|5")
    assert names == {"Box- 10-15 - a.STL": "Bin- 5-5 - a.STL", "Box- 10-15 - b.STL": "Bin- 5-5 - b.STL"}


def test_folder_name(library):
    """AC-NAM-12."""
    model = make_model(library, "Home/Kitchen/Lid rack")
    plan = plan_rename(model, read_sidecar(model), "Pot: Lid Rack")
    assert plan.new_directory == library / "Home" / "Kitchen" / "Pot- Lid Rack"


def test_hidden_files_are_not_renamed(library):
    model = make_model(library, "Clip", files=("clip.stl", ".notes"))
    names, _, _ = mapping(model, "Cable Clip")
    assert names == {"clip.stl": "Cable Clip.stl"}


def test_title_within_a_word_stays(library):
    """AC-NAM-26, LIB-14."""
    pen = make_model(library, "Pen", files=("Pencil.stl", "Pen - cap.stl", "pen_box.stl", "Pen2.stl",
                                            "Pencil case.pdf"))
    assert renamed(pen, "Desk") == {
        "Pencil.stl": "Pencil.stl", "Pen - cap.stl": "Desk - cap.stl", "pen_box.stl": "Desk_box.stl",
        "Pen2.stl": "Pen2.stl", "Pencil case.pdf": "Desk - Pencil case.pdf"}


def test_renaming_leaves_sub_folders(library):
    """AC-NAM-17."""
    directory = put_model(library, "Knight", "knight.stl", "Supported/knight.stl", preview_file="Supported/knight.stl",
                      file_info={"Supported/knight.stl": {"part_name": "Supported"}})
    record = read_sidecar(directory)
    target = apply_rename(plan_rename(directory, record, "Paladin"), record)
    assert names_of(model_files(target)) == ["Paladin.stl", "Supported/knight.stl"]
    assert parts_of(target) == {"Supported/knight.stl": "Supported"}
    assert read_sidecar(target).preview_file == "Supported/knight.stl"


# --- long names in single-part models (LIB-14, rule 7) ------------------------------------------------------

def test_rename_single_part_model(gym):
    """AC-NAM-13: only the lone multi-word other file becomes `<title>.<extension>`, without part name."""
    assert plan_for(gym, "Gear Kit") == {
        "gear.stl": ("Gear Kit.stl", None),
        LINK: ("Gear Kit.webloc", None),
        "README.txt": ("Gear Kit - README.txt", "README"),  # single word: rule as before
        "a long name.pdf": ("Gear Kit - a long name.pdf", "a long name"),  # two PDFs share the extension
        "b long name.pdf": ("Gear Kit - b long name.pdf", "b long name"),
    }


def test_rename_carried_out(gym):
    """AC-NAM-13: the files on disk and the part names in the sidecar."""
    record = read_sidecar(gym)
    new = apply_rename(plan_rename(gym, record, "Gear Kit"), record)
    assert sorted(p.name for p in new.iterdir()) == [
        "3dbutler.json", "Gear Kit - README.txt", "Gear Kit - a long name.pdf", "Gear Kit - b long name.pdf",
        "Gear Kit.stl", "Gear Kit.webloc"]
    info = read_sidecar(new).file_info
    assert "Gear Kit.webloc" not in info
    assert info["Gear Kit - README.txt"] == {"part_name": "README"}


def test_long_stored_part_name_is_dropped(library):
    """AC-NAM-13: a long part name left by an earlier rename gives `<title>.<extension>` and is dropped."""
    old = "Gear Set - gear set for lucky_droid 7 by maker _ Printables.com.webloc"
    directory = make_model(library, "Toys/Gear Set", files=("gear.stl", old),
                           file_info={old: {"part_name": "gear set for lucky_droid 7 by maker _ Printables.com"}})
    record = read_sidecar(directory)
    apply_rename(plan_tidy(directory, record), record)
    assert (directory / "Gear Set.webloc").is_file()
    assert read_sidecar(directory).file_info == {}


def test_single_word_part_name_keeps_the_rule(library):
    """AC-NAM-13 still holds: `info.pdf` in single-part "Clip" becomes "Cable Clip - info.pdf"."""
    directory = make_model(library, "Home/Clip", files=("clip_v2.FCStd", "info.pdf"))
    assert plan_for(directory, "Cable Clip")["info.pdf"] == ("Cable Clip - info.pdf", "info")


def test_name_equal_to_title_stays_title(library):
    directory = make_model(library, "Home/Clip", files=("clip.stl", "Clip.pdf"))
    assert plan_for(directory, "Cable Clip")["Clip.pdf"] == ("Cable Clip.pdf", None)


@pytest.mark.parametrize("stem", ["notes-v2", "notes_v2", "notes.v2", "two words"])
def test_every_separator_makes_several_words(library, stem):
    directory = make_model(library, "Home/Clip", files=("clip.stl", f"{stem}.txt"))
    assert plan_for(directory, "Clip")[f"{stem}.txt"] == ("Clip.txt", None)


def test_extension_case_is_ignored(library):
    """Two link files `.webloc` and `.WEBLOC` share the extension: rule as before."""
    directory = make_model(library, "Home/Clip", files=("clip.stl", "first link.webloc", "second link.WEBLOC"))
    names = plan_for(directory, "Clip")
    assert names["first link.webloc"] == ("Clip - first link.webloc", "first link")
    assert names["second link.WEBLOC"] == ("Clip - second link.WEBLOC", "second link")


def test_multi_part_models_are_unchanged(library):
    """Q-131: multi-part models can use part names, so the exception does not apply."""
    directory = make_model(library, "Home/Shelf", files=("left.stl", "right.stl", LINK))
    assert plan_for(directory, "Shelf")[LINK] == (
        "Shelf - gear set for lucky_droid 7 by maker _ Printables.com.webloc",
        "gear set for lucky_droid 7 by maker _ Printables.com")


def test_group_files_are_unchanged(library):
    """A group's own files are never single-part (GRP-16)."""
    directory = make_group(library, "Toys/Droid7")
    (directory / "droid7.3mf").write_bytes(b"3mf")
    (directory / LINK).write_bytes(b"link")
    plan = plan_rename(directory, read_group_record(directory), "Droid7")
    assert {f.old: f.new for f in plan.files}[LINK].startswith("Droid7 - gear set")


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


# --- G-code files named like a model file (GCO-09) ----------------------------------------------------------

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


# --- numbered folders (LIB-14, LIB-05) ----------------------------------------------------------------------

def test_new_spelling_in_a_numbered_folder(second):
    """AC-NAM-27, LIB-14."""
    plan = plan_rename(second, read_sidecar(second), "Cable clip")
    assert not plan.conflicts and plan.new_directory.name == "Cable Clip (2)"


def test_title_of_another_model_is_still_refused(library, second):
    """AC-NAM-27, LIB-16."""
    hook = make_model(library, "Home/Hook", files=("hook.stl",))
    assert plan_rename(hook, read_sidecar(hook), "Cable Clip").conflicts


# --- the preview (LIB-14a) ----------------------------------------------------------------------------------

def test_cad_warning(library):
    """AC-NAM-19."""
    model = make_model(library, "Clip", files=("clip.FCStd",))
    assert mapping(model, "Cable Clip")[2].cad_affected
    model = make_model(library, "Hook", files=("hook.stl",))
    assert not mapping(model, "Big Hook")[2].cad_affected


@pytest.mark.parametrize("name", ["box.scad", "box.f3d"])
def test_rename_warns_for_openscad_and_fusion_files(library, name):
    """AC-NAM-19, LIB-14a."""
    model = make_model(library, "Box", files=(name,))
    assert plan_rename(model, read_sidecar(model), "Big Box").cad_affected


def test_rename_warns_for_step_files(library):
    """FIL-02, OTH-05, LIB-14a: renaming treats STEP as a CAD file."""
    directory = make_model(library, "Workshop/Bracket", files=("bracket.step",))
    plan = plan_rename(directory, read_sidecar(directory), "Angle bracket")
    assert plan.cad_affected


def test_duplicate_new_names(library):
    """AC-NAM-20."""
    model = make_model(library, "Tray", files=("a.stl", "b.stl", "c.3mf"),
                       file_info=parts({"a.stl": "left", "b.stl": "Left", "c.3mf": "x"}))
    plan = mapping(model, "Desk")[2]
    assert len(plan.conflicts) == 1 and "a.stl" in plan.conflicts[0] and "b.stl" in plan.conflicts[0]


def test_new_name_equals_entry_that_is_not_renamed(library):
    """LIB-14."""
    model = make_model(library, "Clip", files=("clip.stl",))
    (model / "Cable Clip.stl").mkdir()
    plan = mapping(model, "Cable Clip")[2]
    assert plan.conflicts and "Cable Clip.stl" in plan.conflicts[0]


def test_folder_exists(library):
    """LIB-14, LIB-16."""
    model = make_model(library, "Home/Clip")
    (library / "Home" / "cable clip").mkdir()
    plan = mapping(model, "Cable Clip")[2]
    assert plan.conflicts and "already exists" in plan.conflicts[0]


def test_change_of_case_is_no_conflict(library):
    """AC-NAM-18."""
    model = make_model(library, "clip", files=("clip.stl",))
    plan = mapping(model, "Clip")[2]
    assert plan.conflicts == [] and plan.changes
    assert plan.new_directory.name == "Clip"


def test_signature_follows_the_plan(library):
    """LIB-14a, INE-08, INE-16."""
    model = make_model(library, "Clip", files=("clip.stl",))
    record = read_sidecar(model)
    first = plan_rename(model, record, "Cable Clip").signature
    assert plan_rename(model, record, "Cable Clip").signature == first
    assert plan_rename(model, record, "Clip Two").signature != first
    (model / "more.stl").write_bytes(b"x")
    assert plan_rename(model, record, "Cable Clip").signature != first


def test_no_changes(library):
    model = make_model(library, "Empty", files=())
    plan = plan_rename(model, read_sidecar(model), "Empty.")
    assert not plan.changes


# --- carrying it out (LIB-14, LIB-16, PRT-02, PRT-05) -------------------------------------------------------

def test_apply(library):
    """AC-NAM-12, LIB-14."""
    model = make_model(library, "Home/Kitchen/Lid rack", id=ID, files=("lid.FCStd", "a.stl", "b.stl", "info.pdf"),
                       file_info={"a.stl": {"part_name": "left", "note": "kept"}, "gone.stl": {"part_name": "gone"}},
                       preview_file="lid.FCStd")
    record = read_sidecar(model)
    record.description = "edited"
    target = apply_rename(plan_rename(model, record, "Pot Lid Rack"), record)
    assert target == library / "Home" / "Kitchen" / "Pot Lid Rack" and not model.exists()
    assert sorted(p.name for p in target.iterdir()) == [
        "3dbutler.json", "Pot Lid Rack - info.pdf", "Pot Lid Rack.FCStd", "a.stl", "b.stl"]
    data = sidecar(target)
    assert data["title"] == "Pot Lid Rack" and data["description"] == "edited" and data["id"] == ID
    assert data["preview_file"] == "Pot Lid Rack.FCStd"
    assert data["file_info"] == {"a.stl": {"part_name": "left", "note": "kept"}, "gone.stl": {"part_name": "gone"},
                                 "Pot Lid Rack.FCStd": {"part_name": "lid"},
                                 "Pot Lid Rack - info.pdf": {"part_name": "info"}}


def test_apply_change_of_case(library):
    """AC-NAM-18."""
    model = make_model(library, "clip", files=("clip.stl",))
    record = read_sidecar(model)
    target = apply_rename(plan_rename(model, record, "Clip"), record)
    assert [p.name for p in library.iterdir()] == ["Clip"]
    assert sorted(p.name for p in target.iterdir()) == ["3dbutler.json", "Clip.stl"]


@pytest.mark.parametrize("failing_call", [1, 2, 3, 4])
def test_failure_restores_everything(library, monkeypatch, failing_call):
    """AC-NAM-20, LIB-16: calls 1-2 first pass, 3-4 second pass; the folder rename comes last."""
    model = make_model(library, "Pen Tray", files=("Pen Tray - a.stl", "Pen Tray - b.stl"))
    before = tree(library)
    calls = []
    real = renaming._rename

    def flaky(source, target):
        calls.append(source)
        if len(calls) == failing_call:
            raise PermissionError(13, "Permission denied")
        real(source, target)

    monkeypatch.setattr(renaming, "_rename", flaky)
    record = read_sidecar(model)
    with pytest.raises(RenameFailed) as caught:
        apply_rename(plan_rename(model, record, "Desk Tray"), record)
    assert "Permission denied" in str(caught.value)
    monkeypatch.setattr(renaming, "_rename", real)
    assert tree(library) == before


def test_folder_rename_failure_restores_files_and_sidecar(library, monkeypatch):
    model = make_model(library, "Pen Tray", files=("Pen Tray - a.stl", "Pen Tray - b.stl"))
    sidecar_before = (model / "3dbutler.json").read_bytes()
    real = renaming._rename

    def fail_on_folder(source, target):
        if source == model:
            raise PermissionError(13, "Permission denied")
        real(source, target)

    monkeypatch.setattr(renaming, "_rename", fail_on_folder)
    record = read_sidecar(model)
    with pytest.raises(RenameFailed):
        apply_rename(plan_rename(model, record, "Desk Tray"), record)
    assert sorted(p.name for p in model.iterdir()) == ["3dbutler.json", "Pen Tray - a.stl", "Pen Tray - b.stl"]
    assert (model / "3dbutler.json").read_bytes() == sidecar_before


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


# --- on the page (LIB-14a) ----------------------------------------------------------------------------------

def test_preview_then_rename(client, library, lid):
    """AC-NAM-19, AC-NAM-12; since step 25b in a dialog (INE-08)."""
    before = snapshot(library)
    text = client.get(save_field(client, f"/models/{ID}", "title", "Pot Lid Rack").json()["preview"]).text
    assert snapshot(library) == before
    assert "lid.FCStd" in text and "Pot Lid Rack.FCStd" in text and "Pot Lid Rack.stl" in text
    assert "CAD documents" in text and "Rename and save" in text
    response = rename_entry(client, f"/models/{ID}", "Pot Lid Rack")
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    target = library / "Home" / "Pot Lid Rack"
    assert sorted(p.name for p in target.iterdir()) == ["3dbutler.json", "Pot Lid Rack.FCStd", "Pot Lid Rack.stl"]
    page = client.get(f"/models/{ID}").text
    assert "<h1>Pot Lid Rack</h1>" in page and str(target) in page
    assert "Pot Lid Rack" in client.get("/").text


def test_title_change_without_name_changes_saves_directly(config_dir, library):
    make_model(library, "Empty", id=ID, files=())
    client = client_for(config_dir, library)
    assert save_field(client, f"/models/{ID}", "title", "Empty.").json() == {"saved": True}
    assert sidecar(library / "Empty")["title"] == "Empty."
