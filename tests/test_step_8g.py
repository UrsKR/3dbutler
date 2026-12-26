"""Step 8g: fixing folder problems from the problems list (SPEC-041 FIX-01 to FIX-07, AC-1 to AC-9)."""

import json
import re
from html import unescape

import pytest
from conftest import NEEDS_RESERVED_CHARACTERS, STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler.folder_fixes import (
    FixError,
    create_model_folders,
    delete_empty_folder,
    plan_model_folders,
)
from threedbutler.library import ProblemKind, scan_library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"


def put(directory, *names):
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        (directory / name).write_bytes(STL_BYTES)
    return directory


def sidecar(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))


def problem(root, kind, path):
    return next((p for p in scan_library(root).problems if p.kind is kind and p.path == path), None)


# --- which problems offer which fix (FIX-01, FIX-02, Q-190) ----------------------------------------

def test_loose_model_files_in_root_offer_create(library):
    put(library, "Dragon.stl")
    assert problem(library, ProblemKind.LOOSE_FILES, library).fix == "create-models"


def test_loose_other_files_offer_no_fix(library):
    put(library, "notes.txt")
    put(library / "Figures", "info.pdf")
    make_model(library, "Figures/Knight")
    assert problem(library, ProblemKind.LOOSE_FILES, library).fix == ""
    assert problem(library, ProblemKind.LOOSE_FILES, library / "Figures").fix == ""


def test_category_folder_with_models_and_loose_model_files_offers_create(library):
    """Q-190: reported as LIB-13."""
    make_model(library, "Figures/Knight")
    put(library / "Figures", "Dragon.stl")
    assert problem(library, ProblemKind.NESTED, library / "Figures").fix == "create-models"


def test_model_files_inside_a_model_offer_no_fix(library):
    model = make_model(library, "Figures/Knight")
    make_model(model, "parts")  # with a record of its own (SPEC-059 SUB-01)
    (model / "3dbutler.json").write_text("{", encoding="utf-8")  # a readable one is asked about (SPEC-050)
    assert problem(library, ProblemKind.INNER_MODEL, model / "parts").fix == ""


def test_empty_folder_offers_delete(library):
    (library / "Figures" / "Old").mkdir(parents=True)
    make_model(library, "Figures/Knight")
    assert problem(library, ProblemKind.EMPTY_FOLDER, library / "Figures" / "Old").fix == "delete-folder"


# --- Create model folder(s) (FIX-01) ------------------------------------------------------------------

def test_plan_groups_by_name_ignoring_case(library):
    """AC-3: model files grouped by name without extension; other files of the same name move along."""
    put(library, "Dragon.stl", "dragon.3MF", "Dragon.txt", "notes.txt", "Castle.stl")
    assert plan_model_folders(library) == [("Castle", ["Castle.stl"]),
                                           ("Dragon", ["Dragon.stl", "dragon.3MF", "Dragon.txt"])]


def test_plan_ignores_hidden_files_and_folders(library):
    put(library, "Dragon.stl", ".Dragon.stl", ".DS_Store")
    make_model(library, "Figures/Knight")
    assert plan_model_folders(library) == [("Dragon", ["Dragon.stl"])]


def test_plan_avoids_collisions(library):
    """AC-4: an existing folder of that name gets ' (2)'."""
    put(library, "Dragon.stl")
    (library / "Dragon").mkdir()
    assert plan_model_folders(library) == [("Dragon (2)", ["Dragon.stl"])]


@NEEDS_RESERVED_CHARACTERS
def test_plan_names_by_lib05(library):
    """AC-4: LIB-05 naming of a file name with a character not allowed in folder names (not on Windows,
    where such a file cannot exist)."""
    put(library, "a:b.stl")
    assert plan_model_folders(library) == [("a-b", ["a:b.stl"])]


