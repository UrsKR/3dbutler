"""Step 2i: renaming a model with its folder and files (SPEC-001 LIB-14, LIB-14a, LIB-16; SPEC-006 DET-05,
DET-05a; SPEC-027 PRT-02, PRT-07, PRT-10; decisions D-1 to D-6 of SPEC-001)."""

import json

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import renaming
from threedbutler.renaming import RenameFailed, apply_rename, plan_rename
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
FIELDS = {"description": "", "source_urls": "", "creator_name": "", "license": ""}


def sidecar(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))


def contents(root):
    """Names and file contents below root (renaming changes folder times, so snapshot() does not fit)."""
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in sorted(root.rglob("*"))}


def parts(info):
    return {name: {"part_name": part} for name, part in info.items()}


def mapping(directory, title):
    plan = plan_rename(directory, read_sidecar(directory), title)
    return {f.old: f.new for f in plan.files}, {f.new: f.part_after for f in plan.files}, plan


# --- rules (LIB-14, PRT-07, PRT-10, D-2, D-3) ----------------------------------------------------

def test_rule_one_and_two(library):
    """SPEC-001 AC-13."""
    model = make_model(library, "Pen Tray", files=("Tray.3mf", "Pen Tray - left.stl", "Pen Tray - right.stl",
                                                     "bracket.stl"))
    names, part_names, _ = mapping(model, "Desk Tray")
    assert names == {"Tray.3mf": "Desk Tray.3mf", "Pen Tray - left.stl": "Desk Tray - left.stl",
                     "Pen Tray - right.stl": "Desk Tray - right.stl", "bracket.stl": "bracket.stl"}
    assert part_names["Desk Tray.3mf"] == "Tray"  # rule 1 keeps the old name (PRT-10)
    assert part_names["Desk Tray - left.stl"] is None  # rule 2 creates no part name (D-3)


def test_single_part_model(library):
    """AC-14 (changed), Q-096, Q-097."""
    model = make_model(library, "Clip", files=("clip_v2.FCStd", "info.pdf"))
    names, part_names, _ = mapping(model, "Cable Clip")
    assert names == {"clip_v2.FCStd": "Cable Clip.FCStd", "info.pdf": "Cable Clip - info.pdf"}
    assert part_names == {"Cable Clip.FCStd": None, "Cable Clip - info.pdf": "info"}


def test_rule_one_stores_part_name_in_multi_part_model(library):
    """AC-19."""
    model = make_model(library, "Clip", files=("clip_v2.FCStd", "a.stl", "b.stl"))
    names, part_names, _ = mapping(model, "Cable Clip")
    assert names == {"clip_v2.FCStd": "Cable Clip.FCStd", "a.stl": "a.stl", "b.stl": "b.stl"}
    assert part_names["Cable Clip.FCStd"] == "clip_v2"


def test_rule_one_no_part_name_when_old_name_is_old_title(library):
    """AC-19, D-2: case ignored."""
    model = make_model(library, "Clip", files=("clip.FCStd", "a.stl", "b.stl"))
    _, part_names, _ = mapping(model, "Cable Clip")
    assert part_names["Cable Clip.FCStd"] is None


def test_rule_one_keeps_existing_part_name(library):
    model = make_model(library, "Clip", files=("x.FCStd", "a.stl", "b.stl"), file_info=parts({"x.FCStd": "body"}))
    _, part_names, _ = mapping(model, "Cable Clip")
    assert part_names["Cable Clip.FCStd"] == "body"


def test_rule_zero(library):
    """AC-16, PRT-07."""
    model = make_model(library, "Pen Tray", files=("a.stl", "b.stl", "c.FCStd"),
                       file_info=parts({"a.stl": "left", "b.stl": "right", "c.FCStd": "left"}))
    names, part_names, _ = mapping(model, "Desk Tray")
    assert names == {"a.stl": "Desk Tray - left.stl", "b.stl": "Desk Tray - right.stl", "c.FCStd": "Desk Tray - left.FCStd"}
    assert part_names["Desk Tray - left.stl"] == "left"


def test_rule_zero_not_for_single_part(library):
    """LIB-14: single-part models use rules 1 and 2."""
    model = make_model(library, "Clip", files=("a.stl", "a.3mf"), file_info=parts({"a.stl": "x", "a.3mf": "y"}))
    names, _, _ = mapping(model, "Cable Clip")
    assert names == {"a.stl": "Cable Clip.stl", "a.3mf": "Cable Clip.3mf"}


