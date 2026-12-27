"""Vision and constraints (specs/areas/vision.md): Q-484 and Q-486, version 1.4.11."""

import html
import re
import time

import pytest
from conftest import client_for, make_model

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def rack_client(config_dir, library):
    make_model(library, "Home/Lid rack", id=ID)
    return client_for(config_dir, library)


@pytest.mark.parametrize(("files", "label"), [
    (["Dragon.stl", "Dragon.3mf"], "Create model folder"),
    (["Dragon.stl", "Castle.stl"], "Create 2 model folders")])
def test_the_button_fits_the_number_of_model_folders(client, library, files, label):
    """AC-VIS-06, FIX-01, Q-486."""
    for name in files:
        (library / name).write_bytes(b"solid a\nendsolid a\n")
    page = html.unescape(client.get("/").text)
    assert re.findall(r">(Create[^<]*model folder[^<]*)</button>", page) == [label]


def test_a_library_with_1000_models_stays_fast(client, library):
    """AC-VIS-03, NFR-08, Q-484. The spec says one second. The limits are several times that, since the computers of
    GitHub are slow at times; they are there to notice if something becomes many times slower."""
    for number in range(1000):
        name = f"Model {number:04}"
        make_model(library, f"Category {number % 20}/Level {number % 60}/{name}", title=name,
                   files=(f"{name}.stl", f"{name}.3mf", f"{name}.gcode"), keywords=[f"word {number % 50}"])

    def seconds(address: str, models: int) -> float:
        start = time.perf_counter()
        page = client.get(address).text
        taken = time.perf_counter() - start
        assert page.count('class="model-card') == models
        return taken

    client.get("/")  # reads the library
    assert seconds("/", 1000) < 4
    assert seconds("/?q=Model 05", 100) < 4
    assert seconds("/?kw=word 7", 20) < 4
    start = time.perf_counter()
    client.post("/rescan", follow_redirects=False)
    assert time.perf_counter() - start < 15


def test_a_model_with_100_files_lists_all(client, library):
    """AC-VIS-04."""
    names = [f"part {number:03}.stl" for number in range(100)]
    make_model(library, "Kit", id=ID, files=names)
    assert re.findall(r"<td>(part \d+\.stl)</td>", client.get(f"/models/{ID}").text) == names


def test_static_files_are_versioned(rack_client, library):
    """AC-VIS-07, NFR-12: the address changes with the content."""
    page = rack_client.get("/").text
    css = re.search(r'href="(/static/app\.css\?v=[0-9a-f]+)"', page)
    assert css and re.search(r'src="/static/vendor/htmx\.min\.js\?v=[0-9a-f]+"', page)
    assert re.search(r'src="/static/overview\.js\?v=[0-9a-f]+"', page)
    assert rack_client.get(css.group(1)).status_code == 200
