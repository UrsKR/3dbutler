"""Step 4a: discovery and automatic adoption on rescan (SPEC-004 ADD-01 to ADD-03, ADD-06 to ADD-09,
D-10, D-12; SPEC-001 LIB-13 AC-12; SPEC-017 CAT-08 AC-5) and removing a keyword from all models
(SPEC-007 KEY-10, AC-8)."""

import json
import plistlib
import re
import sys

import pytest
from conftest import NEEDS_SPACED_NAMES, STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.library import Library, ProblemKind, scan_library
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

WINDOWS = sys.platform == "win32"

BASE = "http://127.0.0.1:8765"
LABEL = "auto-adopted"


def folder(root, rel, *files):
    """A folder as the user drops it into the library: files, no sidecar."""
    directory = root / rel
    directory.mkdir(parents=True, exist_ok=True)
    for name in files:
        (directory / name).write_bytes(STL_BYTES)
    return directory


def sidecar(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))


def kinds(problems):
    return sorted((p.kind.name, p.path.name) for p in problems)


@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def rescan(client, next_page="/"):
    return client.post("/rescan", data={"next": next_page})


# --- adoption (ADD-01 to ADD-03, ADD-06, D-10) --------------------------------------------------

def test_rescan_adopts_new_folder(client, library):
    """AC-1."""
    hook = folder(library, "hook", "hook.stl")
    before = (hook / "hook.stl").read_bytes()
    page = rescan(client)
    data = sidecar(hook)
    assert data["title"] == "hook"
    assert data["keywords"] == [LABEL]
    assert (hook / "hook.stl").read_bytes() == before
    assert "1 model was adopted" in page.text
    assert ">hook<" in client.get("/").text


def test_start_and_browsing_adopt_nothing(client, library):
    """AC-2 (ADD-01, LIB-12)."""
    folder(library, "Home/hook", "hook.stl")
    before = snapshot(library)
    client.get("/")
    client.get("/keywords")
    client.get("/?q=hook")
    assert snapshot(library) == before


def test_library_read_adopts_nothing(library):
    """AC-2: building the index (application start) only reads."""
    folder(library, "Home/hook", "hook.stl")
    before = snapshot(library)
    Library(library)
    assert snapshot(library) == before


@NEEDS_SPACED_NAMES
def test_adoption_writes_only_the_sidecar(library):
    """ADD-03, LIB-12: no renames, even for names not following LIB-05."""
    folder(library, "Home/ hook v2 ", "Hook_final.STL", "readme.txt")
    before = snapshot(library)
    report = Library(library).refresh(adopt=True)
    after = snapshot(library)
    added = set(after) - set(before)
    assert added == {"Home/ hook v2 /3dbutler.json"}
    assert all(after[path] == value for path, value in before.items() if not path.startswith("Home/ hook v2 "))
    assert sidecar(library / "Home" / " hook v2 ")["title"] == "hook v2"
    assert len(report.adopted) == 1


