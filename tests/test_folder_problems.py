"""The list of problems and its fixes (specs/areas/sorting.md, ADD-07, ADD-50, FIX-01 to FIX-06)."""

import html
import re
import sys
from html import unescape
from pathlib import Path

import pytest
from conftest import (
    NEEDS_RESERVED_CHARACTERS,
    STL_BYTES,
    client_for,
    make_model,
    put,
    put_model,
    sidecar,
    snapshot,
)

from threedbutler.folder_fixes import (
    FixError,
    create_model_folders,
    delete_empty_folder,
    plan_member_folders,
    plan_model_folders,
)
from threedbutler.groups import GroupRecord, write_group_record
from threedbutler.ignoring import ignore_files
from threedbutler.library import Library, ProblemKind, scan_library

WINDOWS = sys.platform == "win32"


def kinds(problems):
    return sorted((p.kind.name, p.path.name) for p in problems)


def rescan(client, next_page="/"):
    return client.post("/rescan", data={"next": next_page})


def problem_list(web):
    """The list in the overview: heading -> entries."""
    page = web.get("/").text
    if 'id="problems"' not in page:
        return {}
    part = page.split('id="problems"')[1].split("</details>")[0]
    found = {}
    for head, body in re.findall(r"<h3>(.*?) · \d+</h3>(.*?)</ul>", part, re.DOTALL):
        found[html.unescape(head)] = [html.unescape(re.sub(r"<[^>]+>", "", entry)).strip()
                                      for entry in re.findall(r"<li>(<code>.*?</code>[^<]*)", body)]
    return found


def problem(root, kind, path):
    return next((p for p in scan_library(root).problems if p.kind is kind and p.path == path), None)


@pytest.fixture
def opening_client(config_dir, library, opener):
    return client_for(config_dir, library, opener=opener)


def problems_html(opening_client):
    page = opening_client.get("/").text
    match = re.search(r'<details class="problems".*?</details>', page, re.DOTALL)
    return unescape(match.group(0)) if match else ""


def fix(opening_client, action, path="", next_page="/"):
    return opening_client.post("/problems/fix", data={"action": action, "path": path, "next": next_page})


def adopted(library):
    return sorted(p.parent.relative_to(library).as_posix() for p in library.rglob("3dbutler.json"))


def fix_problem(web, action, path, **more):
    return web.post("/problems/fix", data={"action": action, "path": path, "next": "/", **more})


# --- what is reported (ADD-07, ADD-50) ----------------------------------------------------------------------

def test_adoption_failure_is_reported(library, monkeypatch):
    """ADD-07: a folder that cannot be written to is reported, the rest is adopted."""
    from threedbutler import discovery

    put(library / "Home/a", "a.stl")
    put(library / "Home/b", "b.stl")
    real = discovery.write_sidecar

    def write(directory, record):
        if directory.name == "a":
            raise PermissionError(13, "Permission denied")
        real(directory, record)

    monkeypatch.setattr(discovery, "write_sidecar", write)
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert [m.record.title for m in lib.models] == ["b"]
    assert [(p.kind, p.path.name) for p in report.failed] == [(ProblemKind.ADOPTION_FAILED, "a")]
    assert "Permission denied" in report.failed[0].detail


def test_nested_candidates_are_not_adopted(library):
    """AC-SRT-19."""
    put(library / "Home/Shelf", "a.stl")
    put(library / "Home/Shelf/Variant", "b.stl")
    before = snapshot(library)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert snapshot(library) == before
    assert lib.models == []
    assert lib.problems == [] and [q.path.name for q in lib.questions] == ["Shelf"]  # CLN-01


def test_candidate_containing_model_is_not_adopted(library):
    """LIB-13: a folder with model files that contains an existing model."""
    put(library / "Home", "loose.stl")
    make_model(library, "Home/Shelf")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert not (library / "Home" / "3dbutler.json").exists()
    assert ("NESTED", "Home") in kinds(lib.problems)


