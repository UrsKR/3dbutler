"""Nothing is lost or hidden without saying so: moving out of sight (CAT-15), deleting more than is shown (TRS-02),
a library folder that disappears (LIB-11), damaged records (MOD-11). Also the search for a whole path (DEP-05)."""

import re

import pytest
from conftest import client_for, make_group, make_model, snapshot

from threedbutler.ignoring import ignore_folder

HOOK = "7a1d2c3e-13ab-4c0d-9e2f-3a1b0c9d8e01"


@pytest.fixture
def web(config_dir, library):
    return client_for(config_dir, library, follow_redirects=False, raise_server_exceptions=False)


def write(path, text="x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def titles(html):
    return re.findall(r'class="title"[^>]*>([^<]*)<', html)


# --- CAT-15: ignored and hidden folders are no target ----------------------------------------------------

@pytest.fixture
def out_of_sight(library):
    """An ignored folder "Old" and a hidden one ".attic"."""
    write(library / "Old" / "x.stl")
    ignore_folder(library / "Old")
    write(library / ".attic" / "n.txt")


REFUSED = [("Old", "Ignored folder in path"), ("old / Wall", "Ignored folder in path"),
           (".attic", "Hidden folder in path"), (".attic / Wall", "Hidden folder in path")]


@pytest.mark.parametrize("path, reason", REFUSED)
@pytest.mark.parametrize("kind", ["model", "group"])
def test_no_move_out_of_sight(web, library, out_of_sight, kind, path, reason):
    """AC-CAT-22."""
    if kind == "group":
        make_group(library, "Home/Kit", HOOK)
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


# --- DEP-05: searching for a path as it is shown ----------------------------------------------------------

@pytest.mark.parametrize("text", ["home / kitchen", "Kitchen / Drawers", "kitchen", "Home"])
def test_search_for_a_path(web, library, text):
    """AC-CAT-04."""
    make_model(library, "Home/Kitchen/Drawers/Handle")
    make_model(library, "Garden/Clip")
    assert titles(web.get("/", params={"q": text}).text) == ["Handle"]
