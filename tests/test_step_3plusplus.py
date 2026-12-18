"""Step 3++: tidying file names (SPEC-034 TDY-01 to TDY-06) and deleting files and models
(SPEC-029 TRS-01 to TRS-04)."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler import deleting
from threedbutler.deleting import DeleteFailed, delete_file, delete_model
from threedbutler.library import list_files
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.tidying import plan_tidy, plan_tidy_file, tidy_offered
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


def sidecar(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))


def parts(info):
    return {name: {"part_name": part} for name, part in info.items()}


def names(directory):
    return sorted(p.name for p in directory.iterdir())


def client_for(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def tidy_plan(directory):
    return plan_tidy(directory, read_sidecar(directory))


# --- SPEC-034: tidying the whole model --------------------------------------------------------

@pytest.fixture
def tray(library):
    return make_model(library, "Home/Paper Tray", id=ID,
                      files=("left.FCStd", "left.stl", "tray v2.stl", "readme.pdf"),
                      file_info=parts({"left.FCStd": "left", "left.stl": "left", "tray v2.stl": "tray"}))


def test_tidy_plan_applies_rename_rules_with_current_title(tray):
    """AC-1 (TDY-02): other files included; folder and title unchanged."""
    plan = tidy_plan(tray)
    assert {f.old: f.new for f in plan.files} == {
        "left.FCStd": "Paper Tray - left.FCStd", "left.stl": "Paper Tray - left.stl",
        "tray v2.stl": "Paper Tray - tray.stl", "readme.pdf": "Paper Tray - readme.pdf"}
    assert not plan.folder_changed
    assert plan.new_title == "Paper Tray"


def test_tidy_offered_only_when_all_parts_named_and_something_changes(library, tray):
    """AC-2 (TDY-01)."""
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
    """TDY-02, D-1: e.g. adopted folders whose name differs from the title."""
    model = make_model(library, "Home/hook_v2", title="Hook", files=("a.stl",))
    plan = tidy_plan(model)
    assert plan.folder_changed and plan.new_directory.name == "Hook"


def test_tidy_page_and_confirmation(config_dir, library, tray):
    """AC-1, AC-3 (TDY-02, TDY-03, TDY-06): nothing renamed before the confirmation."""
    client = client_for(config_dir, library)
    before = names(tray)
    page = client.get(f"/models/{ID}/tidy")
    assert page.status_code == 200
    assert "Paper Tray - readme.pdf" in page.text and "CAD documents" in page.text
    assert names(tray) == before
    signature = re.search(r'name="signature" value="([^"]+)"', page.text).group(1)
    response = client.post(f"/models/{ID}/tidy", data={"signature": signature}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}"
    assert names(tray) == ["3dbutler.json", "Paper Tray - left.FCStd", "Paper Tray - left.stl",
                           "Paper Tray - readme.pdf", "Paper Tray - tray.stl"]
    data = sidecar(tray)
    assert data["title"] == "Paper Tray"
    assert data["file_info"]["Paper Tray - tray.stl"] == {"part_name": "tray"}
    assert data["updated_at"] != "2026-01-01T00:00:00+00:00"


def test_tidy_with_outdated_signature_shows_the_names_again(config_dir, library, tray):
    """TDY-03: only what the user saw is carried out."""
    client = client_for(config_dir, library)
    before = names(tray)
    response = client.post(f"/models/{ID}/tidy", data={"signature": "outdated"})
    assert response.status_code == 409
    assert "Paper Tray - readme.pdf" in response.text
    assert names(tray) == before


def test_edit_page_offers_tidy(config_dir, library, tray):
    """TDY-01, D-2."""
    client = client_for(config_dir, library)
    assert f'href="/models/{ID}/tidy"' in client.get(f"/models/{ID}/edit").text


def test_edit_page_without_tidy_when_parts_missing(config_dir, library):
    """AC-2."""
    make_model(library, "Home/Shelf", id=ID, files=("a.stl", "b.stl"), file_info=parts({"a.stl": "a"}))
    client = client_for(config_dir, library)
    assert f'href="/models/{ID}/tidy"' not in client.get(f"/models/{ID}/edit").text


# --- SPEC-034: tidying a single file -----------------------------------------------------------

@pytest.fixture
def shelf(library):
    return make_model(library, "Home/Shelf", id=ID, files=("bracket_final2.stl", "shelf.stl", "readme.pdf"),
                      file_info=parts({"bracket_final2.stl": "bracket"}))


def test_single_file_plan_changes_only_that_file(shelf):
    """AC-4 (TDY-04, TDY-05)."""
    plan = plan_tidy_file(shelf, read_sidecar(shelf), "bracket_final2.stl")
    changed = [(f.old, f.new) for f in plan.files if f.changed]
    assert changed == [("bracket_final2.stl", "Shelf - bracket.stl")]
    assert not plan.folder_changed


def test_single_file_plan_for_other_file_without_part_name(shelf):
    """AC-5: the name TDY-02 would give it."""
    plan = plan_tidy_file(shelf, read_sidecar(shelf), "readme.pdf")
    assert [(f.old, f.new) for f in plan.files if f.changed] == [("readme.pdf", "Shelf - readme.pdf")]


def test_details_page_offers_tidy_name_only_where_it_differs(config_dir, library, shelf):
    """AC-4, AC-5 (TDY-04)."""
    (shelf / "bracket_final2.stl").rename(shelf / "Shelf - bracket.stl")
    data = sidecar(shelf)
    data["file_info"] = parts({"Shelf - bracket.stl": "bracket"})
    (shelf / "3dbutler.json").write_text(json.dumps(data), encoding="utf-8")
    client = client_for(config_dir, library)
    page = client.get(f"/models/{ID}").text
    assert 'aria-label="Tidy name of readme.pdf' in page
    assert 'aria-label="Tidy name of Shelf - bracket.stl' not in page


def test_tidy_single_file(config_dir, library, shelf):
    """AC-4 (TDY-05, TDY-06)."""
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
    """AC-6 (TDY-05, TDY-06)."""
    shelf = make_model(library, "Home/Shelf", id=ID, files=("Shelf - Bracket.stl", "b2.stl"),
                       file_info=parts({"b2.stl": "bracket"}))
    client = client_for(config_dir, library)
    response = client.post(f"/models/{ID}/tidy-file", data={"name": "b2.stl", "new_name": "Shelf - bracket.stl"})
    assert response.status_code == 400
    assert "Shelf - Bracket.stl" in response.text
    assert names(shelf) == ["3dbutler.json", "Shelf - Bracket.stl", "b2.stl"]


def test_tidy_single_file_keeps_thumbnail_choice(config_dir, library):
    """AC-7 (TDY-06)."""
    shelf = make_model(library, "Home/Shelf", id=ID, files=("bracket_final2.stl", "shelf.stl"),
                       file_info=parts({"bracket_final2.stl": "bracket"}), preview_file="bracket_final2.stl")
    client = client_for(config_dir, library)
    client.post(f"/models/{ID}/tidy-file", data={"name": "bracket_final2.stl", "new_name": "Shelf - bracket.stl"})
    assert sidecar(shelf)["preview_file"] == "Shelf - bracket.stl"


# --- SPEC-029: deleting a file ------------------------------------------------------------------

def test_delete_file_drops_part_name(library):
    """AC-1 (TRS-01, TRS-01a)."""
    model = make_model(library, "Home/Shelf", files=("old.stl", "new.stl"), file_info=parts({"old.stl": "old"}))
    delete_file(model, "old.stl")
    assert names(model) == ["3dbutler.json", "new.stl"]
    data = sidecar(model)
    assert "old.stl" not in data.get("file_info", {})
    assert data["updated_at"] != "2026-01-01T00:00:00+00:00"


def test_delete_thumbnail_file_returns_to_automatic(library):
    """AC-2 (TRS-01a)."""
    model = make_model(library, "Home/Shelf", files=("old.stl", "new.stl"), preview_file="old.stl")
    delete_file(model, "old.stl")
    assert sidecar(model).get("preview_file") is None


def test_delete_file_failure_changes_nothing(library, monkeypatch):
    """AC-3 (TRS-01b)."""
    model = make_model(library, "Home/Shelf", files=("old.stl", "new.stl"))
    before = (model / "3dbutler.json").read_bytes()

    def locked(path):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(deleting, "_unlink", locked)
    with pytest.raises(DeleteFailed, match="old.stl.*Permission denied"):
        delete_file(model, "old.stl")
    assert names(model) == ["3dbutler.json", "new.stl", "old.stl"]
    assert (model / "3dbutler.json").read_bytes() == before


@pytest.mark.parametrize("name", ["3dbutler.json", "../other.stl", "missing.stl"])
def test_delete_file_only_model_files(library, name):
    """TRS-01: never the sidecar, nothing outside the model folder."""
    model = make_model(library, "Home/Shelf", files=("old.stl",))
    (library / "Home" / "other.stl").write_bytes(b"x")
    with pytest.raises(DeleteFailed):
        delete_file(model, name)
    assert names(model) == ["3dbutler.json", "old.stl"]
    assert (library / "Home" / "other.stl").exists()


def test_delete_file_on_edit_page(config_dir, library):
    """AC-1, AC-7, D-1: delete icons on the edit page, none on the details page."""
    model = make_model(library, "Home/Clip", id=ID, files=("clip.stl", "notes.txt"))
    client = client_for(config_dir, library)
    edit = client.get(f"/models/{ID}/edit").text
    assert 'aria-label="Delete clip.stl"' in edit and 'aria-label="Delete notes.txt"' in edit
    assert 'aria-label="Delete' not in client.get(f"/models/{ID}").text
    response = client.post(f"/models/{ID}/delete-file", data={"name": "notes.txt"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}/edit"
    assert names(model) == ["3dbutler.json", "clip.stl"]
    assert "notes.txt" not in client.get(f"/models/{ID}").text


def test_delete_file_on_edit_page_of_multi_part_model(config_dir, library):
    """D-1: in the part names list."""
    make_model(library, "Home/Shelf", id=ID, files=("a.stl", "b.stl"))
    client = client_for(config_dir, library)
    assert 'aria-label="Delete a.stl"' in client.get(f"/models/{ID}/edit").text


# --- SPEC-029: deleting a model ----------------------------------------------------------------

def test_delete_model_and_files_removes_empty_categories(library):
    """AC-4 (TRS-02, TRS-03)."""
    model = make_model(library, "Home/Kitchen/Lid holder", files=("lid.stl",))
    make_model(library, "Home/Other")
    delete_model(library, model, keep_files=False)
    assert not (library / "Home" / "Kitchen").exists()
    assert (library / "Home" / "Other").is_dir()


def test_remove_from_3dbutler_only_keeps_files(library):
    """AC-5 (TRS-02, TRS-02a)."""
    model = make_model(library, "Home/Lid holder", files=("lid.stl",))
    delete_model(library, model, keep_files=True)
    assert names(model) == ["lid.stl"]


def test_delete_model_refuses_paths_outside_the_library(library, tmp_path):
    """Safety: only model folders below the root."""
    outside = make_model(tmp_path, "elsewhere")
    with pytest.raises(DeleteFailed):
        delete_model(library, outside, keep_files=False)
    with pytest.raises(DeleteFailed):
        delete_model(library, library, keep_files=False)
    assert (outside / "model.stl").exists()


def test_delete_model_failure_names_what_is_left(library, monkeypatch):
    """TRS-04."""
    model = make_model(library, "Home/Lid holder", files=("lid.stl", "locked.stl"))
    real = deleting._unlink

    def unlink(path, *args, **kwargs):
        if str(path).endswith("locked.stl"):
            raise PermissionError(13, "Permission denied")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(deleting, "_unlink", unlink)
    with pytest.raises(DeleteFailed, match="locked.stl"):
        delete_model(library, model, keep_files=False)
    assert (model / "locked.stl").exists()


def test_delete_model_page_and_choices(config_dir, library):
    """AC-4, AC-6, TRS-02, TRS-02b, D-2."""
    model = make_model(library, "Home/Kitchen/Lid holder", id=ID, files=("lid.stl", "lid.FCStd"))
    client = client_for(config_dir, library)
    assert f'href="/models/{ID}/delete"' in client.get(f"/models/{ID}/edit").text
    page = client.get(f"/models/{ID}/delete").text
    assert "Lid holder" in page and "2 files" in page
    assert model.exists()  # the page itself changes nothing (AC-6)
    response = client.post(f"/models/{ID}/delete", data={"choice": "all"}, follow_redirects=False)
    assert response.status_code == 303
    assert not (library / "Home").exists()
    overview = client.get(response.headers["location"]).text
    assert "Lid holder" in overview and "was deleted" in overview
    assert client.get(f"/models/{ID}").status_code == 404


def test_remove_model_from_3dbutler_only_via_web(config_dir, library):
    """AC-5 (TRS-02a, TRS-02b)."""
    model = make_model(library, "Home/Lid holder", id=ID, files=("lid.stl",))
    client = client_for(config_dir, library)
    assert "rescan" in client.get(f"/models/{ID}/delete").text  # TRS-02a: the page says so
    response = client.post(f"/models/{ID}/delete", data={"choice": "sidecar"}, follow_redirects=False)
    assert names(model) == ["lid.stl"]
    overview = client.get(response.headers["location"]).text
    assert "removed from 3D Butler" in overview
    assert client.get(f"/models/{ID}").status_code == 404


def test_delete_model_unknown_choice_changes_nothing(config_dir, library):
    model = make_model(library, "Home/Lid holder", id=ID, files=("lid.stl",))
    client = client_for(config_dir, library)
    assert client.post(f"/models/{ID}/delete", data={"choice": ""}).status_code == 400
    assert names(model) == ["3dbutler.json", "lid.stl"]
