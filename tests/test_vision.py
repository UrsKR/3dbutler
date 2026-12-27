"""Vision and constraints (specs/areas/vision.md): Q-484 and Q-486, version 1.4.11."""

import html
import re
import time

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library_root=library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765")


@pytest.mark.parametrize(("files", "label"), [
    (["Dragon.stl", "Dragon.3mf"], "Create model folder"),
    (["Dragon.stl", "Castle.stl"], "Create 2 model folders")])
def test_the_button_fits_the_number_of_model_folders(web, library, files, label):
    """AC-VIS-06, FIX-01, Q-486."""
    for name in files:
        (library / name).write_bytes(b"solid a\nendsolid a\n")
    page = html.unescape(web.get("/").text)
    assert re.findall(r">(Create[^<]*model folder[^<]*)</button>", page) == [label]


def test_a_library_with_1000_models_stays_fast(web, library):
    """AC-VIS-03, NFR-08, Q-484. The spec says one second. The limits are several times that, since the computers of
    GitHub are slow at times; they are there to notice if something becomes many times slower."""
    for number in range(1000):
        name = f"Model {number:04}"
        make_model(library, f"Category {number % 20}/Level {number % 60}/{name}", title=name,
                   files=(f"{name}.stl", f"{name}.3mf", f"{name}.gcode"), keywords=[f"word {number % 50}"])

    def seconds(address: str, models: int) -> float:
        start = time.perf_counter()
        page = web.get(address).text
        taken = time.perf_counter() - start
        assert page.count('class="model-card') == models
        return taken

    web.get("/")  # reads the library
    assert seconds("/", 1000) < 4
    assert seconds("/?q=Model 05", 100) < 4
    assert seconds("/?kw=word 7", 20) < 4
    start = time.perf_counter()
    web.post("/rescan", follow_redirects=False)
    assert time.perf_counter() - start < 15
