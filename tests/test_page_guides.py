"""The boxes that explain a page, and the sample model (specs/areas/guidance.md, GDE-01 to GDE-14)."""

import hashlib
import json
import re

import pytest
from conftest import client_for, make_group, make_model

from threedbutler import sample
from threedbutler.settings import Settings, load_settings, save_settings

HEADING = "How your library is organized"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea1"
ARCH = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea2"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea4"
FOLDER = "3D Printing/Benchmarks/3DBenchy"


def guide(page: str) -> str | None:
    """The explanation, if it is shown by itself."""
    found = re.search(r'<aside class="page-guide library-guide"[^>]* data-due="/library-guide/seen" hidden>.*?</aside>', page,
                      re.DOTALL)
    return found.group(0) if found else None


def start(client, root):
    answer = client.post("/settings", data={"library_root": str(root)}, follow_redirects=False)
    assert answer.status_code == 303 and answer.headers["location"] == "/"
    return client.get("/").text


def box(page: str) -> str:
    return re.search(r'<aside class="page-guide.*?</aside>', page, re.DOTALL).group(0)


def due(client, model=HOOK) -> bool:
    return " data-due=" in box(client.get(f"/models/{model}").text).split(">")[0]


@pytest.fixture
def tour_web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK)
    make_model(library, "Home/Shelf/Board", id=ARCH)
    make_group(library, "Home/Shelf", SHELF)
    sample.add_sample(library)
    save_settings(config_dir, Settings(library, page_guide_seen=False))
    return client_for(config_dir, follow_redirects=False)


# --- the box of the overview (GDE-01 to GDE-05) -------------------------------------------------------------

def test_the_box_of_the_overview_once(config_dir, library):
    """AC-DLG-19, GDE-01, GDE-05."""
    make_model(library, "Home/Hook")
    client = client_for(config_dir)
    assert "library-guide" not in client.get("/setup").text
    shown = guide(start(client, library))
    assert HEADING in shown and ">Close<" in shown
    assert "library-guide" not in client.get("/keywords").text
    assert client.post("/library-guide/seen").status_code == 204  # sent by page-guide.js
    for each in (client, client_for(config_dir)):
        page = each.get("/").text
        assert guide(page) is None and HEADING in page
    settings = load_settings(config_dir)
    assert settings.guide_seen and settings.library_root == library


def test_terms_then_folders(config_dir, library):
    """GDE-03."""
    make_model(library, "Home/Hook")
    text = guide(start(client_for(config_dir), library))
    places = [text.index(part) for part in (HEADING, "<strong>model</strong>", "<strong>category</strong>",
                                            "<strong>keyword</strong>", "<strong>group</strong>", "highlighted",
                                            "Lid rack.stl", "is unsure")]
    assert places == sorted(places)


@pytest.mark.parametrize("path", ["/", "/settings", "/setup", "/keywords", "/whats-new", "/models/none"])
def test_link_in_the_footer(config_dir, library, path):
    """AC-DLG-21, GDE-02: only where it explains the page."""
    if path != "/setup":  # the welcome page is only there on the first start (SET-05, Q-476)
        save_settings(config_dir, Settings(library))
    page = client_for(config_dir).get(path).text
    footer = page[page.index("<footer>"):]
    assert ('<a href="/?explain=library" data-explain>How this page works</a>' in footer) == (path == "/")
    assert "What's new" in footer and HEADING not in footer


def test_no_box_of_the_overview_for_existing_users(config_dir, library):
    """AC-DLG-20, GDE-01: settings as an earlier version wrote them."""
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "settings.json").write_text(json.dumps({"library_root": str(library), "port": 8765}), encoding="utf-8")
    client = client_for(config_dir)
    assert guide(client.get("/").text) is None
    assert guide(start(client, library)) is None  # saving the settings again changes nothing


# --- the box of a model and of a group (GDE-01, GDE-02, GDE-14) ---------------------------------------------

def test_the_box_of_a_model_once(config_dir, library):
    """AC-DLG-20 (GDE-01)."""
    make_model(library, "Home/Hook", id=HOOK)
    client = client_for(config_dir, follow_redirects=False)
    client.post("/settings", data={"library_root": str(library)})
    text = box(client.get(f"/models/{HOOK}").text)
    assert "How this page works" in text and " hidden" in text.split(">")[0]  # shown by page-guide.js
    assert due(client) and due(client_for(config_dir, follow_redirects=False))
    assert client.post("/page-guide/seen").status_code == 204
    assert not due(client) and not due(client_for(config_dir, follow_redirects=False))
    settings = load_settings(config_dir)
    assert settings.page_guide_seen and not settings.guide_seen and settings.library_root == library


def test_no_box_of_a_model_for_existing_users(config_dir, library):
    """AC-DLG-20: settings as an earlier version wrote them."""
    make_model(library, "Home/Hook", id=HOOK)
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "settings.json").write_text(json.dumps({"library_root": str(library), "port": 8765}), encoding="utf-8")
    client = client_for(config_dir, follow_redirects=False)
    assert not due(client)
    client.post("/settings", data={"library_root": str(library)})
    assert not due(client)


@pytest.mark.parametrize("with_sample", [True, False])
def test_show_me_a_model(config_dir, library, with_sample):
    """AC-DLG-24, GDE-14: 3DBenchy under any name, otherwise the first model by title."""
    make_model(library, "Home/Hook", id=HOOK)
    make_model(library, "Home/arch", id=ARCH)
    if with_sample:
        sample.add_sample(library)
        path = library / "3D Printing/Benchmarks/3DBenchy/3dbutler.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"title": "3DBenchy"', '"title": "Zebra"'), encoding="utf-8")
    save_settings(config_dir, Settings(library, guide_seen=False))
    client = client_for(config_dir, follow_redirects=False)
    target = f"/models/{sample.ID if with_sample else ARCH}?explain=page"
    assert f'<a href="{target}">Show me a model</a>' in box(client.get("/").text)