def test_files_in_root_are_never_a_model(library):
    """ADD-50: files directly in the library folder."""
    (library / "loose.stl").write_bytes(STL_BYTES)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert not (library / "3dbutler.json").exists()
    assert [(p.kind, p.path) for p in lib.problems] == [(ProblemKind.LOOSE_FILES, library)]


def test_notes_on_the_library(library):
    """ADD-07 (c) to (f)."""
    make_model(library, "Home/Shelf")
    (library / "Home" / "notes.pdf").write_bytes(b"x")  # (c) in a category folder
    (library / "Home" / "Empty").mkdir()  # (d)
    (library / "Home" / "Empty" / ".DS_Store").write_bytes(b"x")  # hidden files do not count (LIB-18)
    if not WINDOWS:  # (e), still adopted; such a name cannot exist on Windows
        put(library / "Home/ Spaced ", "x.stl")
    step = library / "Home" / "Step only"
    step.mkdir()
    (step / "manual.pdf").write_bytes(b"x")  # (f); an other file
    lib = Library(library)
    report = lib.refresh(adopt=True)
    assert len(report.adopted) == (0 if WINDOWS else 1)
    expected = [("EMPTY_FOLDER", "Empty"), ("LOOSE_FILES", "Home"), ("ODD_NAME", " Spaced "),
                ("ONLY_OTHER_FILES", "Step only")]
    assert kinds(lib.problems) == [k for k in expected if not (WINDOWS and k[0] == "ODD_NAME")]


def test_files_in_subfolders_of_models_are_not_reported(library):
    """Files in a model's own sub-folders belong to it (e.g. images)."""
    model = make_model(library, "Home/Shelf")
    (model / "images").mkdir()
    (model / "images" / "photo.jpg").write_bytes(b"x")
    assert scan_library(library).problems == []


def test_problems_are_reported_at_start_too(library):
    """Reading the library reports the same, without adopting (ADD-07, LIB-12)."""
    put(library / "Home/Shelf", "a.stl")
    put(library / "Home/Shelf/Variant", "b.stl")
    result = scan_library(library)
    assert result.problems == [] and [q.path.name for q in result.questions] == ["Shelf"]  # CLN-01


def test_warnings_grouped_and_open_after_rescan(client, library):
    """AC-SRT-19 (ADD-07)."""
    put(library / "Home/Shelf", "a.stl")
    put(library / "Home/Shelf/Variant", "b.stl")
    put(library / "Home/Desk", "c.stl")
    put(library / "Home/Desk/Legs", "d.stl")
    make_model(library, "Home/Shelf/Old")  # with records, they are categories and not asked about (CLN-32)
    make_model(library, "Home/Desk/Old")
    page = rescan(client).text
    assert re.search(r'<details class="problems"[^>]* open>', page)
    assert "4 folders could not be adopted" in page
    assert "Home/Shelf/Variant" in page and "Home/Desk/Legs" in page
    assert not re.search(r'<details class="problems"[^>]* open>', client.get("/").text)  # only right after it


def test_nested_folders_have_a_text_per_case(library, config_dir):
    """ADD-50."""
    put(library / "Box", "box.stl")
    put(library / "Box" / "Lid", "lid.stl")
    put_model(library, "Box/Knight", "knight.stl")  # with a record, the folder is not asked about (CLN-32)
    broken = library / "Broken"
    put(broken, "b.stl")
    (broken / "3dbutler.json").write_text("{", encoding="utf-8")
    put_model(library, "Broken/Inner", "i.stl")
    page = client_for(config_dir, library).get("/").text
    for text in ("Not adopted: has model files of its own and models in its sub-folders",
                 "Not adopted: inside a folder that has model files of its own",
                 "Not shown: a model inside another model"):
        assert f"<h3>{text} · 1</h3>" in page


