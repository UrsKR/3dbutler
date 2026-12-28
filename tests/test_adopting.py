"""Folders that the user has put into the library (specs/areas/adding.md, ADD-01, ADD-03, ADD-09, SUB-09)."""

import html
import json
import plistlib

from conftest import (
    NEEDS_SPACED_NAMES,
    client_for,
    make_group,
    make_model,
    put,
    put_model,
    sidecar,
    snapshot,
    tree,
)

from threedbutler.library import Library

LABEL = "auto-adopted"
ID = "7f0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e20"


def rescan(client, next_page="/"):
    return client.post("/rescan", data={"next": next_page})


def former_library(root):
    """A library with everything 3D Butler writes: models, a group with a member, an ignored file and folder."""
    make_model(root, "Home/Hook", title="Wall hook", files=("hook.stl", "old.stl"), keywords=["gift"])
    (root / "Home/Hook/3dbutler-ignore.json").write_text(
        json.dumps({"schema_version": 1, "files": ["old.stl"]}), encoding="utf-8")
    make_model(root, "Home/Shelf/Board", title="Long board", creator_name="Jo Example")
    make_group(root, "Home/Shelf", "9a1e0c6e-0000-4000-8000-000000000c01", title="Shelf system")
    put(root, "Junk/junk.stl")
    (root / "Junk/3dbutler-ignore.json").write_text(json.dumps({"schema_version": 1, "folder": True}), encoding="utf-8")


# --- adoption (ADD-01, ADD-03, ADD-06) ----------------------------------------------------------------------

def test_rescan_adopts_new_folder(client, library):
    """AC-ADD-01."""
    hook = put(library / "hook", "hook.stl")
    before = (hook / "hook.stl").read_bytes()
    page = rescan(client)
    data = sidecar(hook)
    assert data["title"] == "hook"
    assert data["keywords"] == [LABEL]
    assert (hook / "hook.stl").read_bytes() == before
    assert "1 model was adopted" in page.text
    assert ">hook<" in client.get("/").text


def test_start_and_browsing_adopt_nothing(client, library):
    """AC-ADD-02 (ADD-01, LIB-12)."""
    put(library / "Home/hook", "hook.stl")
    before = snapshot(library)
    client.get("/")
    client.get("/keywords")
    client.get("/?q=hook")
    assert snapshot(library) == before


def test_library_read_adopts_nothing(library):
    """AC-ADD-02: building the index (application start) only reads."""
    put(library / "Home/hook", "hook.stl")
    before = snapshot(library)
    Library(library)
    assert snapshot(library) == before


@NEEDS_SPACED_NAMES
def test_adoption_writes_only_the_sidecar(library):
    """ADD-03, LIB-12: no renames, even for names not following LIB-05."""
    put(library / "Home/ hook v2 ", "Hook_final.STL", "readme.txt")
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
    put(library / "Home/Kitchen/Lid rack", "lid.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    [model] = lib.models
    assert model.path == ("Home", "Kitchen")


def test_link_files_give_an_adopted_model_its_source_links(library):
    """AC-ADD-03 (ADD-06): stored directly; the link file stays."""
    hook = put(library / "hook", "hook.stl")
    (hook / "Printables.webloc").write_bytes(plistlib.dumps({"URL": "https://www.printables.com/model/1"}))
    (hook / "Other.url").write_text("[InternetShortcut]\nURL=https://example.com/2\n", encoding="utf-8")
    Library(library).refresh(adopt=True)
    assert sidecar(hook)["source_urls"] == ["https://example.com/2", "https://www.printables.com/model/1"]
    assert (hook / "Printables.webloc").exists()


def test_label_uses_existing_spelling(library):
    """KEY-04a: the library's spelling of the keyword is kept."""
    make_model(library, "Home/Old", keywords=["Auto-adopted"])
    hook = put(library / "Home/hook", "hook.stl")
    Library(library).refresh(adopt=True)
    assert sidecar(hook)["keywords"] == ["Auto-adopted"]


def test_existing_models_unchanged_by_rescan(library):
    """LIB-12."""
    model = make_model(library, "Home/Shelf")
    before = (model / "3dbutler.json").read_bytes()
    Library(library).refresh(adopt=True)
    assert (model / "3dbutler.json").read_bytes() == before


def test_folder_inside_model_belongs_to_it(library):
    """SUB-01: a folder with model files inside an existing model is no model."""
    make_model(library, "Home/Shelf")
    put(library / "Home/Shelf/STL", "b.stl")
    lib = Library(library)
    lib.refresh(adopt=True)
    assert not (library / "Home" / "Shelf" / "STL" / "3dbutler.json").exists()
    assert lib.problems == []
    assert "STL/b.stl" in [f.name for f in lib.models[0].files]


def test_an_adopted_folder_is_called_as_it_is(web, library):
    """ADD-03: nothing is renamed, and files named after the folder are still recognized."""
    put(library, "Lid  rack/Lid  rack - left.stl")
    web.post("/rescan")
    assert sidecar(library / "Lid  rack")["title"] == "Lid  rack"


def test_an_existing_library_is_taken_over_unchanged(web, library):
    """Chosen as the library folder: all records count, and neither opening nor a rescan changes a file."""
    former_library(library)
    before = tree(library)
    for _ in range(2):
        page = html.unescape(web.get("/").text)
        assert "Wall hook" in page and "Shelf system" in page and "junk" not in page.lower().split("<main")[1]
        web.post("/rescan")
    assert tree(library) == before


# --- the message (ADD-09, SUB-09) ---------------------------------------------------------------------------

def test_rescan_message_on_the_page_it_was_started_from(client, library):
    """ADD-09, OVR-11: the details page is shown again, with the message."""
    model = make_model(library, "Home/Shelf", id="0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71")
    put(library / "Home/hook", "hook.stl")
    put(library / "Home/clip", "clip.stl")
    page = rescan(client, "/models/0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71")
    assert page.url.path == "/models/0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
    assert "2 models were adopted" in page.text
    assert 'href="/?adopted=last"' in page.text
    assert model.exists()


def test_link_shows_exactly_the_models_adopted_by_the_last_rescan(client, library):
    """ADD-09: not the ones adopted before, even if they still carry the label."""
    put(library / "Home/hook", "hook.stl")
    rescan(client)
    put(library / "Home/clip", "clip.stl")
    rescan(client)
    page = client.get("/?adopted=last").text
    assert ">clip<" in page and ">hook<" not in page
    assert ">clip<" in client.get("/?kw=auto-adopted").text and ">hook<" in client.get("/?kw=auto-adopted").text


def test_rescan_without_adoption_shows_no_message(client, library):
    make_model(library, "Home/Shelf")
    assert " adopted" not in rescan(client).text  # "1 model was adopted"


def test_message_counts_are_grammatical(client, library):
    """NFR-11."""
    make_model(library, "Home/Shelf")
    put(library / "Home", "loose.stl")  # model files next to a model (LIB-13)
    assert "1 folder could not be adopted" in rescan(client).text


def test_rescan_report_names_the_models(library, config_dir):
    """AC-ADD-04 (SUB-09)."""
    put_model(library, "Knight", "knight.stl", "Base/base.stl", id=ID)
    page = client_for(config_dir, library).post("/rescan", data={"next": "/"}).text
    assert "1 model gained the files of its sub-folders: Knight." in page