def test_other_files(library):
    """AC-18."""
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
    """LIB-14 "for all files", D-2: the old title also matches after the naming rule."""
    model = make_model(library, "Box", title="Box: 10/15", files=("Box- 10-15 - a.STL", "Box- 10-15 - b.STL"))
    names, _, _ = mapping(model, "Bin: 5|5")
    assert names == {"Box- 10-15 - a.STL": "Bin- 5-5 - a.STL", "Box- 10-15 - b.STL": "Bin- 5-5 - b.STL"}


def test_folder_name(library):
    """AC-6."""
    model = make_model(library, "Home/Kitchen/Lid rack")
    plan = plan_rename(model, read_sidecar(model), "Pot: Lid Rack")
    assert plan.new_directory == library / "Home" / "Kitchen" / "Pot- Lid Rack"


def test_hidden_files_are_not_renamed(library):
    model = make_model(library, "Clip", files=("clip.stl", ".notes"))
    names, _, _ = mapping(model, "Cable Clip")
    assert names == {"clip.stl": "Cable Clip.stl"}


# --- preview (LIB-14a, D-1, D-4) -----------------------------------------------------------------

def test_cad_warning(library):
    """AC-15."""
    model = make_model(library, "Clip", files=("clip.FCStd",))
    assert mapping(model, "Cable Clip")[2].cad_affected
    model = make_model(library, "Hook", files=("hook.stl",))
    assert not mapping(model, "Big Hook")[2].cad_affected


def test_duplicate_new_names(library):
    """AC-17."""
    model = make_model(library, "Tray", files=("a.stl", "b.stl", "c.3mf"),
                       file_info=parts({"a.stl": "left", "b.stl": "Left", "c.3mf": "x"}))
    plan = mapping(model, "Desk")[2]
    assert len(plan.conflicts) == 1 and "a.stl" in plan.conflicts[0] and "b.stl" in plan.conflicts[0]


def test_new_name_equals_entry_that_is_not_renamed(library):
    """D-4."""
    model = make_model(library, "Clip", files=("clip.stl",))
    (model / "Cable Clip.stl").mkdir()
    plan = mapping(model, "Cable Clip")[2]
    assert plan.conflicts and "Cable Clip.stl" in plan.conflicts[0]


def test_folder_exists(library):
    """D-4, LIB-16."""
    model = make_model(library, "Home/Clip")
    (library / "Home" / "cable clip").mkdir()
    plan = mapping(model, "Cable Clip")[2]
    assert plan.conflicts and "already exists" in plan.conflicts[0]


def test_change_of_case_is_no_conflict(library):
    """AC-22."""
    model = make_model(library, "clip", files=("clip.stl",))
    plan = mapping(model, "Clip")[2]
    assert plan.conflicts == [] and plan.changes
    assert plan.new_directory.name == "Clip"


def test_signature_follows_the_plan(library):
    """D-1."""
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


# --- carrying out (LIB-14, LIB-16, PRT-02, D-5, D-6) ---------------------------------------------

def test_apply(library):
    """AC-6, D-6."""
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
    """AC-22."""
    model = make_model(library, "clip", files=("clip.stl",))
    record = read_sidecar(model)
    target = apply_rename(plan_rename(model, record, "Clip"), record)
    assert [p.name for p in library.iterdir()] == ["Clip"]
    assert sorted(p.name for p in target.iterdir()) == ["3dbutler.json", "Clip.stl"]


@pytest.mark.parametrize("failing_call", [1, 2, 3, 4])
def test_failure_restores_everything(library, monkeypatch, failing_call):
    """AC-21, D-5: calls 1-2 first pass, 3-4 second pass; the folder rename comes last."""
    model = make_model(library, "Pen Tray", files=("Pen Tray - a.stl", "Pen Tray - b.stl"))
    before = contents(library)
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
    assert contents(library) == before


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


# --- pages (DET-05, DET-05a, D-1) ----------------------------------------------------------------

@pytest.fixture
def lid(library):
    return make_model(library, "Home/Lid rack", id=ID, files=("lid.FCStd", "lid.stl"))


@pytest.fixture
def client(config_dir, library, lid):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url=BASE)


def edit_form(client, **changes):
    page = client.get(f"/models/{ID}/edit").text
    marker = 'name="fingerprint" value="'
    start = page.index(marker) + len(marker)
    data = dict(FIELDS, title="Lid rack", fingerprint=page[start:page.index('"', start)])
    data.update(changes)
    return data


def signature_of(page):
    marker = 'name="rename_signature" value="'
    start = page.index(marker) + len(marker)
    return page[start:page.index('"', start)]


def test_edit_page_has_title(client):
    """DET-05."""
    assert 'id="title" name="title" value="Lid rack"' in client.get(f"/models/{ID}/edit").text


