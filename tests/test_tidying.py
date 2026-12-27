"""Tidying file names (specs/areas/file-names.md, TDY-01 to TDY-05, GCO-09)."""

import json
import re

import pytest
from conftest import client_for, make_model, put_model, sidecar
from meshes import gcode

from threedbutler.library import list_files
from threedbutler.renaming import apply_rename
from threedbutler.sidecar import read_sidecar
from threedbutler.tidying import plan_tidy, plan_tidy_file, tidy_names, tidy_offered

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
LINK = "gear set for lucky_droid 7 by maker _ Printables.com.webloc"
CLIP = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e11"


def parts(info):
    return {name: {"part_name": part} for name, part in info.items()}


def tidy_plan(directory):
    return plan_tidy(directory, read_sidecar(directory))


@pytest.fixture
def tray(library):
    return make_model(library, "Home/Pen Tray", id=ID,
                      files=("left.FCStd", "left.stl", "tray v2.stl", "readme.pdf"),
                      file_info=parts({"left.FCStd": "left", "left.stl": "left", "tray v2.stl": "tray"}))


def names(directory):
    return sorted(p.name for p in directory.iterdir())


@pytest.fixture
def gym(library):
    """AC-NAM-13: a single-part model with a long link file, a README and two long-named PDFs."""
    directory = make_model(library, "Toys/Gear Set", id=ID,
                           files=("gear.stl", LINK, "README.txt", "a long name.pdf", "b long name.pdf"))
    return directory


@pytest.fixture
def client(config_dir, library):
    make_model(library, "Toys/Gear Set", id=ID, files=("gear.stl", LINK))
    return client_for(config_dir, library)


def tidied(directory):
    plan = plan_tidy(directory, read_sidecar(directory))
    return {f.old: f.new for f in plan.files}


def file_names(directory):
    return sorted(p.name for p in directory.iterdir() if p.is_file() and p.name != "3dbutler.json")


@pytest.fixture
def second(library):
    make_model(library, "Home/Cable Clip", files=("a.stl",))
    return make_model(library, "Home/Cable Clip (2)", title="Cable Clip", files=("clip.stl",), id=CLIP)


@pytest.fixture
def shelf(library):
    return make_model(library, "Home/Shelf", id=ID, files=("bracket_final2.stl", "shelf.stl", "readme.pdf"),
                      file_info=parts({"bracket_final2.stl": "bracket"}))


def named(pairs):
    return {name: {"part_name": part} for name, part in pairs.items()}


