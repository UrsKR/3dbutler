"""Deleting files and models, and forgetting a model (specs/areas/library.md, TRS-01 to TRS-05)."""

import re

import pytest
from conftest import GROUP_FILE, client_for, make_group, make_model, put_model, sidecar

from threedbutler import deleting
from threedbutler.deleting import DeleteFailed, delete_file, delete_model
from threedbutler.ignoring import ignore_files, ignore_folder
from threedbutler.sidecar import read_sidecar

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
HOOK = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e01"
INNER = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e02"
KIT = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e03"
DIALOG = {"X-Dialog": "1"}
G_DUMMY = "9a1e0c6e-0000-4000-8000-00000000d013"
G_SHELF = "9a1e0c6e-0000-4000-8000-0000000005e1"
CORE = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
GYM = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e72"
CLOUD = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e73"


def parts(info):
    return {name: {"part_name": part} for name, part in info.items()}


def names(directory):
    return sorted(p.name for p in directory.iterdir())


def parts_of(directory):
    return {name: info.get("part_name") for name, info in read_sidecar(directory).file_info.items()}


@pytest.fixture
def web(config_dir, library):
    return client_for(config_dir, library, follow_redirects=False, raise_server_exceptions=False)


def write(path, text="x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html))


@pytest.fixture
def vase_web(config_dir, library):
    make_model(library, "Vase", id=ID)
    return client_for(config_dir, library, follow_redirects=False)


@pytest.fixture
def collection(library):
    """G-3 (Droid7 with an own file) and G-1 (Shelf, members only)."""
    dummy = make_group(library, "Toys & Gaming/Miniatures/Droid7", G_DUMMY, description="Print the 3MF.")
    (dummy / "droid7_v2.3mf").write_bytes(b"3mf")
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Core", id=CORE, files=("frame.stl",))
    make_model(library, "Toys & Gaming/Miniatures/Droid7/Gear Set", id=GYM, files=("gear setup.stl",))
    make_group(library, "Home/Slatwall/Shelf", G_SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, files=("Cloud 80 x 80.stl",))
    make_model(library, "Home/Slatwall/Shelf/Hooks", files=("hooks.stl",))
    make_model(library, "Home/Slatwall/Hook", files=("hook.stl",))
    return library


@pytest.fixture
def client(config_dir, collection):
    return client_for(config_dir, collection)


def cards(page):
    return re.findall(r'<span class="title">([^<]*)</span>', page)


# --- a file (TRS-01) ----------------------------------------------------------------------------------------

def test_delete_file_drops_part_name(library):
    """AC-LIB-15 (TRS-01)."""
    model = make_model(library, "Home/Shelf", files=("old.stl", "new.stl"), file_info=parts({"old.stl": "old"}))
    delete_file(model, "old.stl")
    assert names(model) == ["3dbutler.json", "new.stl"]
    data = sidecar(model)
    assert "old.stl" not in data.get("file_info", {})
    assert data["updated_at"] != "2026-01-01T00:00:00+00:00"


def test_delete_thumbnail_file_returns_to_automatic(library):
    """AC-LIB-15 (TRS-01)."""
    model = make_model(library, "Home/Shelf", files=("old.stl", "new.stl"), preview_file="old.stl")
    delete_file(model, "old.stl")
    assert sidecar(model).get("preview_file") is None


def test_delete_file_failure_changes_nothing(library, monkeypatch):
    """AC-LIB-16 (TRS-01b)."""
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
    """AC-LIB-15, AC-DET-22, INE-18, INE-11: delete icons on the edit page, none on the details page."""
    model = make_model(library, "Home/Clip", id=ID, files=("clip.stl", "notes.txt"))
    client = client_for(config_dir, library)
    edit = client.get(f"/models/{ID}/edit").text
    assert 'aria-label="Delete clip.stl"' in edit and 'aria-label="Delete notes.txt"' in edit
    assert re.findall(r'aria-label="(Delete[^"]*)"', client.get(f"/models/{ID}").text) == ["Delete model"]
    response = client.post(f"/models/{ID}/delete-file", data={"name": "notes.txt"}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == f"/models/{ID}/edit"
    assert names(model) == ["3dbutler.json", "clip.stl"]
    assert "notes.txt" not in client.get(f"/models/{ID}").text


def test_delete_file_on_edit_page_of_multi_part_model(config_dir, library):
    """INE-18, INE-11: in the part names list."""
    make_model(library, "Home/Shelf", id=ID, files=("a.stl", "b.stl"))
    client = client_for(config_dir, library)
    assert 'aria-label="Delete a.stl"' in client.get(f"/models/{ID}/edit").text


def test_deleting_a_file_in_a_sub_folder(library):
    """AC-LIB-09."""
    directory = put_model(library, "Knight", "knight.stl", "Base/Deep/a.stl", "Base/b.stl",
                      file_info={"Base/Deep/a.stl": {"part_name": "Base / Deep"}})
    delete_file(directory, "Base/Deep/a.stl")
    assert not (directory / "Base" / "Deep").exists() and (directory / "Base" / "b.stl").is_file()  # LIB-19
    assert parts_of(directory) == {}


# --- a model (TRS-02, TRS-04) -------------------------------------------------------------------------------

def test_delete_model_and_files_removes_empty_categories(library):
    """AC-LIB-17 (TRS-02, LIB-19)."""
    model = make_model(library, "Home/Kitchen/Lid rack", files=("lid.stl",))
    make_model(library, "Home/Other")
    delete_model(library, model)
    assert not (library / "Home" / "Kitchen").exists()
    assert (library / "Home" / "Other").is_dir()


def test_delete_model_refuses_paths_outside_the_library(library, tmp_path):
    """Safety: only model folders below the root."""
    outside = make_model(tmp_path, "elsewhere")
    with pytest.raises(DeleteFailed):
        delete_model(library, outside)
    with pytest.raises(DeleteFailed):
        delete_model(library, library)
    assert (outside / "model.stl").exists()


def test_delete_model_failure_names_what_is_left(library, monkeypatch):
    """AC-LIB-19."""
    model = make_model(library, "Home/Lid rack", files=("lid.stl", "locked.stl"))
    real = deleting._unlink

    def unlink(path, *args, **kwargs):
        if str(path).endswith("locked.stl"):
            raise PermissionError(13, "Permission denied")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(deleting, "_unlink", unlink)
    with pytest.raises(DeleteFailed) as failure:
        delete_model(library, model)
    assert "locked.stl" in str(failure.value) and str(model.resolve()) in str(failure.value)
    assert (model / "locked.stl").exists()


def test_delete_model_page_and_choices(config_dir, library):
    """AC-LIB-17, TRS-02, TRS-02b, INE-18, INE-11."""
    model = make_model(library, "Home/Kitchen/Lid rack", id=ID, files=("lid.stl", "lid.FCStd"))
    client = client_for(config_dir, library)
    assert f'href="/models/{ID}/delete"' in client.get(f"/models/{ID}").text  # INE-11
    page = client.get(f"/models/{ID}/delete").text
    assert "Lid rack" in page and "2 files" in page
    assert model.exists()  # the page itself changes nothing (AC-LIB-17)
    response = client.post(f"/models/{ID}/delete", data={"choice": "all"}, follow_redirects=False)
    assert response.status_code == 303
    assert not (library / "Home").exists()
    overview = client.get(response.headers["location"]).text
    assert "Lid rack" in overview and "was deleted" in overview
    assert client.get(f"/models/{ID}").status_code == 404


def test_delete_model_unknown_choice_changes_nothing(config_dir, library):
    model = make_model(library, "Home/Lid rack", id=ID, files=("lid.stl",))
    client = client_for(config_dir, library)
    assert client.post(f"/models/{ID}/delete", data={"choice": ""}).status_code == 400
    assert names(model) == ["3dbutler.json", "lid.stl"]


# --- what the question says about files that are not shown (TRS-02) -----------------------------------------

def test_deleting_a_model_names_what_is_not_shown(web, library):
    """AC-LIB-20."""
    folder = make_model(library, "Shelf", id=HOOK, files=("a.stl", "b.stl"))
    make_model(library, "Shelf/Variant", id=INNER, title="Long variant", files=("c.stl", "d.stl"))
    write(folder / "note.txt")
    ignore_files(folder, ["note.txt"])
    write(folder / "Old" / "o.stl")
    ignore_folder(folder / "Old")
    write(folder / ".hidden")
    write(folder / "Old" / ".DS_Store")
    text = plain(web.get(f"/models/{HOOK}/delete").text)
    assert "deletes the folder for good, with 2 files of this model and 4 other files that 3D Butler does not show" in text
    assert "The folder also holds another model, which is deleted too: Long variant." in text


def test_deleting_an_ordinary_model(web, library):
    """AC-LIB-20: nothing to warn about, no warning."""
    make_model(library, "Hook", id=HOOK, files=("a.stl",))
    write(library / "Hook" / "Base" / "base.stl")
    text = plain(web.get(f"/models/{HOOK}/delete").text)
    assert "deletes the folder for good, with 2 files of this model." in text
    assert "does not show" not in text and "also holds" not in text


def test_deleting_a_group_names_what_is_not_shown(web, library):
    """AC-LIB-20 for a group: its members are announced, other models in it are not members."""
    make_group(library, "Kit", KIT)
    write(library / "Kit" / "plan.pdf")
    make_model(library, "Kit/A", files=("a.stl",))
    make_model(library, "Kit/A/Inner", title="Inner one", files=("b.stl",))
    make_model(library, "Kit/Deep/C", title="Deep one", files=("c.stl",))
    text = plain(web.get(f"/groups/{KIT}/delete").text)
    assert ("Deletes the group folder for good, with 1 member, 2 files of the group and its members "
            "and 2 other files that 3D Butler does not show.") in text
    assert "The folder also holds 2 other models, which are deleted too: Deep one, Inner one." in text


# --- forgetting a model (TRS-05) ----------------------------------------------------------------------------

def test_forget_a_model(vase_web, library):
    """AC-LIB-18, TRS-05: nothing is deleted, and it stays away until it is asked for again."""
    folder = library / "Vase"
    record = (folder / "3dbutler.json").read_bytes()
    page = vase_web.get(f"/models/{ID}/delete").text
    assert "Forget this model" in page and "Remove from 3D Butler only" not in page
    response = vase_web.post(f"/models/{ID}/delete", data={"choice": "forget"}, headers=DIALOG)
    page = vase_web.get(response.headers["x-location"]).text
    assert "Vase is ignored now. Its files and details are still in its folder" in page.replace("&ldquo;", "")
    assert (folder / "3dbutler.json").read_bytes() == record and (folder / "model.stl").is_file()
    assert vase_web.get(f"/models/{ID}").status_code == 404
    vase_web.post("/rescan")
    assert vase_web.get(f"/models/{ID}").status_code == 404
    assert "Ask again about Vase" in vase_web.get("/settings").text
    vase_web.post("/problems/fix", data={"action": "ask-again", "kind": "folder", "path": "Vase", "name": "", "next": "/settings"})
    assert vase_web.get(f"/models/{ID}").status_code == 200 and (folder / "3dbutler.json").read_bytes() == record


def test_forgetting_the_last_member(vase_web, library):
    """The group folder keeps its content."""
    member = make_model(library, "Set/Part", id=ID[:-1] + "1")
    make_group(library, "Set")
    vase_web.post("/rescan")
    vase_web.post(f"/models/{ID[:-1]}1/delete", data={"choice": "forget"})
    assert (member / "3dbutler.json").is_file() and (member / "model.stl").is_file()


def test_a_folder_that_cannot_be_ignored(vase_web, library, monkeypatch):
    from threedbutler import deleting

    def fail(directory):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(deleting, "ignore_folder", fail)
    response = vase_web.post(f"/models/{ID}/delete", data={"choice": "forget"})
    assert response.status_code == 500 and "Permission denied. Nothing was changed." in response.text
    assert vase_web.get(f"/models/{ID}").status_code == 200


# --- a group (TRS-02) ---------------------------------------------------------------------------------------

def test_delete_group_confirmation_names_members_and_files(client):
    page = client.get(f"/groups/{G_DUMMY}/delete").text
    assert "Delete Droid7" in page
    assert "2 members" in page and "3 files" in page
    assert f'href="/groups/{G_DUMMY}/delete"' in client.get(f"/groups/{G_DUMMY}").text


def test_delete_group(client, collection):
    """TRS-02: the group folder with all members is gone."""
    response = client.post(f"/groups/{G_DUMMY}/delete", data={"confirm": "yes"}, follow_redirects=False)
    assert response.status_code == 303 and "deleted=Droid7" in response.headers["location"]
    assert not (collection / "Toys & Gaming").exists()  # empty category folders go too (LIB-19)
    assert cards(client.get("/").text) == ["Hook", "Shelf"]
    assert client.get(f"/groups/{G_DUMMY}").status_code == 404
    assert client.get(f"/models/{CORE}").status_code == 404


def test_delete_group_needs_confirmation(client, collection):
    assert client.post(f"/groups/{G_DUMMY}/delete", data={}).status_code == 400
    assert (collection / "Toys & Gaming/Miniatures/Droid7" / GROUP_FILE).is_file()
