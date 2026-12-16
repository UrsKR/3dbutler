"""Step 4b: bulk import below a source directory (SPEC-004 ADD-20 to ADD-25, ADD-27, ADD-28; Q-119 B)."""

import json
import os
import time

import pytest
from conftest import STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler.bulk_import import BulkJob, preview_bulk
from threedbutler.importer import ImportRejected
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"


def folder(base, rel, *files):
    directory = base / rel
    directory.mkdir(parents=True, exist_ok=True)
    for name in files or ("model.stl",):
        (directory / name).write_bytes(STL_BYTES)
    return directory


def sidecar(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))


@pytest.fixture
def source(tmp_path):
    base = tmp_path / "downloads"
    base.mkdir()
    return base


def rows(preview):
    return [(c.relative, c.title, c.category, c.subcategory) for c in preview.candidates]


# --- preview (ADD-21, ADD-23, ADD-25) -------------------------------------------------------------

def test_categories_from_relative_path(library, source):
    """ADD-23: <source>/<category>/<subcategory>/<model>."""
    folder(source, "hook")
    folder(source, "Home/clip")
    folder(source, "Home/Kitchen/Lid holder")
    assert rows(preview_bulk(library, source)) == [
        ("Home/clip", "clip", "Home", None),
        ("Home/Kitchen/Lid holder", "Lid holder", "Home", "Kitchen"),
        ("hook", "hook", None, None)]


def test_one_setting_for_all(library, source):
    """Q-119 B: one optional setting puts all into the given category and subcategory."""
    folder(source, "Home/Kitchen/Lid holder")
    folder(source, "hook")
    preview = preview_bulk(library, source, category="Imports", subcategory="Dec")
    assert {(c.category, c.subcategory) for c in preview.candidates} == {("Imports", "Dec")}


def test_source_itself_with_model_files(library, source):
    """The source folder itself can be a model; it has no category."""
    (source / "a.stl").write_bytes(STL_BYTES)
    assert rows(preview_bulk(library, source)) == [(".", "downloads", None, None)]


def test_nested_and_deep_are_skipped(library, source):
    """ADD-23 with ADD-02, ADD-07."""
    folder(source, "Home/Shelf")
    folder(source, "Home/Shelf/Variant")
    folder(source, "A/B/C/Deep")
    folder(source, "ok")
    preview = preview_bulk(library, source)
    assert rows(preview) == [("ok", "ok", None, None)]
    assert sorted((rel, reason) for rel, reason in preview.skipped) == [
        ("A/B/C/Deep", "deeper than category / subcategory"),
        ("Home/Shelf", "model folder inside another model folder, or containing one"),
        ("Home/Shelf/Variant", "model folder inside another model folder, or containing one")]


def test_hidden_folders_and_other_files_ignored(library, source):
    folder(source, ".git/objects", "x.stl")
    other = source / "objonly"
    other.mkdir()
    (other / "a.obj").write_bytes(b"x")
    assert rows(preview_bulk(library, source)) == []


def test_source_inside_library_refused(library):
    """AC-8 (ADD-25)."""
    inside = folder(library, "Home/new")
    with pytest.raises(ImportRejected, match="rescan"):
        preview_bulk(library, inside)


def test_source_containing_library_refused(library):
    """The library would be copied into itself."""
    with pytest.raises(ImportRejected, match="contains the library"):
        preview_bulk(library, library.parent)


def test_missing_source_refused(library, tmp_path):
    with pytest.raises(ImportRejected, match="does not exist"):
        preview_bulk(library, tmp_path / "nope")


def test_preview_writes_nothing(library, source):
    folder(source, "hook")
    before = snapshot(library), snapshot(source)
    preview_bulk(library, source)
    assert (snapshot(library), snapshot(source)) == before


# --- import (ADD-23, ADD-24, ADD-27) ---------------------------------------------------------------

def run(library, source, **kwargs):
    preview = preview_bulk(library, source, **kwargs)
    job = BulkJob(library, preview.candidates, label="auto-adopted")
    job.run()
    return job


def test_import_copies_each_folder(library, source):
    """AC-6, AC-19 (ADD-23, ADD-27); the source stays unchanged."""
    folder(source, "a", "a.stl")
    folder(source, "b", "b.3mf")
    before = snapshot(source)
    job = run(library, source)
    assert job.finished and job.done == 2 and not job.errors
    for name in ("a", "b"):
        assert sidecar(library / name)["keywords"] == ["auto-adopted"]
        assert sidecar(library / name)["title"] == name
    assert (library / "b" / "b.3mf").read_bytes() == STL_BYTES
    assert snapshot(source) == before