def test_a_folder_that_cannot_be_read_is_a_problem(web, library, locked_folder):
    """AC-SRT-25: in a model and in a category; everything else stays usable."""
    lamp = make_model(library, "Lamp")
    make_model(library, "Hook")
    put(library, "Lamp/images/photo.stl", "Secret/x.stl")
    locked_folder(lamp / "images")
    locked_folder(library / "Secret")
    page = web.get("/")
    assert page.status_code == 200 and "Lamp" in page.text and "Hook" in page.text
    assert problem_list(web) == {"Cannot be read": ["Lamp/images: Permission denied", "Secret: Permission denied"]}
    address = f"/models/{sidecar(lamp)['id']}"
    for path in (address, f"{address}/part-names", f"{address}/delete"):
        assert web.get(path).status_code == 200, path
    assert "model.stl" in web.get(address).text
    assert web.post("/rescan").status_code == 303 and web.get("/").status_code == 200


def test_headings(web, library):
    """AC-SRT-31."""
    make_model(library, "A", id="6e0c7a1e-0000-4000-8000-000000000d01")
    make_model(library, "B", id="6e0c7a1e-0000-4000-8000-000000000d01")
    (make_model(library, "C") / "3dbutler.json").write_text("{broken", encoding="utf-8")
    assert list(problem_list(web)) == ["Details cannot be read", "Not shown: a copy with the same ID as another model"]


def test_an_unreadable_record_around_a_model_stays_a_problem(web, library):
    """AC-FLD-11: nothing is asked, and the record can be repaired."""
    make_model(library, "Box")
    make_model(library, "Box/Lid")
    (library / "Box/3dbutler.json").write_text("{x", encoding="utf-8")
    web.post("/rescan")
    page = html.unescape(web.get("/").text)
    assert "Details cannot be read" in page and "not sure about" not in page
    assert (library / "Box/3dbutler.json").read_text(encoding="utf-8") == "{x"


# --- which problems offer which fix (FIX-01, FIX-02) --------------------------------------------------------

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
    make_model(model, "parts")  # with a record of its own (SUB-01)
    (model / "3dbutler.json").write_text("{", encoding="utf-8")  # a readable one is asked about (CLN-25)
    assert problem(library, ProblemKind.INNER_MODEL, model / "parts").fix == ""


def test_empty_folder_offers_delete(library):
    (library / "Figures" / "Old").mkdir(parents=True)
    make_model(library, "Figures/Knight")
    assert problem(library, ProblemKind.EMPTY_FOLDER, library / "Figures" / "Old").fix == "delete-folder"


# --- "Create model folder" (FIX-01) -------------------------------------------------------------------------

def test_plan_groups_by_name_ignoring_case(library):
    """AC-SRT-21: model files grouped by name without extension; other files of the same name move along."""
    put(library, "Dragon.stl", "dragon.3MF", "Dragon.txt", "notes.txt", "Castle.stl")
    assert plan_model_folders(library) == [("Castle", ["Castle.stl"]),
                                           ("Dragon", ["Dragon.stl", "dragon.3MF", "Dragon.txt"])]


def test_plan_ignores_hidden_files_and_folders(library):
    put(library, "Dragon.stl", ".Dragon.stl", ".DS_Store")
    make_model(library, "Figures/Knight")
    assert plan_model_folders(library) == [("Dragon", ["Dragon.stl"])]


def test_plan_avoids_collisions(library):
    """AC-SRT-21: an existing folder of that name gets ' (2)'."""
    put(library, "Dragon.stl")
    (library / "Dragon").mkdir()
    assert plan_model_folders(library) == [("Dragon (2)", ["Dragon.stl"])]


@NEEDS_RESERVED_CHARACTERS
def test_plan_names_by_lib05(library):
    """AC-SRT-21: LIB-05 naming of a file name with a character not allowed in folder names (not on Windows,
    where such a file cannot exist)."""
    put(library, "a:b.stl")
    assert plan_model_folders(library) == [("a-b", ["a:b.stl"])]


