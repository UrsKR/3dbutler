"""Downloads of Thingiverse with their folders (specs/areas/adding.md and folder-kinds.md, TDL-01 to TDL-07)."""

import html
import re
import shutil
from pathlib import Path

import pytest
from conftest import client_for, make_group, make_model, put, sidecar, snapshot
from downloads import THING, license_text, readme

from threedbutler.bulk_import import BulkJob, Progress, preview_bulk
from threedbutler.ignoring import ignore_files, keep_separate
from threedbutler.library import Library, scan_library

NAME = "Pen Tray - 123"
FROM_TEXTS = {"creator_name": "Maker Max", "license": "Creative Commons - Attribution", "source_urls": [THING],
              "description": "A tray for pens.\n(from README.txt)"}
IMPORTED = ["LICENSE.txt", "README.txt", "images/1.jpg", "lid.stl", "tray.stl"]


def download(folder: Path, *more, models="files", images="images") -> Path:
    put(folder, f"{models}/tray.stl", f"{models}/lid.stl", f"{images}/1.jpg", *more)
    (folder / "README.txt").write_bytes(readme())
    (folder / "LICENSE.txt").write_bytes(license_text())
    return folder


@pytest.fixture
def source(tmp_path) -> Path:
    return download(tmp_path / "Downloads" / NAME)


@pytest.fixture
def http(config_dir, library):
    return client_for(config_dir, library)


def zipped(folder: Path, to: Path) -> Path:
    """As from the website: without a folder around the files."""
    return Path(shutil.make_archive(str(to / folder.name), "zip", folder))


def files_of(folder: Path) -> list[str]:
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and p.name != "3dbutler.json")


def seen(page: str) -> str:
    return re.search(r'name="stamp" value="([^"]*)"', page)[1]


def details(folder: Path) -> dict:
    return {key: value for key, value in sidecar(folder).items() if key in FROM_TEXTS}


def models(library: Path) -> dict[str, Path]:
    """The folders of the models by their path in the library."""
    return {p.parent.relative_to(library).as_posix(): p.parent for p in library.rglob("3dbutler.json")}


def title_field(page) -> str:
    return html.unescape(re.search(r'<input id="title" name="title" value="([^"]*)"', page.text)[1])


def choose(http, path: Path):
    return http.get("/models/import-folder", params={"path": str(path)})


def add(http, path: Path, title: str, **more):
    return http.post("/models/import-folder", data={"path": str(path), "previewed": str(path), "title": title, "category": "", **more})


def rows(library, source, **answers):
    return preview_bulk(library, source, **answers).rows


def run(library, chosen, progress=None) -> BulkJob:
    job = BulkJob(library, chosen, "auto-adopted", progress=progress)
    job.run()
    assert not job.errors
    return job


# --- a single model (TDL-02 to TDL-05) --------------------------------------------------------------------------

@pytest.mark.parametrize(("as_zip", "models_in"), [(False, "files"), (False, "Files"), (True, "files")])
def test_one_model(http, library, tmp_path, as_zip, models_in):
    """AC-ADD-83 (TDL-01 to TDL-05)."""
    source = download(tmp_path / "Downloads" / NAME, models=models_in, images=models_in.replace("files", "images").replace("Files", "Images"))
    chosen = zipped(source, tmp_path) if as_zip else source
    before = snapshot(source)
    page = choose(http, chosen)
    assert title_field(page) == "Pen Tray"
    shown = re.findall(r"<tr><td>([^<]+)</td>", page.text)
    assert sorted(shown) == IMPORTED
    assert add(http, chosen, title_field(page)).url.path.startswith("/models/")
    folder = library / "Pen Tray"
    assert list(models(library)) == ["Pen Tray"]
    assert files_of(folder) == IMPORTED
    assert details(folder) == FROM_TEXTS
    assert sidecar(folder)["file_info"] == {"images/1.jpg": {"part_name": "images"}}
    assert snapshot(source) == before


def test_without_a_readme(http, library, source):
    """AC-ADD-85 (TDL-03)."""
    (source / "README.txt").unlink()
    assert title_field(choose(http, source)) == NAME
    assert [row.title for row in rows(library, source.parent)] == [NAME]


def test_sub_folders_stay_and_same_names_get_a_number(http, library, source):
    """AC-ADD-88 (TDL-04, TDL-05)."""
    put(source, "files/Large/tray.stl", "files/images/1.jpg")
    (source / "files/README.txt").write_text("Print it flat.")
    add(http, source, "Pen Tray")
    folder = library / "Pen Tray"
    assert files_of(folder) == sorted([*IMPORTED, "Large/tray.stl", "README (2).txt", "images/1 (2).jpg"])
    assert (folder / "README (2).txt").read_text() == "Print it flat."
    assert details(folder) == FROM_TEXTS