def test_no_model_to_show(config_dir, library):
    """AC-DLG-24, GDE-14."""
    library.mkdir(exist_ok=True)
    save_settings(config_dir, Settings(library, guide_seen=False))
    client = client_for(config_dir, follow_redirects=False)
    page = client.get("/").text
    assert "How your library is organized" in box(page) and "Show me a model" not in page


@pytest.mark.parametrize(("address", "noun"), [(f"/models/{HOOK}", "model"), (f"/groups/{SHELF}", "group")])
def test_to_the_library_and_back(tour_web, address, noun):
    """AC-DLG-21, AC-DLG-23 (GDE-02, GDE-14)."""
    page = tour_web.get(address).text
    footer = page[page.index("<footer>"):]
    assert '<a href="?explain=page" data-explain>How this page works</a>' in footer
    there = f"/?explain=library&amp;from={address.split('/')[-1]}"
    assert f'href="{there}"' in box(page) and "How your library is organized" in box(page)
    assert (" data-due=" in box(page).split(">")[0]) == (noun == "model")  # GDE-01: by itself only for a model
    assert ("Every member is a model" in box(page)) == (noun == "group")
    library = box(tour_web.get(there.replace("&amp;", "&")).text)
    assert f'<a href="{address}?explain=page">Back to the {noun}</a>' in library and "Show me a model" not in library


def test_back_to_something_that_is_gone(tour_web):
    """GDE-14: as from the overview."""
    page = tour_web.get("/?explain=library&from=none").text
    assert f'<a href="/models/{sample.ID}?explain=page">Show me a model</a>' in page


def test_the_box_of_a_group(web, library):
    make_model(library, "Shelf/Hook")
    make_group(library, "Shelf", SHELF)
    assert "adds a model from your library, a new one or a folder." in web.get(f"/groups/{SHELF}").text


# --- the sample model (GDE-07 to GDE-11) --------------------------------------------------------------------

@pytest.mark.parametrize("existing", [True, False])
def test_sample_in_an_empty_library(config_dir, tmp_path, existing):
    """AC-DLG-19, GDE-07, GDE-08."""
    root = tmp_path / "new" / "Models"
    if existing:
        root.mkdir(parents=True)
        for name in (".DS_Store", "desktop.ini"):  # nothing the user put there
            (root / name).write_bytes(b"x")
    client = client_for(config_dir)
    page = start(client, root)
    assert "3DBenchy" in guide(page) and 'id="model-count">1 model<' in page
    assert (root / FOLDER / "3DBenchy.3mf").read_bytes() == sample.FILE.read_bytes()
    record = json.loads((root / FOLDER / "3dbutler.json").read_text(encoding="utf-8"))
    assert record["title"] == "3DBenchy" and record["creator_name"] == "Daniel Norée, Paulo Kiefe"
    assert record["keywords"] == ["benchmark", "calibration", "sample"]
    assert record["license"] == "CC0 1.0" and record["source_urls"] == ["https://www.3dbenchy.com/"]
    assert record["description"].startswith("A small boat") and record["description"].endswith("as you like.)")
    details = client.get(f"/models/{record['id']}").text
    assert "https://creativecommons.org/publicdomain/zero/1.0/" in details


def test_the_file_is_the_publishers():
    """GDE-08: unchanged, part of the package."""
    digest = hashlib.sha256(sample.FILE.read_bytes()).hexdigest()
    assert digest == "74ec6ee3dba54a4973bad319c13e4d7df20a860ef82209912adceedeb8e8e643"


@pytest.mark.parametrize("content", ["model", "folder", "file"])
def test_no_sample_beside_anything_visible(config_dir, library, content):
    """AC-DLG-25."""
    library.mkdir(exist_ok=True)
    if content == "model":
        make_model(library, "Home/Hook")
    elif content == "folder":
        (library / "Later").mkdir()
    else:
        (library / "notes.txt").write_text("x", encoding="utf-8")
    page = start(client_for(config_dir), library)
    assert guide(page) and "3DBenchy" not in page
    assert not (library / "3D Printing").exists()


def test_deleted_sample_stays_gone(config_dir, tmp_path):
    """AC-DLG-26, GDE-09."""
    root = tmp_path / "Models"
    client = client_for(config_dir)
    start(client, root)
    answer = client.post(f"/models/{sample.ID}/delete", data={"choice": "all"}, follow_redirects=False)
    assert answer.status_code == 303
    assert not (root / FOLDER).exists()
    client.post("/rescan")
    client = client_for(config_dir)
    page = client.get("/").text
    assert guide(page) and "3DBenchy" not in guide(page)
    start(client, root)
    assert not (root / FOLDER).exists()


def test_no_sample_when_the_folder_is_changed(config_dir, library, tmp_path):
    """AC-DLG-25."""
    save_settings(config_dir, Settings(library))
    empty = tmp_path / "empty"
    empty.mkdir()
    assert guide(start(client_for(config_dir), empty)) is None
    assert list(empty.iterdir()) == []


def test_sample_cannot_be_written(config_dir, tmp_path, monkeypatch):
    """AC-DLG-27, GDE-11: the library opens, a message says why, nothing is left behind."""
    root = tmp_path / "Models"
    monkeypatch.setattr(sample, "FILE", tmp_path / "missing.3mf")
    page = start(client_for(config_dir), root)
    assert "The sample model could not be added: " in page and guide(page) and "3DBenchy" not in guide(page)
    assert load_settings(config_dir).library_root == root and list(root.iterdir()) == []
