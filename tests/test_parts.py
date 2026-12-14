"""Step 2g: part names (SPEC-027 PRT-01, PRT-03 to PRT-05, PRT-08, PRT-09; decisions D-1 to D-5)."""

import json

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.editing import ConcurrentChange, fingerprint, update_model
from threedbutler.library import FileCategory, list_files
from threedbutler.parts import (
    InvalidPartNames,
    PartChanges,
    apply_part_changes,
    check_part_names,
    group_by_part,
    is_single_part,
    missing_part_names,
    normalize_part_name,
    orphaned_parts,
    rule_zero_note,
)
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
FIELDS = {"description": "", "source_urls": "", "original_title": "", "creator_name": "", "license": ""}


def sidecar(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))


# --- normalizing and uniqueness (D-1, D-3, PRT-09) ---------------------------------------------

def test_normalize():
    assert normalize_part_name("  left   rear  bracket ") == "left rear bracket"
    assert normalize_part_name("   ") == ""


def test_same_name_on_different_types_is_allowed():
    """PRT-04."""
    assert check_part_names({"left.FCStd": "left", "left.stl": "left"}) == {}


def test_duplicate_ignores_case_of_name_and_extension():
    """PRT-09, D-3."""
    problems = check_part_names({"a.stl": "Left", "b.STL": "left", "c.3mf": "left"})
    assert set(problems) == {"a.stl", "b.STL"}
    assert "b.STL" in problems["a.stl"] and "a.stl" in problems["b.STL"]


def test_duplicate_after_naming_rule():
    """D-3: "a/b" and "a-b" would give the same file name under rule 0."""
    assert set(check_part_names({"x.stl": "a/b", "y.stl": "a-b"})) == {"x.stl", "y.stl"}


def test_unusable_part_name():
    """D-3: a part name that gives no file name is refused."""
    problems = check_part_names({"x.stl": "..."})
    assert "usable" in problems["x.stl"]


def test_empty_names_are_not_duplicates():
    assert check_part_names({"x.stl": "", "y.stl": ""}) == {}


# --- orphaned part names (D-5, PRT-05) -----------------------------------------------------------

def test_orphaned_parts():
    info = {"bracket.stl": {"part_name": "bracket"}, "lid.stl": {"part_name": "lid"},
            "gone.stl": {"other": 1}, "Lid.3mf": {"part_name": "x"}}
    assert orphaned_parts(info, ["lid.stl", "lid.3mf"]) == [("Lid.3mf", "x"), ("bracket.stl", "bracket")]


# --- rule 0 note (D-4, PRT-08) ---------------------------------------------------------------------

def test_missing_part_names_counts_cad_and_printable_only(library):
    model = make_model(library, "Tray", files=("a.FCStd", "a.stl", "info.pdf"))
    files = list_files(model)
    assert missing_part_names(files, {"a.FCStd": "a"}) == (1, 2)
    assert missing_part_names(files, {"a.FCStd": "a", "a.stl": "a"}) == (0, 2)


def test_rule_zero_note():
    """D-4, NFR-11."""
    assert rule_zero_note(0, 0, "Tray") is None
    assert rule_zero_note(1, 2, "Tray") == ("1 CAD or printable file has no part name yet. Renaming the model "
                                            "names files by part name only when all have one.")
    assert rule_zero_note(2, 3, "Tray").startswith("2 CAD or printable files have no part name yet.")
    assert rule_zero_note(0, 3, "Tray") == ("Every CAD and printable file has a part name, so renaming the model "
                                            "will use the pattern “Tray - part name”.")


# --- grouping (D-2, PRT-03) ------------------------------------------------------------------------

def test_group_by_part(library):
    """AC-2, AC-8."""
    model = make_model(library, "Tray", files=("left.stl", "left.FCStd", "Right.3mf", "info.pdf", "z.stl"))
    groups = group_by_part(list_files(model), {"left.stl": "left", "left.FCStd": "left", "Right.3mf": "Right",
                                               "info.pdf": "right"})
    assert [(heading, [f.name for f in files]) for heading, files in groups] == [
        ("left", ["left.FCStd", "left.stl"]),
        ("Right", ["Right.3mf", "info.pdf"]),  # same part, case ignored; spelling of the first file
        ("Without part name", ["z.stl"]),
    ]
    assert [f.category for f in groups[0][1]] == [FileCategory.CAD, FileCategory.PRINTABLE]


