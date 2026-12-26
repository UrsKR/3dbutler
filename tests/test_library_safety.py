"""Nothing is lost or hidden without saying so: moving out of sight (CAT-15), deleting more than is shown (TRS-02),
a library folder that disappears (LIB-11), damaged records (MOD-11). Also the search for a whole path (DEP-05)."""

import json
import re

import pytest
from conftest import make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.ignoring import ignore_files, ignore_folder
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

HOOK = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e01"
INNER = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e02"
KIT = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e03"


@pytest.fixture
def web(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False,
                      raise_server_exceptions=False)


def make_group(folder, title, group_id):
    folder.mkdir(parents=True, exist_ok=True)
    data = {"schema_version": 1, "id": group_id, "title": title, "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (folder / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")


def put(path, text="x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def titles(html):
    return re.findall(r'class="title"[^>]*>([^<]*)<', html)


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html))


# --- CAT-15: ignored and hidden folders are no target ----------------------------------------------------

@pytest.fixture
def out_of_sight(library):
    """An ignored folder "Old" and a hidden one ".attic"."""
    put(library / "Old" / "x.stl")
    ignore_folder(library / "Old")
    put(library / ".attic" / "n.txt")


REFUSED = [("Old", "Ignored folder in path"), ("old / Wall", "Ignored folder in path"),
           (".attic", "Hidden folder in path"), (".attic / Wall", "Hidden folder in path")]


@pytest.mark.parametrize("path, reason", REFUSED)
@pytest.mark.parametrize("kind", ["model", "group"])
def test_no_move_out_of_sight(web, library, out_of_sight, kind, path, reason):
    """AC-CAT-22."""
    if kind == "group":
        make_group(library / "Home" / "Kit", "Kit", HOOK)
        make_model(library, "Home/Kit/Part")
    else:
        make_model(library, "Home/Hook", id=HOOK)
    before = snapshot(library)
    assert web.get("/categories/describe", params={"path": path, kind: HOOK}).json()["error"] == reason
    answer = web.post(f"/{kind}s/{HOOK}/category", data={"new_path": path})
    assert answer.status_code == 400 and answer.json()["error"]
    assert snapshot(library) == before


@pytest.mark.parametrize("path, reason", [("Old", "Ignored folder in path"), ("Old / Kitchen", "Ignored folder in path"),
                                          (".attic / Kitchen", "Hidden folder in path")])
def test_no_level_out_of_sight(web, library, out_of_sight, path, reason):
    """AC-CAT-22 for a level."""
    make_model(library, "Home/Kitchen/Hook", id=HOOK)
    before = snapshot(library)
    assert web.get("/categories/describe", params={"path": path, "level": "Home/Kitchen"}).json()["error"] == reason
    assert web.post("/categories/rename", data={"cat": "Home/Kitchen", "new_path": path}).status_code == 400
    assert snapshot(library) == before


@pytest.mark.parametrize("path, words", [("Old / Wall", "ignored"), (".attic", "hidden")])
def test_no_new_model_out_of_sight(web, library, out_of_sight, path, words):
    """AC-CAT-22 for adding: the form says so while typing, and saving is refused."""
    before = snapshot(library)
    assert words in web.get("/categories/describe", params={"path": path}).json()["error"]
    answer = web.post("/models", data={"title": "Clip", "category": path},
                      files=[("files", ("clip.stl", b"solid", "model/stl"))])
    assert answer.status_code == 400 and words in answer.text
    assert snapshot(library) == before


# --- TRS-02: what deleting takes with it -----------------------------------------------------------------

def test_deleting_a_model_names_what_is_not_shown(web, library):
    """AC-LIB-20."""
    folder = make_model(library, "Shelf", id=HOOK, files=("a.stl", "b.stl"))
    make_model(library, "Shelf/Variant", id=INNER, title="Long variant", files=("c.stl", "d.stl"))
    put(folder / "note.txt")
    ignore_files(folder, ["note.txt"])
    put(folder / "Old" / "o.stl")
    ignore_folder(folder / "Old")
    put(folder / ".hidden")
    put(folder / "Old" / ".DS_Store")
    text = plain(web.get(f"/models/{HOOK}/delete").text)
    assert "deletes the folder for good, with 2 files of this model and 4 other files that 3D Butler does not show" in text
    assert "The folder also holds another model, which is deleted too: Long variant." in text


def test_deleting_an_ordinary_model(web, library):
    """AC-LIB-20: nothing to warn about, no warning."""
    make_model(library, "Hook", id=HOOK, files=("a.stl",))
    put(library / "Hook" / "Base" / "base.stl")
    text = plain(web.get(f"/models/{HOOK}/delete").text)
    assert "deletes the folder for good, with 2 files of this model." in text
    assert "does not show" not in text and "also holds" not in text