def test_the_question_about_known_models(http, library, source):
    """ADD-54, RDM-10: the files and the link are compared."""
    add(http, source, "Pen Tray")
    asked = http.post("/models/import-folder/known", data={"path": str(source), "previewed": str(source), "title": "Other", "category": ""})
    assert "same files: lid.stl, tray.stl; same source link" in html.unescape(asked.text)


def test_into_a_group(http, library, source):
    """DLG-23: a single model can be added to a group."""
    shelf = make_group(library, "Shelf", id="9a1e0c6e-0000-4000-8000-000000003201")
    make_model(library, "Shelf/Hook")
    page = http.get("/models/import-folder", params={"path": str(source), "group": "9a1e0c6e-0000-4000-8000-000000003201"})
    assert page.status_code == 200 and title_field(page) == "Pen Tray"
    add(http, source, "Pen Tray", group="9a1e0c6e-0000-4000-8000-000000003201", answer="one")
    assert files_of(shelf / "Pen Tray") == IMPORTED


# --- the list (TDL-02, TDL-06) ----------------------------------------------------------------------------------

def test_the_row_in_the_list(http, library, source):
    """AC-ADD-84 (TDL-02)."""
    put(source.parent, "Hook/hook.stl")
    hook, tray = rows(library, source.parent)
    assert (tray.relative, tray.title, tray.path, tray.files, tray.answers) == (NAME, "Pen Tray", (), 5, ["one", "several"])
    assert tray.answer == "one" and hook.relative == "Hook"
    run(library, [tray])
    assert files_of(library / "Pen Tray") == IMPORTED and details(library / "Pen Tray") == FROM_TEXTS


def test_several_models(http, library, source):
    """AC-ADD-86 (TDL-06)."""
    (source / "files/notes.pdf").write_bytes(b"")
    page = html.unescape(http.get("/models/import-folder", params={"path": str(source.parent)}).text)
    assert "not imported: files/notes.pdf, LICENSE.txt, README.txt, images/" in page
    [row] = rows(library, source.parent, answers={NAME: "several"})
    job = run(library, [row])
    made = models(library)
    assert sorted(made) == [f"{NAME}/lid", f"{NAME}/tray"]
    assert [details(folder) for folder in made.values()] == [FROM_TEXTS] * 2
    assert [files_of(made[name]) for name in sorted(made)] == [["lid.stl"], ["tray.stl"]]
    assert [name for name, _ in job.skipped] == [f"{NAME}/{n}" for n in ("files/notes.pdf", "LICENSE.txt", "README.txt", "images/")]


def test_sub_folders_when_it_becomes_several_models(library, source):
    """AC-ADD-89 (TDL-06): a clear one becomes a model at once, an unclear one is asked about afterwards."""
    put(source, "files/Lids/round.stl", "files/Box/box.stl", "files/Box/Feet/foot.stl", "files/Texts/notes.txt")
    progress = Progress(source.parent)
    [row] = rows(library, source.parent, answers={NAME: "several"}, progress=progress)
    assert row.plan.later == [f"{NAME}/files/Box"] and "files/Texts/" in row.plan.left
    run(library, [row], progress)
    [left] = rows(library, source.parent, answers={f"{NAME}/files/Box": "one"}, progress=progress)
    assert left.relative == f"{NAME}/files/Box"
    run(library, [left], progress)
    made = models(library)
    assert sorted(made) == [f"{NAME}/{name}" for name in ("Box", "Lids", "lid", "tray")]
    assert [details(folder) for folder in made.values()] == [FROM_TEXTS] * 4
    assert rows(library, source.parent, progress=progress) == []


def test_one_group(library, source):
    """AC-ADD-91 (TDL-01), GRP-28."""
    download(source.parent / "Cup - 124")
    group = preview_bulk(library, source.parent, as_group=True).as_group
    run(library, [group])
    assert [files_of(folder) for folder in models(library).values()] == [IMPORTED] * 2


def test_member_of_an_imported_group(library, source):
    """TDL-01, CLN-10: a folder that is a group because of its record or by the user's answer."""
    downloads = make_group(source.parent, ".")
    [row] = rows(library, downloads)
    assert [member.name for member in row.plan.members] == ["Pen Tray"]
    run(library, [row])
    assert files_of(library / "Downloads/Pen Tray") == IMPORTED