# --- applying changes (D-1, D-5) -------------------------------------------------------------------

@pytest.fixture
def tray(library):
    return make_model(library, "Home/Paper Tray", id=ID, files=("left.FCStd", "left.stl", "old.stl", "bracket_v2.stl"),
                      file_info={"old.stl": {"part_name": "old", "note": "kept"}, "bracket.stl": {"part_name": "bracket"},
                                 "gone.stl": {"part_name": "gone"}})


def present(directory):
    return [f.name for f in list_files(directory)]


def test_assign_and_clear(tray):
    """AC-4, D-1: other entries in file_info are kept; an empty field removes the part name."""
    record = read_sidecar(tray)
    apply_part_changes(record, PartChanges(present(tray), {"left.FCStd": " left ", "left.stl": "left", "old.stl": ""}))
    assert record.file_info["left.FCStd"] == {"part_name": "left"}
    assert record.file_info["left.stl"] == {"part_name": "left"}
    assert record.file_info["old.stl"] == {"note": "kept"}
    assert "bracket_v2.stl" not in record.file_info
    assert record.file_info["bracket.stl"] == {"part_name": "bracket"}  # orphan kept by default


def test_entry_without_content_is_removed(library):
    directory = make_model(library, "Clip", files=("clip.stl",), file_info={"clip.stl": {"part_name": "clip"}})
    record = read_sidecar(directory)
    apply_part_changes(record, PartChanges(["clip.stl"], {"clip.stl": ""}))
    assert record.file_info == {}


def test_files_not_present_are_ignored(tray):
    record = read_sidecar(tray)
    apply_part_changes(record, PartChanges(present(tray), {"unknown.stl": "x"}))
    assert "unknown.stl" not in record.file_info


def test_orphan_assign_and_drop(tray):
    """AC-7, D-5."""
    record = read_sidecar(tray)
    apply_part_changes(record, PartChanges(present(tray), {"bracket_v2.stl": ""},
                                           {"bracket.stl": "assign:bracket_v2.stl", "gone.stl": "drop"}))
    assert record.file_info["bracket_v2.stl"] == {"part_name": "bracket"}
    assert "bracket.stl" not in record.file_info and "gone.stl" not in record.file_info


def test_orphan_assign_to_file_with_part_name_is_refused(tray):
    """D-5."""
    record = read_sidecar(tray)
    with pytest.raises(InvalidPartNames) as caught:
        apply_part_changes(record, PartChanges(present(tray), {"bracket_v2.stl": "v2"},
                                               {"bracket.stl": "assign:bracket_v2.stl"}))
    assert "bracket_v2.stl" in caught.value.problems
    assert "already has a part name" in caught.value.problems["bracket_v2.stl"]


def test_orphan_assign_to_unknown_file_is_refused(tray):
    record = read_sidecar(tray)
    with pytest.raises(InvalidPartNames):
        apply_part_changes(record, PartChanges(present(tray), {}, {"bracket.stl": "assign:nothere.stl"}))


def test_assigned_orphan_takes_part_in_uniqueness(tray):
    """D-3: an assigned orphan becomes a normal part name."""
    record = read_sidecar(tray)
    with pytest.raises(InvalidPartNames) as caught:
        apply_part_changes(record, PartChanges(present(tray), {"left.stl": "Bracket", "bracket_v2.stl": ""},
                                               {"bracket.stl": "assign:bracket_v2.stl"}))
    assert set(caught.value.problems) == {"left.stl", "bracket_v2.stl"}


def test_kept_orphan_does_not_count_as_duplicate(tray):
    """D-3."""
    record = read_sidecar(tray)
    apply_part_changes(record, PartChanges(present(tray), {"left.stl": "bracket"}))
    assert record.file_info["left.stl"] == {"part_name": "bracket"}


def test_update_model_with_parts(tray):
    """D-1: saved together with the other fields; invalid input writes nothing."""
    before = (tray / "3dbutler.json").read_bytes()
    with pytest.raises(InvalidPartNames):
        update_model(tray, fingerprint(tray), **FIELDS,
                     parts=PartChanges(present(tray), {"left.stl": "x", "old.stl": "X"}))
    assert (tray / "3dbutler.json").read_bytes() == before
    update_model(tray, fingerprint(tray), **FIELDS, parts=PartChanges(present(tray), {"left.stl": "x"}))
    assert sidecar(tray)["file_info"]["left.stl"] == {"part_name": "x"}