def test_deleting_a_group_names_what_is_not_shown(web, library):
    """AC-LIB-20 for a group: its members are announced, other models in it are not members."""
    make_group(library / "Kit", "Kit", KIT)
    put(library / "Kit" / "plan.pdf")
    make_model(library, "Kit/A", files=("a.stl",))
    make_model(library, "Kit/A/Inner", title="Inner one", files=("b.stl",))
    make_model(library, "Kit/Deep/C", title="Deep one", files=("c.stl",))
    text = plain(web.get(f"/groups/{KIT}/delete").text)
    assert ("Deletes the group folder for good, with 1 member, 2 files of the group and its members "
            "and 2 other files that 3D Butler does not show.") in text
    assert "The folder also holds 2 other models, which are deleted too: Deep one, Inner one." in text


# --- LIB-11: the library folder disappears while 3D Butler is running -------------------------------------

def test_library_gone_while_running(web, library, tmp_path):
    """AC-LIB-05."""
    make_model(library, "Home/Hook", id=HOOK)
    assert titles(web.get("/").text) == ["Hook"]
    away = tmp_path / "unplugged"
    library.rename(away)
    for address in ("/", f"/models/{HOOK}", "/keywords"):
        answer = web.get(address)
        assert answer.status_code == 503 and "cannot be reached" in plain(answer.text), address
    assert web.get(web.post("/rescan").headers["location"]).status_code == 503
    assert web.post(f"/models/{HOOK}/category", data={"new_path": "X"}).status_code == 503
    assert not library.exists()
    away.rename(library)
    assert titles(web.get("/").text) == ["Hook"]
    assert web.get(f"/models/{HOOK}").status_code == 200


# --- MOD-11: a damaged record stops nothing ---------------------------------------------------------------

DAMAGED = [("keywords", [1, 2]), ("keywords", "desk"), ("source_urls", "https://example.org"), ("description", 7),
           ("license", ["MIT"]), ("creator_name", 1), ("preview_file", 3), ("file_info", ["a"]), ("created_at", 5),
           ("updated_at", {})]


@pytest.mark.parametrize("field, value", DAMAGED)
def test_damaged_record(web, library, field, value):
    """AC-LIB-14."""
    make_model(library, "Good")
    folder = make_model(library, "Bad", id=HOOK)
    record = folder / "3dbutler.json"
    record.write_text(json.dumps({**json.loads(record.read_text(encoding="utf-8")), field: value}), encoding="utf-8")
    before = record.read_bytes()
    assert titles(web.get("/").text) == ["Good"]
    page = web.get(web.post("/rescan").headers["location"])
    assert page.status_code == 200 and titles(page.text) == ["Good"]
    assert "Details cannot be read" in page.text and field in plain(page.text)
    assert record.read_bytes() == before


def test_damaged_group_record(web, library):
    """AC-LIB-14 for a group record."""
    make_model(library, "Good")
    make_group(library / "Kit", "Kit", KIT)
    make_model(library, "Kit/A")
    record = library / "Kit" / "3dbutler-group.json"
    record.write_text(json.dumps({**json.loads(record.read_text(encoding="utf-8")), "description": 7}), encoding="utf-8")
    page = web.get("/")
    assert page.status_code == 200 and "Good" in titles(page.text) and "Kit" not in titles(page.text)


def test_an_odd_part_name_is_left_out(web, library):
    """One odd entry among the part names does not make the whole record unreadable."""
    make_model(library, "Hook", id=HOOK, files=("a.stl", "b.stl"), file_info={"a.stl": "odd", "b.stl": {"part_name": "B"}})
    for address in ("/", f"/models/{HOOK}", f"/models/{HOOK}/edit"):
        assert web.get(address).status_code == 200, address
    assert web.get(web.post("/rescan").headers["location"]).status_code == 200


def test_empty_fields_are_no_damage(web, library):
    """null stands for "not set", also in records changed by hand."""
    make_model(library, "Hook", id=HOOK, keywords=None, description=None, file_info=None, license=None)
    assert titles(web.get("/").text) == ["Hook"]


# --- DEP-05: searching for a path as it is shown ----------------------------------------------------------

@pytest.mark.parametrize("text", ["home / kitchen", "Kitchen / Drawers", "kitchen", "Home"])
def test_search_for_a_path(web, library, text):
    """AC-CAT-04."""
    make_model(library, "Home/Kitchen/Drawers/Handle")
    make_model(library, "Garden/Clip")
    assert titles(web.get("/", params={"q": text}).text) == ["Handle"]