def test_create_moves_files(library):
    put(library, "Dragon.stl", "Dragon.3mf", "Castle.stl", "notes.txt")
    created = create_model_folders(library)
    assert created == [library / "Castle", library / "Dragon"]
    assert sorted(p.name for p in (library / "Dragon").iterdir()) == ["Dragon.3mf", "Dragon.stl"]
    assert (library / "notes.txt").is_file() and not (library / "Dragon.stl").exists()


def test_create_leaves_existing_model_untouched(library):
    knight = make_model(library, "Figures/Knight", files=("Dragon.stl",))
    before = sorted(p.name for p in knight.iterdir())
    put(library / "Figures", "Dragon.stl")
    create_model_folders(library / "Figures")
    assert sorted(p.name for p in knight.iterdir()) == before
    assert (library / "Figures" / "Dragon" / "Dragon.stl").is_file()


def test_create_is_undone_if_a_file_cannot_be_moved(library, monkeypatch):
    """FIX-01, AC-SRT-24: completely or not at all (Q-434)."""
    put(library, "Castle.stl", "Dragon.stl", "Dragon.3mf")
    from pathlib import Path
    before = sorted(p.relative_to(library).as_posix() for p in library.rglob("*"))
    real_rename = Path.rename

    def rename(self, target):
        if self.name == "Dragon.stl":
            raise PermissionError(13, "Permission denied")
        return real_rename(self, target)

    monkeypatch.setattr(Path, "rename", rename)
    with pytest.raises(FixError) as error:
        create_model_folders(library)
    assert "Dragon.stl" in str(error.value) and "Permission denied" in str(error.value)
    assert "Nothing was changed" in str(error.value)
    assert sorted(p.relative_to(library).as_posix() for p in library.rglob("*")) == before


# --- Delete folder (FIX-02, Q-188) --------------------------------------------------------------------

def test_delete_folder_with_ignored_files(library):
    """AC-5."""
    old = library / "Old"
    old.mkdir()
    (old / ".DS_Store").write_bytes(b"x")
    delete_empty_folder(library, old)
    assert not old.exists()


def test_delete_refuses_hidden_subfolder(library):
    """AC-6."""
    old = library / "Old"
    (old / ".git").mkdir(parents=True)
    with pytest.raises(FixError, match="hidden folder .git"):
        delete_empty_folder(library, old)
    assert (old / ".git").is_dir()


def test_delete_refuses_folder_no_longer_empty(library):
    old = put(library / "Old", "new.stl")
    with pytest.raises(FixError, match="no longer empty"):
        delete_empty_folder(library, old)
    assert (old / "new.stl").is_file()


def test_delete_refuses_library_folder_and_outside(library, tmp_path):
    with pytest.raises(FixError):
        delete_empty_folder(library, library)
    outside = tmp_path / "outside"
    outside.mkdir()
    with pytest.raises(FixError):
        delete_empty_folder(library, outside)
    assert outside.is_dir()


# --- the problems list (FIX-03 to FIX-07) --------------------------------------------------------------

class FakeOpener:
    def __init__(self):
        self.calls = []

    def open(self, path):
        self.calls.append(("open", path))

    def reveal(self, path):
        self.calls.append(("reveal", path))


@pytest.fixture
def opener():
    return FakeOpener()


@pytest.fixture
def client(config_dir, library, opener):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache", opener=opener), base_url=BASE)


def fix(client, action, path="", next_page="/"):
    return client.post("/problems/fix", data={"action": action, "path": path, "next": next_page})


def problems_html(client):
    page = client.get("/").text
    match = re.search(r'<details class="problems".*?</details>', page, re.DOTALL)
    return unescape(match.group(0)) if match else ""


