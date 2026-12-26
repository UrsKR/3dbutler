"""Step 20g: dissolving a folder and the review of the user interface (SPEC-060 SPL-12 to SPL-15, AC-10 to AC-12;
SPEC-050 CLN-19 to CLN-22)."""

import json
import re

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient
from test_step_20a import form, run, tree

from threedbutler import splitting
from threedbutler.ignoring import IGNORE_NAME, ignore_files, ignore_folder
from threedbutler.library import scan_library
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.splitting import DISSOLVE, SEPARATE, SplitRefused, cannot_dissolve, propose_split
from threedbutler.web.app import create_app

ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e30"


@pytest.fixture
def bundle(library):
    return make_model(library, "Minis/Bundle", id=ID, files=("cat.stl", "dog.stl", "readme.txt"),
                      creator_name="Mini Maker", keywords=["fantasy"])


@pytest.fixture
def web(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765")


def put(root, *names):
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(STL_BYTES)


def dissolve(library, directory, **rest):
    split = propose_split(directory, result=DISSOLVE)
    split.rest.update(rest)
    return run(library, directory, split)


def inside(folder):
    return sorted(p.name for p in folder.iterdir())


# --- SPL-12, SPL-13 ----------------------------------------------------------------------------------------

def test_dissolve(library, bundle):
    """AC-10."""
    outcome = dissolve(library, bundle)
    assert inside(library / "Minis") == ["cat", "dog"]
    for name in ("cat", "dog"):
        folder = library / "Minis" / name
        assert inside(folder) == ["3dbutler.json", f"{name}.stl", "readme.txt"]
        record = read_sidecar(folder)
        assert (record.title, record.creator_name, record.keywords) == (name, "Mini Maker", ["fantasy"])
    assert outcome.directory == library / "Minis" and outcome.left is None and outcome.not_deleted == []
    assert scan_library(library).problems == []


def test_a_taken_name_is_refused(library, bundle):
    """AC-11."""
    split = propose_split(bundle, result=DISSOLVE)
    make_model(library, "Minis/Cat")
    before = tree(library)
    with pytest.raises(SplitRefused, match="already exists in “Minis”"):
        run(library, bundle, split)
    assert tree(library) == before


def test_the_proposal_has_free_names(library, bundle):
    make_model(library, "Minis/Cat")
    assert [m.title for m in propose_split(bundle, result=DISSOLVE).models] == ["cat (2)", "dog"]


@pytest.mark.parametrize("name", ["Bundle", "bundle"])
def test_the_folders_own_name(library, bundle, name):
    split = propose_split(bundle, result=DISSOLVE)
    split.models[0].title = name
    run(library, bundle, split)
    assert inside(library / "Minis") == sorted([name, "dog"])
    assert inside(library / "Minis" / name) == ["3dbutler.json", "cat.stl", "readme.txt"]


def test_deleted_and_moved_files(library):
    directory = make_model(library, "Bundle", files=("a.stl", "b.stl", "notes.txt", "offer.pdf"))
    split = propose_split(directory, result=DISSOLVE)
    assert split.rest == {"notes.txt": "copy", "offer.pdf": "copy"}
    split.models[1].files.append("notes.txt")
    split.rest = {"offer.pdf": "delete"}
    run(library, directory, split)
    assert inside(library) == ["a", "b"]
    assert inside(library / "a") == ["3dbutler.json", "a.stl"]
    assert inside(library / "b") == ["3dbutler.json", "b.stl", "notes.txt"]


@pytest.mark.parametrize(("name", "choice"), [("readme.txt", "leave"), ("readme.txt", "ignore"),
                                              ("readme.txt", "own"), ("cat.stl", "ignore"), ("cat.stl", "copy"),
                                              ("cat.stl", "delete")])
def test_nothing_can_stay_in_the_folder(library, bundle, name, choice):
    split = propose_split(bundle, result=DISSOLVE)
    split.models = [m for m in split.models if name not in m.files]
    split.rest[name] = choice
    before = tree(library)
    with pytest.raises(SplitRefused, match=name):
        run(library, bundle, split)
    assert tree(library) == before


def test_system_files_and_an_old_note_do_not_keep_the_folder(library, bundle):
    (bundle / ".DS_Store").write_bytes(b"x")
    (bundle / IGNORE_NAME).write_text(json.dumps({"files": ["gone.txt"], "separate": True}), encoding="utf-8")
    assert cannot_dissolve(bundle) == ""
    dissolve(library, bundle)
    assert not bundle.exists()


@pytest.mark.parametrize("own_name", [False, True])
def test_an_undeletable_file_keeps_the_folder(library, bundle, monkeypatch, own_name):
    split = propose_split(bundle, result=DISSOLVE)
    split.rest = {"readme.txt": "delete"}
    if own_name:
        split.models[0].title = "Bundle"
    monkeypatch.setattr(splitting, "_delete", lambda path: (_ for _ in ()).throw(OSError(13, "Permission denied")))
    outcome = run(library, bundle, split)
    assert outcome.not_deleted == ["readme.txt"]
    assert outcome.left.name == ("Bundle (rest)" if own_name else "Bundle")
    assert inside(outcome.left) == ["readme.txt"]


# --- SPL-08 ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("own_name", [False, True])
@pytest.mark.parametrize("failing", ["Bundle", "dog.stl", "Lid", "record"])
def test_a_failure_puts_everything_back(library, bundle, monkeypatch, failing, own_name):
    put(bundle, "Lid/lid.stl")
    split = propose_split(bundle, result=DISSOLVE)
    if own_name:
        split.models[0].title = "Bundle"
    elif failing == "Bundle":
        pytest.skip("the folder is renamed only for its own name")
    before, original, failed = tree(library), splitting._rename, []

    def rename(source, target):
        if source.name == failing and not failed:
            failed.append(source)
            raise PermissionError(13, "Permission denied")
        original(source, target)

    monkeypatch.setattr(splitting, "_rename", rename)
    if failing == "record":
        monkeypatch.setattr(splitting, "_remove_record", lambda path: (_ for _ in ()).throw(OSError(5, "Disk error")))
    with pytest.raises(SplitRefused, match="Nothing was changed"):
        run(library, bundle, split)
    assert tree(library) == before


# --- SPL-14 ------------------------------------------------------------------------------------------------

def test_sub_folders_with_model_files_move_along(library, bundle):
    put(bundle, "Lid/lid.stl", "Deep/More/deep.stl")
    make_model(library, "Minis/Bundle/Bundle", files=("inner.stl",))  # named like the folder itself
    dissolve(library, bundle)
    assert inside(library / "Minis") == ["Bundle", "Deep", "Lid", "cat", "dog"]
    assert (library / "Minis/Deep/More/deep.stl").is_file()
    assert inside(library / "Minis/Bundle") == ["3dbutler.json", "inner.stl"]


def test_a_model_and_a_sub_folder_of_the_same_name(library, bundle):
    put(bundle, "Lid/lid.stl")
    split = propose_split(bundle, result=DISSOLVE)
    split.models[0].title = "lid"
    before = tree(library)
    with pytest.raises(SplitRefused, match="“lid”"):
        run(library, bundle, split)
    assert tree(library) == before


def images(folder):
    (folder / "images").mkdir()
    (folder / "images" / "cat.png").write_bytes(b"x")


def ignored_file(folder):
    ignore_files(folder, ["readme.txt"])


def ignored_folder(folder):
    put(folder, "Old/old.stl")
    ignore_folder(folder / "Old")


@pytest.mark.parametrize(("prepare", "named"), [
    (images, "images"), (ignored_file, "readme.txt"), (ignored_folder, "Old"),
    (lambda folder: (folder / ".hidden").write_bytes(b"x"), ".hidden"),
    (lambda folder: (folder / ".git").mkdir(), ".git"),
    (lambda folder: put(folder, "Lid/lid.stl", "../Lid/other.stl"), "Lid")])
def test_not_offered(library, bundle, web, prepare, named):
    """AC-12."""
    assert 'value="dissolve"' in web.get(f"/models/{ID}/split").text
    prepare(bundle)
    assert named in cannot_dissolve(bundle)
    page = web.get(f"/models/{ID}/split?result=dissolve").text
    assert 'value="dissolve"' not in page and re.search(rf"cannot be dissolved[^<]*{re.escape(named)}", page)
    split = propose_split(bundle, result=DISSOLVE)
    before = tree(library)
    with pytest.raises(SplitRefused, match=re.escape(named)):
        run(library, bundle, split)
    assert tree(library) == before


# --- the pages ---------------------------------------------------------------------------------------------

def test_the_answers_name_what_happens(library, bundle, web):
    make_model(library, "Loose", id=ID[:-1] + "1", files=("a.stl", "b.stl"))
    page = web.get(f"/models/{ID}/split").text
    for text in ("What happens to the folder?", "Treat it as a category with separate models",
                 "Treat it as a group with these models as members",
                 "Dissolve it: Move the models to “Minis” and delete it afterwards", "Propose models:"):
        assert text in page
    assert "Move the models to the library folder and delete it afterwards" in web.get(
        f"/models/{ID[:-1]}1/split").text


def test_dissolving_shows_the_parent(library, bundle, web):
    response = web.post(f"/models/{ID}/split", data=form(bundle, propose_split(bundle, result=DISSOLVE)),
                        follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/?cat=Minis"
    page = web.get("/?cat=Minis").text
    assert "Bundle was dissolved. Its models are in “Minis” now." in page


def test_dissolving_in_the_library_folder(library, web):
    directory = make_model(library, "Bundle", id=ID, files=("a.stl", "b.stl"))
    page = web.post(f"/models/{ID}/split", data=form(directory, propose_split(directory, result=DISSOLVE))).text
    assert "Its models are in the library folder now." in page


def test_a_file_left_behind_is_named(library, bundle, web, monkeypatch):
    monkeypatch.setattr(splitting, "_delete", lambda path: (_ for _ in ()).throw(OSError(13, "Permission denied")))
    split = propose_split(bundle, result=DISSOLVE)
    split.rest = {"readme.txt": "delete"}
    page = web.post(f"/models/{ID}/split", data=form(bundle, split)).text
    assert "readme.txt could not be deleted and is still in the folder “Bundle”." in page
    assert "was dissolved" not in page


def test_an_unclear_folder(library, web):
    """SPL-12: "Several models" of a folder without a record; its sub-folder is adopted in its new place."""
    put(library, "Minis/Box/box.stl", "Minis/Box/Lid/lid.stl")
    page = web.get("/sort/split?path=Minis/Box").text
    assert 'value="dissolve"' in page and 'value="group"' not in page
    assert "description, keywords, creator" not in page  # SPL-15
    folder = library / "Minis" / "Box"
    data = form(folder, propose_split(folder, result=DISSOLVE)) | {"path": "Minis/Box"}
    page = web.post("/sort/split", data=data).text
    assert "Box was dissolved. Its models are in “Minis” now." in page
    assert inside(library / "Minis") == ["Lid", "box"]
    assert sorted(m.title for m in scan_library(library).models) == ["Lid", "box"]


def test_details_are_mentioned_for_a_folder_with_a_record(bundle, web):
    """SPL-15."""
    assert "description, keywords, creator" in web.get(f"/models/{ID}/split").text


def test_split_is_an_icon(bundle, web):
    """SPL-15."""
    page = web.get(f"/models/{ID}").text
    location = page.split('class="title-row"')[1].split("</div>")[0]  # SPEC-062 TRL-07
    assert f'href="/models/{ID}/split" aria-label="Split into models" title="Split into models"' in location
    assert page.count(f"/models/{ID}/split") == 1


def test_separate_stays_the_default(bundle):
    assert propose_split(bundle).result == SEPARATE


# --- SPEC-050 CLN-19 to CLN-22 -------------------------------------------------------------------------------

def test_import_options(web, tmp_path):
    """CLN-19."""
    source = tmp_path / "source"
    put(source, "a/a.stl", "b/b.stl")
    page = web.get("/models/import-folder", params={"path": str(source)}).text
    options = page.split('<details class="bulk-options"')[1].split("</details>")[0]
    assert not options.startswith(" open") and 'name="as_group"' in options and "Category for all" in options
    for used in ({"as_group": "1"}, {"category": "Kitchen"}):
        page = web.post("/models/bulk-import", data={"path": str(source), "update": "1"} | used).text
        assert '<details class="bulk-options" open>' in page


@pytest.mark.parametrize(("answer", "title", "button"), [
    ("one", "Make Vase one model?", "Make it one model"), ("group", "Make Vase a group?", "Make it a group")])
def test_losing_details(library, web, answer, title, button):
    """CLN-20."""
    make_model(library, "Vase", keywords=["home"])
    make_model(library, "Vase/Insert", keywords=["small"])
    stamp = re.search(r'name="stamp" value="([^"]+)"', web.get("/sort?at=Vase").text)[1]
    page = web.post("/sort", data={"path": "Vase", "stamp": stamp, "answer": answer}).text
    assert f"<h1>{title}</h1>" in page and f">{button}</button>" in page


def test_notice(library, web):
    """CLN-22."""
    put(library, "Box/box.stl", "Box/Lid/lid.stl")
    page = web.get("/").text
    assert re.search(r'class="warning sort-notice"[^>]*>3D Butler is not sure about 1 folder\. '
                     r'<a href="/sort">Tell it what it is</a>', page)
    put(library, "Tin/tin.stl", "Tin/Lid/lid.stl")
    web.post("/rescan")
    page = web.get("/").text
    assert "not sure about 2 folders" in page and "Tell it what they are" in page
    assert "still not sure about 2 folders" in web.get("/sort?after=Tin").text
