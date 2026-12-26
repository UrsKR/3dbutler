"""Step 22b: "How this page works" on a model's page (SPEC-052 GDE-12 to GDE-17)."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler import sample
from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.web.app import create_app

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea1"
ARCH = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea2"


def client_for(config_dir):
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


def box(page: str) -> str:
    return re.search(r'<aside class="page-guide.*?</aside>', page, re.DOTALL).group(0)


def due(client, model=HOOK) -> bool:
    return " data-due=" in box(client.get(f"/models/{model}").text).split(">")[0]


def test_once_for_a_new_user(config_dir, library):
    """AC-10, GDE-13, GDE-15."""
    make_model(library, "Home/Hook", id=HOOK)
    client = client_for(config_dir)
    client.post("/settings", data={"library_root": str(library)})
    text = box(client.get(f"/models/{HOOK}").text)
    assert "How this page works" in text and " hidden" in text.split(">")[0]  # shown by page-guide.js
    assert due(client) and due(client_for(config_dir))
    assert client.post("/page-guide/seen").status_code == 204
    assert not due(client) and not due(client_for(config_dir))
    settings = load_settings(config_dir)
    assert settings.page_guide_seen and not settings.guide_seen and settings.library_root == library


def test_not_for_existing_users(config_dir, library):
    """AC-10: settings as an earlier version wrote them."""
    make_model(library, "Home/Hook", id=HOOK)
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "settings.json").write_text(json.dumps({"library_root": str(library), "port": 8765}), encoding="utf-8")
    client = client_for(config_dir)
    assert not due(client)
    client.post("/settings", data={"library_root": str(library)})
    assert not due(client)


@pytest.mark.parametrize("with_sample", [True, False])
def test_show_me_a_model(config_dir, library, with_sample):
    """GDE-14: 3DBenchy under any name, otherwise the first model by title."""
    make_model(library, "Home/Hook", id=HOOK)
    make_model(library, "Home/arch", id=ARCH)
    if with_sample:
        sample.add_sample(library)
        path = library / "3D Printing/Benchmarks/3DBenchy/3dbutler.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"title": "3DBenchy"', '"title": "Zebra"'), encoding="utf-8")
    save_settings(config_dir, Settings(library, guide_seen=False))
    client = client_for(config_dir)
    target = f"/models/{sample.ID if with_sample else ARCH}?explain=page"
    assert f'<a href="{target}">Show me a model</a>' in box(client.get("/").text)


def test_no_model_to_show(config_dir, library):
    """GDE-14."""
    library.mkdir(exist_ok=True)
    save_settings(config_dir, Settings(library, guide_seen=False))
    client = client_for(config_dir)
    page = client.get("/").text
    assert "How your library is organized" in box(page) and "Show me a model" not in page


SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8ea4"


@pytest.fixture
def web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK)
    make_model(library, "Home/Shelf/Board", id=ARCH)
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (library / "Home/Shelf/3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    sample.add_sample(library)
    save_settings(config_dir, Settings(library, page_guide_seen=False))
    return client_for(config_dir)


@pytest.mark.parametrize(("address", "noun"), [(f"/models/{HOOK}", "model"), (f"/groups/{SHELF}", "group")])
def test_to_the_library_and_back(web, address, noun):
    """AC-2, AC-11, GDE-16, GDE-17."""
    page = web.get(address).text
    footer = page[page.index("<footer>"):]
    assert '<a href="?explain=page" data-explain>How this page works</a>' in footer
    there = f"/?explain=library&amp;from={address.split('/')[-1]}"
    assert f'href="{there}"' in box(page) and "How your library is organized" in box(page)
    assert (" data-due=" in box(page).split(">")[0]) == (noun == "model")  # GDE-17: by itself only for a model
    assert ("Every member is a model" in box(page)) == (noun == "group")
    library = box(web.get(there.replace("&amp;", "&")).text)
    assert f'<a href="{address}?explain=page">Back to the {noun}</a>' in library and "Show me a model" not in library


def test_back_to_something_that_is_gone(web):
    """GDE-14: as from the overview."""
    page = web.get("/?explain=library&from=none").text
    assert f'<a href="/models/{sample.ID}?explain=page">Show me a model</a>' in page