def file_info(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8")).get("file_info", {})


def write(directory, name, text):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(text, encoding="utf-8")
    return directory / name


# --- the whole model (TDY-01 to TDY-03) ---------------------------------------------------------------------

def test_tidy_plan_applies_rename_rules_with_current_title(tray):
    """AC-NAM-22 (TDY-02): other files included; folder and title unchanged."""
    plan = tidy_plan(tray)
    assert {f.old: f.new for f in plan.files} == {
        "left.FCStd": "Pen Tray - left.FCStd", "left.stl": "Pen Tray - left.stl",
        "tray v2.stl": "Pen Tray - tray.stl", "readme.pdf": "Pen Tray - readme.pdf"}
    assert not plan.folder_changed
    assert plan.new_title == "Pen Tray"


def test_tidy_offered_only_when_all_parts_named_and_something_changes(library, tray):
    """AC-NAM-23 (TDY-01)."""
    record = read_sidecar(tray)
    assert tidy_offered(list_files(tray), record, tidy_plan(tray))
    partial = make_model(library, "Home/Shelf", files=("a.stl", "b.stl"), file_info=parts({"a.stl": "a"}))
    assert not tidy_offered(list_files(partial), read_sidecar(partial), tidy_plan(partial))
    tidy = make_model(library, "Home/Hook", files=("Hook - a.stl", "Hook - b.stl"),
                      file_info=parts({"Hook - a.stl": "a", "Hook - b.stl": "b"}))
    assert not tidy_offered(list_files(tidy), read_sidecar(tidy), tidy_plan(tidy))


def test_tidy_offered_for_single_part_model(library):
    """TDY-01: single-part models need no part names."""
    clip = make_model(library, "Home/Clip", files=("clip_v2.stl",))
    assert tidy_offered(list_files(clip), read_sidecar(clip), tidy_plan(clip))


def test_tidy_renames_folder_only_when_it_differs_from_title(library):
    """TDY-02: e.g. adopted folders whose name differs from the title."""
    model = make_model(library, "Home/hook_v2", title="Hook", files=("a.stl",))
    plan = tidy_plan(model)
    assert plan.folder_changed and plan.new_directory.name == "Hook"


def test_tidy_page_and_confirmation(config_dir, library, tray):
    """AC-NAM-22 (TDY-02, TDY-03, LIB-16, PRT-02): nothing renamed before the confirmation."""
    client = client_for(config_dir, library)
    before = names(tray)
    page = client.get(f"/models/{ID}/tidy")
    assert page.status_code == 200
    assert "Pen Tray - readme.pdf" in page.text and "CAD documents" in page.text
    assert names(tray) == before
    signature = re.search(r'name="signature" value="([^"]+)"', page.text).group(1)
    response = client.post(f"/models/{ID}/tidy", data={"signature": signature}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    assert names(tray) == ["3dbutler.json", "Pen Tray - left.FCStd", "Pen Tray - left.stl",
                           "Pen Tray - readme.pdf", "Pen Tray - tray.stl"]
    data = sidecar(tray)
    assert data["title"] == "Pen Tray"
    assert data["file_info"]["Pen Tray - tray.stl"] == {"part_name": "tray"}
    assert data["updated_at"] != "2026-01-01T00:00:00+00:00"


def test_tidy_with_outdated_signature_shows_the_names_again(config_dir, library, tray):
    """TDY-03: only what the user saw is carried out."""
    client = client_for(config_dir, library)
    before = names(tray)
    response = client.post(f"/models/{ID}/tidy", data={"signature": "outdated"})
    assert response.status_code == 409
    assert "Pen Tray - readme.pdf" in response.text
    assert names(tray) == before


def test_edit_page_offers_tidy(config_dir, library, tray):
    """TDY-01, TDY-04."""
    client = client_for(config_dir, library)
    assert f'href="/models/{ID}/tidy"' in client.get(f"/models/{ID}/edit").text


def test_edit_page_without_tidy_when_parts_missing(config_dir, library):
    """AC-NAM-23."""
    make_model(library, "Home/Shelf", id=ID, files=("a.stl", "b.stl"), file_info=parts({"a.stl": "a"}))
    client = client_for(config_dir, library)
    assert f'href="/models/{ID}/tidy"' not in client.get(f"/models/{ID}/edit").text


def test_tidy_gives_the_same_names(gym):
    """AC-NAM-13: tidying with the title unchanged gives the same names with "Gear Set"."""
    plan = plan_tidy(gym, read_sidecar(gym))
    assert {f.old: f.new for f in plan.files}[LINK] == "Gear Set.webloc"
    assert {f.old: f.new for f in plan.files}["README.txt"] == "Gear Set - README.txt"


def test_tidy_offered_with_the_short_name(client, library):
    """AC-NAM-13, TDY-02: "Tidy file names" on the edit page, "Tidy name" in the webloc row with `Gear Set.webloc`."""
    assert f'href="/models/{ID}/tidy"' in client.get(f"/models/{ID}/edit").text
    directory = library / "Toys/Gear Set"
    assert tidy_names(directory, read_sidecar(directory))[LINK] == "Gear Set.webloc"
    assert "Gear Set.webloc" in client.get(f"/models/{ID}").text
    page = client.get(f"/models/{ID}/tidy").text
    marker = 'name="signature" value="'
    start = page.index(marker) + len(marker)
    response = client.post(f"/models/{ID}/tidy", data={"signature": page[start:page.index('"', start)]},
                           follow_redirects=False)
    assert response.status_code == 303
    assert sorted(p.name for p in directory.iterdir()) == ["3dbutler.json", "Gear Set.stl",
                                                           "Gear Set.webloc"]


def test_tidying_leaves_sub_folders(library):
    directory = put_model(library, "Knight", "part one.stl", "Supported/x.stl")
    record = read_sidecar(directory)
    assert tidy_names(directory, record) == {"part one.stl": "Knight.stl"}
    assert [f.old for f in plan_tidy(directory, record).files] == ["part one.stl"]


def test_tidying_keeps_whole_words(library):
    """AC-NAM-26, TDY-02."""
    pen = make_model(library, "Pen", files=("a.stl", "b.stl", "Pencil case.pdf"))
    assert tidied(pen)["Pencil case.pdf"] == "Pen - Pencil case.pdf"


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


def test_number_is_dropped_when_the_name_is_free(library):
    """AC-NAM-27."""
    directory = make_model(library, "Home/Cable Clip (2)", title="Cable Clip", files=("Cable Clip.stl",))
    assert plan_tidy(directory, read_sidecar(directory)).new_directory.name == "Cable Clip"


# --- a single file (TDY-04, TDY-05) -------------------------------------------------------------------------

def test_single_file_plan_changes_only_that_file(shelf):
    """AC-NAM-24 (TDY-04, TDY-05)."""
    plan = plan_tidy_file(shelf, read_sidecar(shelf), "bracket_final2.stl")
    changed = [(f.old, f.new) for f in plan.files if f.changed]
    assert changed == [("bracket_final2.stl", "Shelf - bracket.stl")]
    assert not plan.folder_changed


def test_single_file_plan_for_other_file_without_part_name(shelf):
    """AC-NAM-24: the name TDY-02 would give it."""
    plan = plan_tidy_file(shelf, read_sidecar(shelf), "readme.pdf")
    assert [(f.old, f.new) for f in plan.files if f.changed] == [("readme.pdf", "Shelf - readme.pdf")]


def test_details_page_offers_tidy_name_only_where_it_differs(config_dir, library, shelf):
    """AC-NAM-24 (TDY-04)."""
    (shelf / "bracket_final2.stl").rename(shelf / "Shelf - bracket.stl")
    data = sidecar(shelf)
    data["file_info"] = parts({"Shelf - bracket.stl": "bracket"})
    (shelf / "3dbutler.json").write_text(json.dumps(data), encoding="utf-8")
    client = client_for(config_dir, library)
    page = client.get(f"/models/{ID}").text
    assert 'aria-label="Tidy name of readme.pdf' in page
    assert 'aria-label="Tidy name of Shelf - bracket.stl' not in page


def test_tidy_single_file(config_dir, library, shelf):
    """AC-NAM-24 (TDY-05, LIB-16, PRT-02)."""
    client = client_for(config_dir, library)
    response = client.post(f"/models/{ID}/tidy-file", data={"name": "bracket_final2.stl",
                                                            "new_name": "Shelf - bracket.stl"},
                           follow_redirects=False)
    assert response.status_code == 303
    assert names(shelf) == ["3dbutler.json", "Shelf - bracket.stl", "readme.pdf", "shelf.stl"]
    assert sidecar(shelf)["file_info"] == {"Shelf - bracket.stl": {"part_name": "bracket"}}


def test_tidy_single_file_refused_when_name_changed_meanwhile(config_dir, library, shelf):
    """TDY-05: only the name the user confirmed."""
    client = client_for(config_dir, library)
    response = client.post(f"/models/{ID}/tidy-file", data={"name": "bracket_final2.stl", "new_name": "other.stl"})
    assert response.status_code == 409
    assert "bracket_final2.stl" in names(shelf)


def test_tidy_single_file_conflict(config_dir, library):
    """AC-NAM-25 (TDY-05, LIB-16, PRT-02)."""
    shelf = make_model(library, "Home/Shelf", id=ID, files=("Shelf - Bracket.stl", "b2.stl"),
                       file_info=parts({"b2.stl": "bracket"}))
    client = client_for(config_dir, library)
    response = client.post(f"/models/{ID}/tidy-file", data={"name": "b2.stl", "new_name": "Shelf - bracket.stl"})
    assert response.status_code == 400
    assert "Shelf - Bracket.stl" in response.text
    assert names(shelf) == ["3dbutler.json", "Shelf - Bracket.stl", "b2.stl"]


def test_tidy_single_file_keeps_thumbnail_choice(config_dir, library):
    """AC-NAM-24 (LIB-16, PRT-02)."""
    shelf = make_model(library, "Home/Shelf", id=ID, files=("bracket_final2.stl", "shelf.stl"),
                       file_info=parts({"bracket_final2.stl": "bracket"}), preview_file="bracket_final2.stl")
    client = client_for(config_dir, library)
    client.post(f"/models/{ID}/tidy-file", data={"name": "bracket_final2.stl", "new_name": "Shelf - bracket.stl"})
    assert sidecar(shelf)["preview_file"] == "Shelf - bracket.stl"


def test_tidy_a_single_file_with_a_long_name(client, library):
    """AC-NAM-13 via the per-file "Tidy name"."""
    response = client.post(f"/models/{ID}/tidy-file", data={"name": LINK, "new_name": "Gear Set.webloc"},
                           follow_redirects=False)
    assert response.status_code == 303
    assert (library / "Toys/Gear Set/Gear Set.webloc").is_file()
    assert (library / "Toys/Gear Set/gear.stl").is_file()


# --- G-code files (GCO-09) ----------------------------------------------------------------------------------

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


def test_no_tidy_for_gcode_named_like_another_model_file(library):
    """GCO-09, AC-NAM-28, AC-NAM-29: named like clip.stl."""
    from threedbutler.tidying import tidy_names
    directory = make_model(library, "Desk clip", files=("clip.stl", "holder.stl"))
    write(directory, "Clip.gcode", gcode())
    assert "Clip.gcode" not in tidy_names(directory, read_sidecar(directory))


def test_tidy_for_gcode_otherwise(library):
    """GCO-09, AC-NAM-28, AC-NAM-29: no other file of that name."""
    from threedbutler.tidying import tidy_names
    directory = make_model(library, "Desk clip", files=("clip.stl", "holder.stl"))
    write(directory, "print.gcode", gcode())
    assert tidy_names(directory, read_sidecar(directory))["print.gcode"] == "Desk clip.gcode"