def test_import_into_categories_reuses_existing_ones(library, source):
    """ADD-23: existing categories reused ignoring case (CAT-09)."""
    make_model(library, "home/Shelf")
    folder(source, "Home/Kitchen/Lid holder")
    run(library, source)
    assert (library / "home" / "Kitchen" / "Lid holder" / "3dbutler.json").exists()


def test_error_does_not_stop_the_import(library, source):
    """AC-7 (ADD-24)."""
    folder(source, "a")
    bad = folder(source, "b", "b.stl", "locked.stl")
    folder(source, "c")
    os.chmod(bad / "locked.stl", 0)
    try:
        job = run(library, source)
    finally:
        os.chmod(bad / "locked.stl", 0o644)
    assert sorted(path.name for _, path in job.imported) == ["a", "c"]
    assert [rel for rel, _ in job.errors] == ["b"]
    assert not (library / "b").exists()  # nothing half-imported (ADD-45)


def test_link_files_become_source_links(library, source):
    """ADD-06 on import."""
    hook = folder(source, "hook")
    (hook / "Link.url").write_text("[InternetShortcut]\nURL=https://example.com/1\n", encoding="utf-8")
    run(library, source)
    assert sidecar(library / "hook")["source_urls"] == ["https://example.com/1"]


def test_progress_is_counted(library, source):
    """ADD-28."""
    for name in ("a", "b", "c"):
        folder(source, name)
    preview = preview_bulk(library, source)
    seen = []
    job = BulkJob(library, preview.candidates, label="auto-adopted",
                  on_imported=lambda directory: seen.append((job.done, job.current)))
    assert (job.total, job.done, job.finished) == (3, 0, False)
    job.run()
    assert seen == [(0, "a"), (1, "b"), (2, "c")]
    assert job.current is None and job.done == 3


# --- web (ADD-20, ADD-22, ADD-24, ADD-28) ---------------------------------------------------------

@pytest.fixture
def client(config_dir, library):
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url=BASE)


def wait_until_finished(client):
    for _ in range(200):
        page = client.get("/models/bulk-import/progress").text
        if "Import finished" in page:
            return page
        time.sleep(0.02)
    raise AssertionError("bulk import did not finish")


def test_overview_offers_bulk_import(client):
    assert 'href="/models/bulk-import"' in client.get("/").text


def test_preview_lists_candidates_with_checkboxes(client, source):
    """ADD-21, ADD-22."""
    folder(source, "Home/clip")
    folder(source, "A/B/C/Deep")
    page = client.get("/models/bulk-import", params={"path": str(source)}).text
    assert 'name="selected" value="Home/clip" checked' in page
    assert "A/B/C/Deep" in page and "deeper than category / subcategory" in page


def test_import_only_selected_and_report(client, library, source):
    """ADD-22, ADD-24, AC-6."""
    folder(source, "a")
    folder(source, "b")
    response = client.post("/models/bulk-import", data={"path": str(source), "selected": ["a"]},
                           follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/models/bulk-import/progress"
    page = wait_until_finished(client)
    assert "1 model was imported" in page and "1 folder was not selected" in page
    assert (library / "a" / "3dbutler.json").exists() and not (library / "b").exists()
    assert ">a<" in client.get("/").text  # in the index without a rescan


def test_import_with_setting_for_all(client, library, source):
    """Q-119 B."""
    folder(source, "Home/clip")
    client.post("/models/bulk-import", data={"path": str(source), "selected": ["Home/clip"],
                                             "category": "Imports", "subcategory": ""})
    wait_until_finished(client)
    assert (library / "Imports" / "clip" / "3dbutler.json").exists()


def test_nothing_selected(client, source):
    folder(source, "a")
    response = client.post("/models/bulk-import", data={"path": str(source)})
    assert response.status_code == 400 and "Please select at least one folder" in response.text


def test_source_inside_library_refused_on_page(client, library):
    """AC-8."""
    inside = folder(library, "Home/new")
    page = client.get("/models/bulk-import", params={"path": str(inside)})
    assert page.status_code == 400 and "rescan" in page.text


def test_progress_page_while_running(client, library):
    """AC-20 (ADD-28): a job in progress, as the page shows it."""
    job = BulkJob(library, [], label="auto-adopted")
    job.total, job.done, job.current = 5, 2, "Home/clip"
    client.app.state.butler.bulk_job = job
    page = client.get("/models/bulk-import/progress").text
    assert "2 of 5 folders" in page and "Home/clip" in page
    assert 'hx-trigger="every 1s"' in page
    assert client.get("/models/bulk-import", follow_redirects=False).headers["location"] == \
        "/models/bulk-import/progress"  # no second import while one runs


def test_progress_without_import_goes_to_the_form(client):
    response = client.get("/models/bulk-import/progress", follow_redirects=False)
    assert response.headers["location"] == "/models/bulk-import"