# --- in the library (TDL-07) ------------------------------------------------------------------------------------

def test_a_rescan(library):
    """AC-ADD-87 (TDL-07)."""
    folder = download(library / "Home" / NAME, "files/Large/big.stl", "files/Texts/notes.txt")
    (folder / "files/Empty").mkdir()
    before = snapshot(folder)
    index = Library(library)
    report = index.refresh(adopt=True)
    [model] = index.models
    assert report.adopted == [model.id] and (model.title, model.path) == (NAME, ("Home",))
    assert {f.name for f in model.files} == {*files_of(folder)} and len(model.files) == 7
    assert index.problems == [] and index.questions == []
    assert details(folder) == FROM_TEXTS
    assert {k: v for k, v in snapshot(folder).items() if k in before and v[1] == before[k][1]}.keys() >= before.keys()


def test_nothing_is_asked_about_its_folders(library):
    """TDL-01: kinds of files in "files" would be unclear elsewhere (CLN-25)."""
    download(library / NAME, "files/STL/tray.stl", "files/3MF/tray.3mf")
    scan = scan_library(library)
    assert scan.candidates == [library / NAME] and not scan.questions and not scan.problems


def test_ignored_files_in_it_are_still_listed(library):
    """CLN-29."""
    folder = download(library / NAME)
    ignore_files(folder / "files", ["lid.stl"])
    scan = scan_library(library)
    assert scan.candidates == [folder] and scan.ignored == [(folder / "files", "lid.stl")]


@pytest.mark.parametrize("around", [False, True])
def test_a_single_archive(http, library, source, around):
    """AC-ADD-90 (TDL-07, ZIP-12); also with a folder around its files."""
    (library / "Tray").mkdir()
    shutil.make_archive(str(library / "Tray/x"), "zip", *([source.parent, NAME] if around else [source]))
    page = http.get("/sort", params={"at": "Tray"}).text
    assert "The folder then becomes a model" in page
    http.post("/sort", data={"path": "Tray", "answer": "unpack", "stamp": seen(page), "archive": ["x.zip"]})
    [model] = Library(library).models
    assert model.title == "Tray" and "files/tray.stl" in files_of(library / "Tray")
    assert details(library / "Tray") == FROM_TEXTS


def test_an_archive_with_other_texts(http, library, source):
    """TDL-01: as before, a level of a category."""
    no_texts(source)
    (library / "Tray").mkdir()
    zipped(source, library / "Tray")
    assert "level of a category" in http.get("/sort", params={"at": "Tray"}).text


def test_several_archives_as_a_group(http, library, source):
    """AC-ADD-91 (TDL-01), ZIP-13."""
    (library / "Set").mkdir()
    names = [zipped(folder, library / "Set").name for folder in (source, download(source.parent / "Cup - 124"))]
    page = http.get("/sort", params={"at": "Set"}).text
    http.post("/sort", data={"path": "Set", "answer": "group", "stamp": seen(page), "archive": names})
    [group] = Library(library).groups
    assert [m.title for m in group.member_models] == ["Cup - 124", NAME]


# --- what is none (TDL-01) --------------------------------------------------------------------------------------

def no_texts(folder):
    for name in ("README.txt", "LICENSE.txt"):
        (folder / name).write_text("Something else")


def record_inside(folder):
    make_model(folder, "files", files=())


def record_deeper_inside(folder):
    make_model(folder, "files/Lid")


def other_name(folder):
    (folder / "files").rename(folder / "parts")


@pytest.mark.parametrize("change", [no_texts, record_inside, record_deeper_inside, other_name, keep_separate,
                                    lambda folder: [ignore_files(folder / "files", ["tray.stl", "lid.stl"])]])
def test_other_folders_are_as_before(library, change):
    """AC-FLD-13 (TDL-01)."""
    folder = download(library / NAME)
    change(folder)
    assert folder not in scan_library(library).candidates


def test_model_files_directly_in_it(library):
    """TDL-01: then the user is asked, as before (CLN-25)."""
    folder = put(download(library / NAME), "extra.stl")
    scan = scan_library(library)
    assert [q.path for q in scan.questions] == [folder] and not scan.candidates


def test_the_title_of_the_readme_does_not_count_next_to_model_files(http, tmp_path):
    """Q-545."""
    folder = put(tmp_path / "Tidy", "tray.stl")
    (folder / "README.txt").write_bytes(readme())
    assert title_field(choose(http, folder)) == "Tidy"