def test_model_folders_follow_the_rule_of_splitting(library):
    """AC-SRT-26; the member folders of a group do not (GRP-32)."""
    names = ("goblin.stl", "goblin_supported.stl", "goblin_notes.txt", "orc.stl")
    put(library, *names)
    assert plan_model_folders(library) == [
        ("goblin", ["goblin.stl", "goblin_supported.stl", "goblin_notes.txt"]), ("orc", ["orc.stl"])]
    group = library / "Group"
    put(group, *names)
    write_group_record(group, GroupRecord.new("Group"))
    assert [name for name, _ in plan_member_folders(group)] == ["goblin", "goblin_supported", "orc"]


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


def test_create_model_folders_leaves_ignored_files(library, config_dir):
    make_model(library, "Set/Base")
    for name in ("a.stl", "b.stl"):
        (library / "Set" / name).write_bytes(b"x")
    ignore_files(library / "Set", ["b.stl"])
    client_for(config_dir, library).post("/problems/fix", data={"action": "create-models", "path": "Set"})
    assert (library / "Set" / "a" / "a.stl").is_file() and (library / "Set" / "b.stl").is_file()


# --- "Delete folder" (FIX-02) -------------------------------------------------------------------------------

def test_delete_folder_with_ignored_files(library):
    """AC-SRT-22."""
    old = library / "Old"
    old.mkdir()
    (old / ".DS_Store").write_bytes(b"x")
    delete_empty_folder(library, old)
    assert not old.exists()


def test_delete_refuses_hidden_subfolder(library):
    """AC-SRT-22."""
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


# --- the list of problems (FIX-01 to FIX-06) ----------------------------------------------------------------

def test_list_offers_actions(opening_client, library):
    """FIX-01 to FIX-03, FIX-06 in the list, with confirmations (FIX-04)."""
    put(library, "Dragon.stl", "Dragon.3mf")
    make_model(library, "Figures/Knight")
    (library / "Figures" / "Old").mkdir()
    (library / "Misc").mkdir()
    html = problems_html(opening_client)
    assert html.count(">Show folder<") == 3
    assert 'data-confirm="Create the model folder Dragon with Dragon.3mf, Dragon.stl in the library folder?"' in html
    assert ">Create model folder<" in html
    assert 'data-confirm="Delete the empty folder Figures/Old for good? It cannot be restored."' in html
    assert ">Delete folder<" in html
    assert ">Delete all empty folders<" in html
    assert "Delete 2 empty folders for good? Figures/Old, Misc. It cannot be restored." in html


def test_create_from_list_adopts_models(opening_client, library):
    """AC-SRT-21, FIX-05: the rescan adopts the new folders."""
    put(library, "Dragon.stl", "Dragon.3mf", "Castle.stl")
    response = fix(opening_client, "create-models", ".")
    assert response.status_code == 200
    assert sidecar(library / "Dragon")["title"] == "Dragon"
    assert sidecar(library / "Castle")["title"] == "Castle"
    page = response.text
    assert "Files outside any model folder" not in page
    assert "Created 2 model folders: Castle, Dragon." in unescape(page)


def test_create_from_list_category_folder(opening_client, library):
    """FIX-01: in a folder that holds models."""
    knight = make_model(library, "Figures/Knight")
    before = sidecar(knight)
    put(library / "Figures", "Dragon.stl")
    fix(opening_client, "create-models", "Figures")
    assert sidecar(library / "Figures" / "Dragon")["title"] == "Dragon"
    assert sidecar(knight) == before
    assert "Model folder inside another model folder" not in problems_html(opening_client)


def test_delete_from_list(opening_client, library):
    """AC-SRT-22."""
    make_model(library, "Figures/Knight")
    (library / "Figures" / "Old").mkdir()
    page = fix(opening_client, "delete-folder", "Figures/Old").text
    assert not (library / "Figures" / "Old").exists()
    assert "Deleted the empty folder Figures/Old." in unescape(page)
    assert "Empty folder" not in problems_html(opening_client)