def test_update_model_without_parts_keeps_them(tray):
    update_model(tray, fingerprint(tray), **FIELDS)
    assert sidecar(tray)["file_info"]["old.stl"] == {"part_name": "old", "note": "kept"}


def test_concurrent_change_still_detected(tray):
    """MOD-09."""
    stamp = fingerprint(tray)
    update_model(tray, stamp, **FIELDS)
    with pytest.raises(ConcurrentChange):
        update_model(tray, stamp, **FIELDS, parts=PartChanges(present(tray), {"left.stl": "x"}))


# --- pages -----------------------------------------------------------------------------------------

@pytest.fixture
def client(config_dir, library, tray):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url=BASE)


def form_for(client, **overrides):
    """The edit form as the browser would send it, with the shown values."""
    page = client.get(f"/models/{ID}/edit").text
    marker = 'name="fingerprint" value="'
    start = page.index(marker) + len(marker)
    data = dict(FIELDS, fingerprint=page[start:page.index('"', start)])
    files = ["bracket_v2.stl", "left.FCStd", "left.stl", "old.stl"]
    data["part_file"] = files
    data["part_name"] = [overrides.get("parts", {}).get(name, "old" if name == "old.stl" else "") for name in files]
    if "orphans" in overrides:
        data["orphan"] = list(overrides["orphans"])
        data["orphan_action"] = list(overrides["orphans"].values())
    return data


def test_edit_page_has_part_fields(client):
    """D-1: one field per file, labelled with the file name."""
    page = client.get(f"/models/{ID}/edit").text
    assert 'aria-label="Part name for left.stl"' in page and 'aria-label="Part name for left.FCStd"' in page
    assert 'name="part_file" value="old.stl"' in page
    assert 'value="old"' in page


def test_edit_page_shows_rule_zero_note(client):
    """D-4."""
    page = client.get(f"/models/{ID}/edit").text
    assert "3 CAD or printable files have no part name yet." in page


def test_edit_page_offers_orphan_actions(client):
    """D-5."""
    page = client.get(f"/models/{ID}/edit").text
    assert 'aria-label="What to do with bracket (was bracket.stl)"' in page
    assert 'value="assign:bracket_v2.stl"' in page and 'value="drop"' in page


def test_save_part_names(client, tray):
    """AC-4."""
    data = form_for(client, parts={"left.FCStd": "left", "left.stl": "left"})
    response = client.post(f"/models/{ID}/edit", data=data, follow_redirects=False)
    assert response.status_code == 303
    info = sidecar(tray)["file_info"]
    assert info["left.FCStd"] == {"part_name": "left"} and info["left.stl"] == {"part_name": "left"}
    page = client.get(f"/models/{ID}").text
    assert "<th>Part</th>" in page and "<td>left</td>" in page


def test_duplicate_is_refused_on_save(client, tray):
    """AC-5."""
    before = (tray / "3dbutler.json").read_bytes()
    data = form_for(client, parts={"left.stl": "Old"})
    response = client.post(f"/models/{ID}/edit", data=data)
    assert response.status_code == 400
    assert (tray / "3dbutler.json").read_bytes() == before
    assert 'role="alert"' in response.text and "old.stl" in response.text
    assert 'value="Old"' in response.text  # typed input is kept
    assert response.text.count('aria-invalid="true"') == 2


def test_orphan_assignment_via_form(client, tray):
    """AC-7."""
    data = form_for(client, orphans={"bracket.stl": "assign:bracket_v2.stl", "gone.stl": "drop"})
    assert client.post(f"/models/{ID}/edit", data=data, follow_redirects=False).status_code == 303
    info = sidecar(tray)["file_info"]
    assert info["bracket_v2.stl"] == {"part_name": "bracket"}
    assert "bracket.stl" not in info and "gone.stl" not in info


def test_details_show_orphans(client):
    """AC-3, D-5."""
    page = client.get(f"/models/{ID}").text
    assert "Orphaned part names" in page
    assert "bracket (was bracket.stl)" in page and "gone (was gone.stl)" in page


