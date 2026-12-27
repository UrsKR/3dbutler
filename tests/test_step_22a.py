"""Step 22a: "How your library is organized" and the sample model (SPEC-052 GDE-01 to GDE-11)."""

import hashlib
import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler import sample
from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.web.app import create_app

HEADING = "How your library is organized"
FOLDER = "3D Printing/Benchmarks/3DBenchy"


def client_for(config_dir, **more):
    return TestClient(create_app(config_dir, **more), base_url="http://127.0.0.1:8765")


def guide(page: str) -> str | None:
    """The explanation, if it is shown by itself."""
    found = re.search(r'<aside class="page-guide library-guide"[^>]* data-due="/library-guide/seen" hidden>.*?</aside>', page,
                      re.DOTALL)
    return found.group(0) if found else None


def start(client, root):
    answer = client.post("/settings", data={"library_root": str(root)}, follow_redirects=False)
    assert answer.status_code == 303 and answer.headers["location"] == "/"
    return client.get("/").text


# --- the dialog ----------------------------------------------------------------------------------------

def test_shown_once(config_dir, library):
    """AC-1, GDE-01, GDE-05."""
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
    """AC-2, GDE-02: only where it explains the page."""
    if path != "/setup":  # the welcome page is only there on the first start (SET-05, Q-476)
        save_settings(config_dir, Settings(library))
    page = client_for(config_dir).get(path).text
    footer = page[page.index("<footer>"):]
    assert ('<a href="/?explain=library" data-explain>How this page works</a>' in footer) == (path == "/")
    assert "What's new" in footer and HEADING not in footer


def test_not_for_existing_users(config_dir, library):
    """AC-3, GDE-06: settings as an earlier version wrote them."""
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "settings.json").write_text(json.dumps({"library_root": str(library), "port": 8765}), encoding="utf-8")
    client = client_for(config_dir)
    assert guide(client.get("/").text) is None
    assert guide(start(client, library)) is None  # saving the settings again changes nothing


# --- the sample model ----------------------------------------------------------------------------------

@pytest.mark.parametrize("existing", [True, False])
def test_sample_in_an_empty_library(config_dir, tmp_path, existing):
    """AC-4, AC-5, GDE-07, GDE-08."""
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
    """GDE-08, GDE-10: unchanged, part of the package."""
    digest = hashlib.sha256(sample.FILE.read_bytes()).hexdigest()
    assert digest == "74ec6ee3dba54a4973bad319c13e4d7df20a860ef82209912adceedeb8e8e643"


@pytest.mark.parametrize("content", ["model", "folder", "file"])
def test_no_sample_beside_anything_visible(config_dir, library, content):
    """AC-6."""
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
    """AC-7, GDE-09."""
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
    """AC-8."""
    save_settings(config_dir, Settings(library))
    empty = tmp_path / "empty"
    empty.mkdir()
    assert guide(start(client_for(config_dir), empty)) is None
    assert list(empty.iterdir()) == []


def test_sample_cannot_be_written(config_dir, tmp_path, monkeypatch):
    """GDE-11: the library opens, a message says why, nothing is left behind."""
    root = tmp_path / "Models"
    monkeypatch.setattr(sample, "FILE", tmp_path / "missing.3mf")
    page = start(client_for(config_dir), root)
    assert "The sample model could not be added: " in page and guide(page) and "3DBenchy" not in guide(page)
    assert load_settings(config_dir).library_root == root and list(root.iterdir()) == []