def test_delete_refusal_shown(opening_client, library):
    """AC-SRT-22."""
    (library / "Old" / ".git").mkdir(parents=True)
    page = unescape(fix(opening_client, "delete-folder", "Old").text)
    assert "Old was not deleted: it holds the hidden folder .git." in page
    assert (library / "Old" / ".git").is_dir()


def test_delete_all_empty_folders(opening_client, library):
    """AC-SRT-22."""
    for name in ("A", "B"):
        (library / name).mkdir()
    (library / "C" / ".git").mkdir(parents=True)
    page = unescape(fix(opening_client, "delete-empty-all").text)
    assert not (library / "A").exists() and not (library / "B").exists()
    assert (library / "C").is_dir()
    assert "Deleted 2 empty folders." in page
    assert "C was not deleted: it holds the hidden folder .git." in page


def test_show_folder(opening_client, library, opener):
    """AC-SRT-20."""
    (library / "Old").mkdir()
    assert fix(opening_client, "reveal", "Old").status_code == 200
    assert opener.calls == [("reveal", library / "Old")]


def test_show_folder_not_offered_for_missing_folder(opening_client, library):
    (library / "Old").mkdir()
    opening_client.get("/")  # the index now reports Old
    (library / "Old").rmdir()
    assert ">Show folder<" not in problems_html(opening_client)


def test_only_reported_problems_are_fixed(opening_client, library, opener, tmp_path):
    """The server repeats every check: nothing outside the list, no fix the problem does not offer."""
    make_model(library, "Figures/Knight")
    put(library / "Figures" / "Knight" / "parts", "arm.stl")  # reported, but no fix
    (library / "Empty").mkdir()
    assert fix(opening_client, "delete-folder", "Figures/Knight").status_code == 404
    assert fix(opening_client, "create-models", "Figures/Knight/parts").status_code == 404
    assert fix(opening_client, "delete-folder", "../outside").status_code == 404
    assert fix(opening_client, "reveal", "Figures").status_code == 404  # not a reported problem
    assert fix(opening_client, "unknown", "Empty").status_code == 404
    assert (library / "Figures" / "Knight").is_dir() and (library / "Empty").is_dir()
    assert opener.calls == []


# --- only the folder concerned is adopted (FIX-05) ----------------------------------------------------------

def test_deleting_an_empty_folder_adopts_nothing(web, library):
    """AC-SRT-30, ADD-01."""
    (library / "Empty").mkdir()
    web.get("/")
    put(library, "New/new.stl")
    fix_problem(web, "delete-folder", "Empty")
    assert not (library / "Empty").exists() and adopted(library) == []
    web.post("/rescan")
    assert adopted(library) == ["New"]


def test_creating_model_folders_adopts_only_there(web, library):
    """AC-SRT-30."""
    put(library, "goblin.stl")
    make_model(library, "Figures/Knight")
    put(library, "Figures/orc.stl")
    web.get("/")
    put(library, "New/new.stl")
    fix_problem(web, "create-models", "Figures")
    assert adopted(library) == ["Figures/Knight", "Figures/orc"]
    fix_problem(web, "create-models", ".")
    assert adopted(library) == ["Figures/Knight", "Figures/orc", "goblin"]


# --- Create model folder (FIX-01) ---------------------------------------------------------------------------

def test_loose_obj_in_root_offers_create(library):
    """AC-SRT-21."""
    put(library, "Shelf.obj")
    problem = next(p for p in scan_library(library).problems if p.kind is ProblemKind.LOOSE_FILES)
    assert problem.fix == "create-models"


def test_loose_scad_in_root_offers_create(library):
    put(library, "Clamp.scad")
    problem = next(p for p in scan_library(library).problems if p.kind is ProblemKind.LOOSE_FILES)
    assert problem.fix == "create-models"


# --- discovery and problems (AC-TYP-03, AC-SRT-21) ----------------------------------------------------------

def test_problem_text_names_obj():
    from threedbutler.library import ProblemKind as Kind
    assert Kind.ONLY_OTHER_FILES.value.startswith("Folder with only other files, no FCStd, 3MF, STL, OBJ")