def test_details_without_orphans(client, tray, library):
    directory = make_model(library, "Clip", files=("clip.stl",), file_info={"clip.stl": {"part_name": "c"}})
    client.post("/rescan")
    model_id = sidecar(directory)["id"]
    assert "Orphaned part names" not in client.get(f"/models/{model_id}").text


def test_group_by_part_on_details(client):
    """AC-8, D-2."""
    client.post(f"/models/{ID}/edit", data=form_for(client, parts={"left.FCStd": "left", "left.stl": "left"}))
    page = client.get(f"/models/{ID}?group=part").text
    assert page.count('class="group-row"') == 3
    assert page.index(">left · 2<") < page.index(">old · 1<") < page.index(">Without part name · 1<")
    assert 'href="?group=part" aria-current="true"' in page
    default = client.get(f"/models/{ID}").text
    assert ">CAD files · 1<" in default and 'href="?group=type" aria-current="true"' in default


def test_group_choice_hidden_without_part_names(client, library):
    directory = make_model(library, "Clip", files=("clip.stl",))
    client.post("/rescan")
    page = client.get(f"/models/{sidecar(directory)['id']}?group=part").text
    assert "Group by" not in page
    assert ">Printable files · 1<" in page


# --- single-part models (PRT-11, D-6) ---------------------------------------------------------------

@pytest.mark.parametrize(("files", "single"), [
    (("clip.stl",), True),
    (("clip.stl", "clip.3MF"), True),
    (("clip.FCStd", "clip.stl", "info.pdf"), True),
    (("clip.FCStd",), True),
    (("info.pdf",), True),
    (("a.stl", "b.STL"), False),
    (("a.FCStd", "b.fcstd"), False),
    (("a.FCStd", "b.FCStd", "tray.stl"), False),
])
def test_is_single_part(library, files, single):
    """AC-9, Q-094, Q-098."""
    assert is_single_part(list_files(make_model(library, "Clip", files=files))) is single


@pytest.fixture
def clip(library, config_dir):
    directory = make_model(library, "Clip", id=ID, files=("clip.stl", "clip.3mf"),
                           file_info={"clip.stl": {"part_name": "body"}, "gone.stl": {"part_name": "gone"}})
    save_settings(config_dir, Settings(library))
    return directory


def test_single_part_edit_page(clip, config_dir):
    """AC-10, D-6: no part-name fields; a note about renaming instead."""
    page = TestClient(create_app(config_dir), base_url=BASE).get(f"/models/{ID}/edit").text
    assert 'name="part_name"' not in page and 'name="orphan_action"' not in page
    assert ("This model has a single part, so renaming the model names its CAD and printable files "
            "“Clip.&lt;extension&gt;”." in page)


def test_no_note_without_cad_or_printable_files(library, config_dir):
    """D-6."""
    make_model(library, "Notes", id=ID, files=("info.pdf",))
    save_settings(config_dir, Settings(library))
    page = TestClient(create_app(config_dir), base_url=BASE).get(f"/models/{ID}/edit").text
    assert "single part" not in page and 'name="part_name"' not in page


def test_single_part_details_page(clip, config_dir):
    """AC-10, D-6: no Part column, no grouping choice, no orphaned part names."""
    client = TestClient(create_app(config_dir), base_url=BASE)
    for address in (f"/models/{ID}", f"/models/{ID}?group=part"):
        page = client.get(address).text
        assert "<th>Part</th>" not in page and "Group by" not in page and "Orphaned part names" not in page
        assert ">Printable files · 2<" in page


def test_single_part_save_keeps_file_info(clip, config_dir):
    """AC-10: saving the edit page leaves stored part names untouched."""
    client = TestClient(create_app(config_dir), base_url=BASE)
    page = client.get(f"/models/{ID}/edit").text
    marker = 'name="fingerprint" value="'
    start = page.index(marker) + len(marker)
    data = dict(FIELDS, fingerprint=page[start:page.index('"', start)], part_file=["clip.stl"], part_name=[""])
    assert client.post(f"/models/{ID}/edit", data=data, follow_redirects=False).status_code == 303
    assert sidecar(clip)["file_info"] == {"clip.stl": {"part_name": "body"}, "gone.stl": {"part_name": "gone"}}
