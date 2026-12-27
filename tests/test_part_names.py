"""Part names: entering and keeping them (specs/areas/file-names.md, PRT-01 to PRT-11, SUB-03)."""

import json
import re

import pytest
from conftest import SIDECAR, client_for, make_model, put, put_model, sidecar

from threedbutler import library as library_module
from threedbutler.editing import ConcurrentChange, change_field, change_part_names, fingerprint
from threedbutler.library import FileCategory, Library, list_files
from threedbutler.parts import (
    InvalidPartNames,
    PartChanges,
    apply_part_changes,
    check_part_names,
    group_by_part,
    is_single_part,
    missing_part_names,
    normalize_part_name,
    rule_zero_note,
)
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
OLD = "2026-01-01T00:00:00+00:00"
CLIP = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e11"


@pytest.fixture
def tray(library):
    return make_model(library, "Home/Pen Tray", id=ID, files=("left.FCStd", "left.stl", "old.stl", "bracket_v2.stl"),
                      file_info={"old.stl": {"part_name": "old", "note": "kept"}, "bracket.stl": {"part_name": "bracket"},
                                 "gone.stl": {"part_name": "gone"}})


def present(directory):
    return [f.name for f in list_files(directory)]


@pytest.fixture
def client(config_dir, library, tray):
    return client_for(config_dir, library)


def form_for(client, **overrides):
    """The edit form as the browser would send it, with the shown values."""
    page = client.get(f"/models/{ID}/edit").text
    marker = 'name="fingerprint" value="'
    start = page.index(marker) + len(marker)
    data = {"fingerprint": page[start:page.index('"', start)]}
    files = ["bracket_v2.stl", "left.FCStd", "left.stl", "old.stl"]
    data["part_file"] = files
    data["part_name"] = [overrides.get("parts", {}).get(name, "old" if name == "old.stl" else "") for name in files]
    return data


@pytest.fixture
def clip(library, config_dir):
    directory = make_model(library, "Clip", id=ID, files=("clip.stl", "clip.3mf"),
                           file_info={"clip.stl": {"part_name": "body"}, "gone.stl": {"part_name": "gone"}})
    save_settings(config_dir, Settings(library))
    return directory


def parts_of(directory):
    return {name: info.get("part_name") for name, info in read_sidecar(directory).file_info.items()}


def named(pairs):
    return {name: {"part_name": part} for name, part in pairs.items()}