def test_adopted_models_get_categories_from_location(library):
    """ADD-03, CAT-01."""
    folder(library, "Home/Kitchen/Lid rack", "lid.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    [model] = lib.models
    assert (model.category, model.subcategory) == ("Home", "Kitchen")


def test_freecad_only_folder_is_adopted(library):
    """A CAD file is a model file as well (FIL-01)."""
    folder(library, "Tools/Clamp", "clamp.FCStd")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert [m.record.title for m in lib.models] == ["Clamp"]


def test_link_files_become_source_links(library):
    """AC-17 (ADD-06): stored directly; the link file stays."""
    hook = folder(library, "hook", "hook.stl")
    (hook / "Printables.webloc").write_bytes(plistlib.dumps({"URL": "https://www.printables.com/model/1"}))
    (hook / "Other.url").write_text("[InternetShortcut]\nURL=https://example.com/2\n", encoding="utf-8")
    Library(library).refresh(adopt=True)
    assert sidecar(hook)["source_urls"] == ["https://example.com/2", "https://www.printables.com/model/1"]
    assert (hook / "Printables.webloc").exists()


def test_label_uses_existing_spelling(library):
    """KEY-04a: the library's spelling of the keyword is kept."""
    make_model(library, "Home/Old", keywords=["Auto-adopted"])
    hook = folder(library, "Home/hook", "hook.stl")
    Library(library).refresh(adopt=True)
    assert sidecar(hook)["keywords"] == ["Auto-adopted"]


def test_existing_models_unchanged_by_rescan(library):
    """LIB-12."""
    model = make_model(library, "Home/Shelf")
    before = (model / "3dbutler.json").read_bytes()
    Library(library).refresh(adopt=True)
    assert (model / "3dbutler.json").read_bytes() == before


def test_adoption_failure_is_reported(library, monkeypatch):
    """ADD-07: a folder that cannot be written to is reported, the rest is adopted."""
    from threedbutler import discovery

    folder(library, "Home/a", "a.stl")
    folder(library, "Home/b", "b.stl")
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


# --- not adoptable (ADD-02, ADD-07 a; LIB-13; CAT-08 withdrawn with SPEC-048) ---------------------

def test_nested_candidates_are_not_adopted(library):
    """AC-3; SPEC-001 AC-12. (SPEC-017 AC-5 withdrawn: deep candidates are adopted, SPEC-048 AC-1.)"""
    folder(library, "Home/Shelf", "a.stl")
    folder(library, "Home/Shelf/Variant", "b.stl")
    before = snapshot(library)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert snapshot(library) == before
    assert lib.models == []
    assert lib.problems == [] and [q.path.name for q in lib.questions] == ["Shelf"]  # SPEC-050 CLN-01


def test_folder_inside_model_belongs_to_it(library):
    """SPEC-059 SUB-01 (revises LIB-13): a folder with model files inside an existing model is no model."""
    make_model(library, "Home/Shelf")
    folder(library, "Home/Shelf/STL", "b.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert not (library / "Home" / "Shelf" / "STL" / "3dbutler.json").exists()
    assert lib.problems == []
    assert "STL/b.stl" in [f.name for f in lib.models[0].files]


def test_candidate_containing_model_is_not_adopted(library):
    """LIB-13: a folder with model files that contains an existing model."""
    folder(library, "Home", "loose.stl")
    make_model(library, "Home/Shelf")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert not (library / "Home" / "3dbutler.json").exists()
    assert ("NESTED", "Home") in kinds(lib.problems)


def test_files_in_root_are_never_a_model(library):
    """The root is never a model (ADD-07 c)."""
    (library / "loose.stl").write_bytes(STL_BYTES)
    lib = Library(library)
    lib.refresh(adopt=True)
    assert not (library / "3dbutler.json").exists()
    assert [(p.kind, p.path) for p in lib.problems] == [(ProblemKind.LOOSE_FILES, library)]


# --- reported without change (ADD-07 c to f) ----------------------------------------------------

def test_notes_on_the_library(library):
    """ADD-07 (c) to (f)."""
    make_model(library, "Home/Shelf")
    (library / "Home" / "notes.pdf").write_bytes(b"x")  # (c) in a category folder
    (library / "Home" / "Empty").mkdir()  # (d)
    (library / "Home" / "Empty" / ".DS_Store").write_bytes(b"x")  # hidden files do not count (LIB-18)
    if not WINDOWS:  # (e), still adopted; such a name cannot exist on Windows
        folder(library, "Home/ Spaced ", "x.stl")
    step = library / "Home" / "Step only"
    step.mkdir()
    (step / "manual.pdf").write_bytes(b"x")  # (f); an other file (STEP became a model file with SPEC-021)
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
    folder(library, "Home/Shelf", "a.stl")
    folder(library, "Home/Shelf/Variant", "b.stl")
    result = scan_library(library)
    assert result.problems == [] and [q.path.name for q in result.questions] == ["Shelf"]  # SPEC-050 CLN-01


# --- overview (ADD-07, ADD-09, D-12) -------------------------------------------------------------

def test_rescan_message_on_the_page_it_was_started_from(client, library):
    """ADD-09, OVR-11: the details page is shown again, with the message."""
    model = make_model(library, "Home/Shelf", id="0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71")
    folder(library, "Home/hook", "hook.stl")
    folder(library, "Home/clip", "clip.stl")
    page = rescan(client, "/models/0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71")
    assert page.url.path == "/models/0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
    assert "2 models were adopted" in page.text
    assert 'href="/?adopted=last"' in page.text
    assert model.exists()


def test_link_shows_exactly_the_models_adopted_by_the_last_rescan(client, library):
    """ADD-09: not the ones adopted before, even if they still carry the label."""
    folder(library, "Home/hook", "hook.stl")
    rescan(client)
    folder(library, "Home/clip", "clip.stl")
    rescan(client)
    page = client.get("/?adopted=last").text
    assert ">clip<" in page and ">hook<" not in page
    assert ">clip<" in client.get("/?kw=auto-adopted").text and ">hook<" in client.get("/?kw=auto-adopted").text


def test_rescan_without_adoption_shows_no_message(client, library):
    make_model(library, "Home/Shelf")
    assert "adopted" not in rescan(client).text


def test_warnings_grouped_and_open_after_rescan(client, library):
    """AC-3, D-12."""
    folder(library, "Home/Shelf", "a.stl")
    folder(library, "Home/Shelf/Variant", "b.stl")
    folder(library, "Home/Desk", "c.stl")
    folder(library, "Home/Desk/Legs", "d.stl")
    make_model(library, "Home/Shelf/Old")  # with records, they are categories and not asked about (SPEC-050)
    make_model(library, "Home/Desk/Old")
    page = rescan(client).text
    assert re.search(r'<details class="problems"[^>]* open>', page)
    assert "4 folders could not be adopted" in page
    assert "Home/Shelf/Variant" in page and "Home/Desk/Legs" in page
    assert not re.search(r'<details class="problems"[^>]* open>', client.get("/").text)  # only right after it


def test_message_counts_are_grammatical(client, library):
    """NFR-11."""
    make_model(library, "Home/Shelf")
    folder(library, "Home", "loose.stl")  # model files next to a model (LIB-13)
    assert "1 folder could not be adopted" in rescan(client).text


# --- SPEC-007 KEY-10 -----------------------------------------------------------------------------

def test_remove_keyword_from_all_models(client, library):
    """SPEC-007 AC-8."""
    models = [make_model(library, f"Home/M{i}", keywords=[LABEL, "desk"]) for i in range(3)]
    page = client.get("/keywords").text
    assert 'data-confirm="Remove “auto-adopted” from 3 models?' in page
    response = client.post("/keywords/remove", data={"name": LABEL})
    assert response.status_code == 200
    assert "Removed “auto-adopted” from 3 models." in response.text
    assert all(sidecar(m)["keywords"] == ["desk"] for m in models)
    assert ">auto-adopted<" not in client.get("/keywords").text


def test_remove_keyword_not_offered_for_categories(client, library):
    """KEY-10, CAT-11."""
    make_model(library, "Home/Shelf", keywords=["desk"])
    page = client.get("/keywords").text
    assert page.count('action="/keywords/remove"') == 1
    response = client.post("/keywords/remove", data={"name": "Home"})
    assert response.status_code == 400
    assert (library / "Home" / "Shelf").is_dir()


def test_remove_keyword_ignores_case(client, library):
    model = make_model(library, "Home/Shelf", keywords=["Auto-Adopted"])
    client.post("/keywords/remove", data={"name": LABEL})
    assert sidecar(model)["keywords"] == []