def test_list_offers_actions(client, library):
    """FIX-01 to FIX-03, FIX-06 in the list, with confirmations (FIX-04)."""
    put(library, "Dragon.stl", "Dragon.3mf")
    make_model(library, "Figures/Knight")
    (library / "Figures" / "Old").mkdir()
    (library / "Misc").mkdir()
    html = problems_html(client)
    assert html.count(">Show folder<") == 3
    assert 'data-confirm="Create the model folder Dragon with Dragon.3mf, Dragon.stl in the library folder?"' in html
    assert ">Create model folder(s)<" in html
    assert 'data-confirm="Delete the empty folder Figures/Old for good? It cannot be restored."' in html
    assert ">Delete folder<" in html
    assert ">Delete all empty folders<" in html
    assert "Delete 2 empty folders for good? Figures/Old, Misc. It cannot be restored." in html


def test_create_from_list_adopts_models(client, library):
    """AC-1, FIX-05: the rescan adopts the new folders."""
    put(library, "Dragon.stl", "Dragon.3mf", "Castle.stl")
    response = fix(client, "create-models", ".")
    assert response.status_code == 200
    assert sidecar(library / "Dragon")["title"] == "Dragon"
    assert sidecar(library / "Castle")["title"] == "Castle"
    page = response.text
    assert "Files outside any model folder" not in page
    assert "Created 2 model folders: Castle, Dragon." in unescape(page)


def test_create_from_list_category_folder(client, library):
    """AC-2."""
    knight = make_model(library, "Figures/Knight")
    before = sidecar(knight)
    put(library / "Figures", "Dragon.stl")
    fix(client, "create-models", "Figures")
    assert sidecar(library / "Figures" / "Dragon")["title"] == "Dragon"
    assert sidecar(knight) == before
    assert "Model folder inside another model folder" not in problems_html(client)


def test_delete_from_list(client, library):
    """AC-5."""
    make_model(library, "Figures/Knight")
    (library / "Figures" / "Old").mkdir()
    page = fix(client, "delete-folder", "Figures/Old").text
    assert not (library / "Figures" / "Old").exists()
    assert "Deleted the empty folder Figures/Old." in unescape(page)
    assert "Empty folder" not in problems_html(client)


def test_delete_refusal_shown(client, library):
    """AC-6."""
    (library / "Old" / ".git").mkdir(parents=True)
    page = unescape(fix(client, "delete-folder", "Old").text)
    assert "Old was not deleted: it holds the hidden folder .git." in page
    assert (library / "Old" / ".git").is_dir()


def test_delete_all_empty_folders(client, library):
    """AC-7."""
    for name in ("A", "B"):
        (library / name).mkdir()
    (library / "C" / ".git").mkdir(parents=True)
    page = unescape(fix(client, "delete-empty-all").text)
    assert not (library / "A").exists() and not (library / "B").exists()
    assert (library / "C").is_dir()
    assert "Deleted 2 empty folders." in page
    assert "C was not deleted: it holds the hidden folder .git." in page


def test_show_folder(client, library, opener):
    """AC-9."""
    (library / "Old").mkdir()
    assert fix(client, "reveal", "Old").status_code == 200
    assert opener.calls == [("reveal", library / "Old")]


def test_show_folder_not_offered_for_missing_folder(client, library):
    (library / "Old").mkdir()
    client.get("/")  # the index now reports Old
    (library / "Old").rmdir()
    assert ">Show folder<" not in problems_html(client)


def test_only_reported_problems_are_fixed(client, library, opener, tmp_path):
    """The server repeats every check: nothing outside the list, no fix the problem does not offer."""
    make_model(library, "Figures/Knight")
    put(library / "Figures" / "Knight" / "parts", "arm.stl")  # reported, but no fix
    (library / "Empty").mkdir()
    assert fix(client, "delete-folder", "Figures/Knight").status_code == 404
    assert fix(client, "create-models", "Figures/Knight/parts").status_code == 404
    assert fix(client, "delete-folder", "../outside").status_code == 404
    assert fix(client, "reveal", "Figures").status_code == 404  # not a reported problem
    assert fix(client, "unknown", "Empty").status_code == 404
    assert (library / "Figures" / "Knight").is_dir() and (library / "Empty").is_dir()
    assert opener.calls == []