def file_info(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8")).get("file_info", {})


# --- normalizing and uniqueness (PRT-01, PRT-09) ------------------------------------------------------------

def test_normalize():
    assert normalize_part_name("  left   rear  bracket ") == "left rear bracket"
    assert normalize_part_name("   ") == ""


def test_same_name_on_different_types_is_allowed():
    """PRT-04."""
    assert check_part_names({"left.FCStd": "left", "left.stl": "left"}) == {}


def test_duplicate_ignores_case_of_name_and_extension():
    """PRT-09."""
    problems = check_part_names({"a.stl": "Left", "b.STL": "left", "c.3mf": "left"})
    assert set(problems) == {"a.stl", "b.STL"}
    assert "b.STL" in problems["a.stl"] and "a.stl" in problems["b.STL"]


def test_duplicate_after_naming_rule():
    """PRT-09: "a/b" and "a-b" would give the same file name under LIB-14."""
    assert set(check_part_names({"x.stl": "a/b", "y.stl": "a-b"})) == {"x.stl", "y.stl"}


def test_unusable_part_name():
    """PRT-09: a part name that gives no file name is refused."""
    problems = check_part_names({"x.stl": "..."})
    assert "usable" in problems["x.stl"]


def test_empty_names_are_not_duplicates():
    assert check_part_names({"x.stl": "", "y.stl": ""}) == {}


# --- the note on part names (PRT-08) -----------------------------------------------------------------------------------

def test_missing_part_names_counts_cad_and_printable_only(library):
    model = make_model(library, "Tray", files=("a.FCStd", "a.stl", "info.pdf"))
    files = list_files(model)
    assert missing_part_names(files, {"a.FCStd": "a"}) == (1, 2)
    assert missing_part_names(files, {"a.FCStd": "a", "a.stl": "a"}) == (0, 2)


def test_note_about_missing_part_names():
    """PRT-08, NFR-11."""
    assert rule_zero_note(0, 0, "Tray") is None
    assert rule_zero_note(1, 2, "Tray") == ("1 CAD or printable file has no part name yet. Renaming the model "
                                            "names files by part name only when all have one.")
    assert rule_zero_note(2, 3, "Tray").startswith("2 CAD or printable files have no part name yet.")
    assert rule_zero_note(0, 3, "Tray") == ("Every CAD and printable file has a part name, so renaming the model "
                                            "will use the pattern “Tray - part name”.")


# --- grouping (PRT-03) --------------------------------------------------------------------------------------

def test_group_by_part(library):
    """AC-NAM-01."""
    model = make_model(library, "Tray", files=("left.stl", "left.FCStd", "Right.3mf", "info.pdf", "z.stl"))
    groups = group_by_part(list_files(model), {"left.stl": "left", "left.FCStd": "left", "Right.3mf": "Right",
                                               "info.pdf": "right"})
    assert [(heading, [f.name for f in files]) for heading, files in groups] == [
        ("left", ["left.FCStd", "left.stl"]),
        ("Right", ["Right.3mf", "info.pdf"]),  # same part, case ignored; spelling of the first file
        ("Without part name", ["z.stl"]),
    ]
    assert [f.category for f in groups[0][1]] == [FileCategory.CAD, FileCategory.PRINTABLE]


# --- applying changes (PRT-01, PRT-05) ----------------------------------------------------------------------

def test_assign_and_clear(tray):
    """AC-NAM-01, PRT-01: other entries in file_info are kept; an empty field removes the part name."""
    record = read_sidecar(tray)
    apply_part_changes(record, PartChanges(present(tray), {"left.FCStd": " left ", "left.stl": "left", "old.stl": ""}))
    assert record.file_info["left.FCStd"] == {"part_name": "left"}
    assert record.file_info["left.stl"] == {"part_name": "left"}
    assert record.file_info["old.stl"] == {"note": "kept"}
    assert "bracket_v2.stl" not in record.file_info
    assert record.file_info["bracket.stl"] == {"part_name": "bracket"}  # kept while the file is missing (PRT-05)


def test_entry_without_content_is_removed(library):
    directory = make_model(library, "Clip", files=("clip.stl",), file_info={"clip.stl": {"part_name": "clip"}})
    record = read_sidecar(directory)
    apply_part_changes(record, PartChanges(["clip.stl"], {"clip.stl": ""}))
    assert record.file_info == {}


def test_files_not_present_are_ignored(tray):
    record = read_sidecar(tray)
    apply_part_changes(record, PartChanges(present(tray), {"unknown.stl": "x"}))
    assert "unknown.stl" not in record.file_info


def test_part_name_of_a_missing_file_does_not_count_as_duplicate(tray):
    """PRT-09."""
    record = read_sidecar(tray)
    apply_part_changes(record, PartChanges(present(tray), {"left.stl": "bracket"}))
    assert record.file_info["left.stl"] == {"part_name": "bracket"}


def test_change_part_names(tray):
    """PRT-01: saved together with the other fields; invalid input writes nothing."""
    before = (tray / "3dbutler.json").read_bytes()
    with pytest.raises(InvalidPartNames):
        change_part_names(tray, fingerprint(tray), PartChanges(present(tray), {"left.stl": "x", "old.stl": "X"}))
    assert (tray / "3dbutler.json").read_bytes() == before
    change_part_names(tray, fingerprint(tray), PartChanges(present(tray), {"left.stl": "x"}))
    assert sidecar(tray)["file_info"]["left.stl"] == {"part_name": "x"}


def test_other_changes_keep_part_names(tray):
    change_field(tray, fingerprint(tray), "license", "CC0")
    assert sidecar(tray)["file_info"]["old.stl"] == {"part_name": "old", "note": "kept"}


def test_concurrent_change_still_detected(tray):
    """MOD-09."""
    stamp = fingerprint(tray)
    change_field(tray, stamp, "license", "CC0")
    with pytest.raises(ConcurrentChange):
        change_part_names(tray, stamp, PartChanges(present(tray), {"left.stl": "x"}))


# --- pages --------------------------------------------------------------------------------------------------

def test_edit_page_has_part_fields(client):
    """PRT-01: one field per file, labelled with the file name."""
    page = client.get(f"/models/{ID}/edit").text
    assert 'aria-label="Part name for left.stl"' in page and 'aria-label="Part name for left.FCStd"' in page
    assert 'name="part_file" value="old.stl"' in page
    assert 'value="old"' in page


def test_edit_page_shows_the_note_about_part_names(client):
    """PRT-08."""
    page = client.get(f"/models/{ID}/edit").text
    assert "3 CAD or printable files have no part name yet." in page


def test_save_part_names(client, tray):
    """AC-NAM-01."""
    data = form_for(client, parts={"left.FCStd": "left", "left.stl": "left"})
    response = client.post(f"/models/{ID}/edit", data=data, follow_redirects=False)
    assert response.status_code == 303
    info = sidecar(tray)["file_info"]
    assert info["left.FCStd"] == {"part_name": "left"} and info["left.stl"] == {"part_name": "left"}
    page = client.get(f"/models/{ID}").text
    assert "<th>Part</th>" in page and "<td>left</td>" in page


def test_duplicate_is_refused_on_save(client, tray):
    """AC-NAM-02."""
    before = (tray / "3dbutler.json").read_bytes()
    data = form_for(client, parts={"left.stl": "Old"})
    response = client.post(f"/models/{ID}/edit", data=data)
    assert response.status_code == 400
    assert (tray / "3dbutler.json").read_bytes() == before
    assert 'role="alert"' in response.text and "old.stl" in response.text
    assert 'value="Old"' in response.text  # typed input is kept
    assert response.text.count('aria-invalid="true"') == 2


def test_group_by_part_on_details(client):
    """AC-NAM-01, PRT-03."""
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


# --- single-part models (PRT-11) ----------------------------------------------------------------------------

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
    """AC-NAM-03, Q-094, Q-098."""
    assert is_single_part(list_files(make_model(library, "Clip", files=files))) is single


def test_single_part_edit_page(clip, config_dir):
    """AC-NAM-04, PRT-11: no part-name fields, and no note about renaming (INE-09)."""
    page = client_for(config_dir).get(f"/models/{ID}/edit").text
    assert 'name="part_name"' not in page
    assert "single part" not in page and "renaming the model" not in page.lower()


def test_single_part_details_page(clip, config_dir):
    """AC-NAM-04, PRT-11: no Part column, no grouping choice."""
    client = client_for(config_dir)
    for address in (f"/models/{ID}", f"/models/{ID}?group=part"):
        page = client.get(address).text
        assert "<th>Part</th>" not in page and "Group by" not in page
        assert ">Printable files · 2<" in page


def test_single_part_save_keeps_file_info(clip, config_dir):
    """AC-NAM-04: saving the edit page leaves stored part names untouched."""
    client = client_for(config_dir)
    page = client.get(f"/models/{ID}/edit").text
    marker = 'name="fingerprint" value="'
    start = page.index(marker) + len(marker)
    data = {"fingerprint": page[start:page.index('"', start)], "part_file": ["clip.stl"], "part_name": [""]}
    assert client.post(f"/models/{ID}/edit", data=data, follow_redirects=False).status_code == 303
    assert sidecar(clip)["file_info"] == {"clip.stl": {"part_name": "body"}, "gone.stl": {"part_name": "gone"}}


# --- files in sub-folders (SUB-03, PRT-09, PRT-11) ----------------------------------------------------------

def test_adoption_sets_the_part_names(library):
    """SUB-03, Q-330."""
    put(library / "Lamp", "lamp.stl", "images/a.png", "images/raw/b.png")
    report = Library(library).refresh(adopt=True)
    assert parts_of(library / "Lamp") == {"images/a.png": "images", "images/raw/b.png": "images / raw"}
    assert len(report.adopted) == 1 and report.gained == []


def test_existing_model_gains_the_files_of_a_sub_folder(library):
    """AC-ADD-04, AC-NAM-06."""
    directory = put_model(library, "Knight", "knight.stl", "Base/base.stl", updated_at=OLD,
                      file_info={"knight.stl": {"part_name": "body"}})
    index = Library(library)
    assert index.problems == [] and "Base/base.stl" not in parts_of(directory)  # reading writes nothing (LIB-12)
    report = index.refresh(adopt=True)
    assert report.gained == ["Knight"] and report.anything
    assert parts_of(directory) == {"knight.stl": "body", "Base/base.stl": "Base"}
    assert read_sidecar(directory).updated_at == OLD
    assert index.models[0].record.file_info["Base/base.stl"] == {"part_name": "Base"}
    before = (directory / SIDECAR).read_bytes()
    assert not index.refresh(adopt=True).anything and (directory / SIDECAR).read_bytes() == before


def test_only_model_files_count_as_gained(library):
    put_model(library, "Lamp", "lamp.stl", "images/a.png")
    index = Library(library)
    assert index.refresh(adopt=True).gained == []
    assert parts_of(library / "Lamp") == {"images/a.png": "images"}


def test_part_names_are_never_overwritten_and_other_entries_kept(library):
    directory = put_model(library, "Knight", "knight.stl", "Base/a.stl", "Base/b.stl",
                      file_info={"Base/a.stl": {"part_name": "round"}, "Base/b.stl": {"note": 1}})
    Library(library).refresh(adopt=True)
    info = read_sidecar(directory).file_info
    assert info["Base/a.stl"] == {"part_name": "round"} and info["Base/b.stl"] == {"note": 1, "part_name": "Base"}


def test_a_record_that_cannot_be_written_is_not_reported(library, monkeypatch):
    put_model(library, "Knight", "knight.stl", "Base/base.stl")
    index = Library(library)
    monkeypatch.setattr(library_module, "write_sidecar", lambda *a: (_ for _ in ()).throw(OSError(30, "Read-only")))
    assert index.refresh(adopt=True).gained == []


def test_changing_and_clearing_a_part_name(library, config_dir):
    """AC-NAM-05, SUB-03: a cleared name is not filled in again."""
    directory = put_model(library, "Knight", "knight.stl", "Base/a.stl", "Base/b.stl", id=ID)
    web = client_for(config_dir, library)
    web.post("/rescan", data={"next": "/"})
    page = web.get(f"/models/{ID}/edit").text
    stamp = re.search(r'name="fingerprint" value="([^"]+)"', page).group(1)
    data = {"fingerprint": stamp, "part_file": ["knight.stl", "Base/a.stl", "Base/b.stl"],
            "part_name": ["", "", "Print this"]}
    assert web.post(f"/models/{ID}/edit", data=data, follow_redirects=False).status_code == 303
    web.post("/rescan", data={"next": "/"})
    assert parts_of(directory) == {"Base/a.stl": "", "Base/b.stl": "Print this"}


def test_sub_folder_files_may_share_a_part_name(library, config_dir):
    """AC-NAM-02, AC-NAM-09, PRT-09: but files directly in the folder may not."""
    put_model(library, "Knight", "a.stl", "b.stl", "Base/a.stl", "Base/b.stl", id=ID)
    web = client_for(config_dir, library)
    files = ["a.stl", "b.stl", "Base/a.stl", "Base/b.stl"]

    def save(*typed):
        stamp = re.search(r'name="fingerprint" value="([^"]+)"', web.get(f"/models/{ID}/edit").text).group(1)
        return web.post(f"/models/{ID}/edit", follow_redirects=False, data={
            "fingerprint": stamp, "part_file": files, "part_name": list(typed)}).status_code

    assert save("Base", "arm", "Base", "Base") == 303
    assert save("arm", "arm", "Base", "Base") == 400


def test_parts_are_shown_though_every_type_occurs_once(library, config_dir):
    """AC-NAM-03."""
    put_model(library, "Box", "box.3mf", "Lid/lid.stl", id=ID, file_info={"Lid/lid.stl": {"part_name": "Lid"}})
    web = client_for(config_dir, library)
    page = web.get(f"/models/{ID}").text
    assert '<td><span title="Lid/lid.stl">lid.stl</span></td><td>Lid</td>' in page
    edit = web.get(f"/models/{ID}/edit").text
    assert 'value="Lid"' in edit and "files in sub-folders keep their names" in edit.lower()


# --- part names of missing files (PRT-05) -------------------------------------------------------------------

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