def test_preview_then_rename(client, library, lid):
    """AC-20, AC-6, AC-15."""
    before = snapshot(library)
    data = edit_form(client, title="Pot Lid Rack")
    preview = client.post(f"/models/{ID}/edit", data=data)
    assert preview.status_code == 200 and snapshot(library) == before
    text = preview.text
    assert "lid.FCStd" in text and "Pot Lid Rack.FCStd" in text and "Pot Lid Rack.stl" in text
    assert "CAD documents" in text and "Rename and save" in text
    assert 'value="Pot Lid Rack"' in text and 'data-dirty="true"' in text
    response = client.post(f"/models/{ID}/edit", data=dict(data, rename_signature=signature_of(text)),
                           follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    target = library / "Home" / "Pot Lid Rack"
    assert sorted(p.name for p in target.iterdir()) == ["3dbutler.json", "Pot Lid Rack.FCStd", "Pot Lid Rack.stl"]
    page = client.get(f"/models/{ID}").text
    assert "<h1>Pot Lid Rack</h1>" in page and str(target) in page
    assert "Pot Lid Rack" in client.get("/").text


def test_changed_input_shows_a_new_preview(client, library):
    """AC-20: a different title after the preview gives a new preview, nothing is renamed."""
    data = edit_form(client, title="Pot Lid Rack")
    signature = signature_of(client.post(f"/models/{ID}/edit", data=data).text)
    before = snapshot(library)
    again = client.post(f"/models/{ID}/edit", data=dict(data, title="Pan Lid Rack", rename_signature=signature))
    assert again.status_code == 200 and "Pan Lid Rack.stl" in again.text
    assert snapshot(library) == before


def test_conflict_is_refused(client, library):
    """AC-17, D-4."""
    (library / "Home" / "Pot Lid Rack").mkdir()
    data = edit_form(client, title="Pot Lid Rack")
    response = client.post(f"/models/{ID}/edit", data=data)
    assert response.status_code == 400 and 'role="alert"' in response.text and "already exists" in response.text
    assert "Rename and save" not in response.text
    assert (library / "Home" / "Lid rack").is_dir()


def test_empty_title(client):
    """MOD-02."""
    response = client.post(f"/models/{ID}/edit", data=edit_form(client, title="  "))
    assert response.status_code == 400 and "needs a title" in response.text


def test_title_change_without_name_changes_saves_directly(config_dir, library):
    make_model(library, "Empty", id=ID, files=())
    save_settings(config_dir, Settings(library))
    client = TestClient(create_app(config_dir), base_url=BASE)
    data = edit_form(client, title="Empty.")
    assert client.post(f"/models/{ID}/edit", data=data, follow_redirects=False).status_code == 303
    assert sidecar(library / "Empty")["title"] == "Empty."


def test_form_without_title_keeps_it(client, lid):
    data = edit_form(client, description="new")
    del data["title"]
    assert client.post(f"/models/{ID}/edit", data=data, follow_redirects=False).status_code == 303
    assert sidecar(lid)["title"] == "Lid rack"


def test_unchanged_title_saves_without_preview(client, lid):
    data = edit_form(client, description="new")
    assert client.post(f"/models/{ID}/edit", data=data, follow_redirects=False).status_code == 303
    assert sidecar(lid)["description"] == "new"


def test_other_changes_are_saved_with_the_rename(client, library):
    """D-1: one save carries out the rename and the other edits."""
    data = edit_form(client, title="Pot Lid Rack", description="PETG", part_file=["lid.FCStd", "lid.stl"],
                     part_name=["", ""])
    signature = signature_of(client.post(f"/models/{ID}/edit", data=data).text)
    client.post(f"/models/{ID}/edit", data=dict(data, rename_signature=signature))
    assert sidecar(library / "Home" / "Pot Lid Rack")["description"] == "PETG"


def preview_section(page):
    start = page.index('<section class="rename-preview"')
    return page[start:page.index("</section>", start)]


def test_rename_button_below_the_table(client, lid):
    """D-1 (user, 2026-12-21): a "Rename and save" button right below the table, as well as at the end of the form."""
    page = client.post(f"/models/{ID}/edit", data=edit_form(client, title="Pot Lid Rack")).text
    section = preview_section(page)
    assert section.index("</table>") < section.index('<button type="submit" class="primary">Rename and save</button>')
    assert page.count(">Rename and save</button>") == 2


def test_no_rename_button_below_the_table_with_conflicts(client, library):
    (library / "Home" / "Pot Lid Rack").mkdir()
    page = client.post(f"/models/{ID}/edit", data=edit_form(client, title="Pot Lid Rack")).text
    assert "<button" not in preview_section(page)
