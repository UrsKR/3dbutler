"""No request leaves the computer, in a real browser (specs/areas/vision.md, NFR-01)."""

from urllib.parse import urlparse

import pytest
from browser import open_viewer
from conftest import make_model
from meshes import binary_stl

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", keywords=["desk"])
    make_model(library, "Home/Kitchen/Lid rack")
    binary_stl(make_model(library, "Node Panel", id=ID, files=()) / "panel.stl")
    return serve(library), library


def test_no_requests_leave_the_machine(page, live):
    """AC-VIS-01, NFR-01."""
    url, _ = live
    hosts = set()
    page.on("request", lambda request: hosts.add(urlparse(request.url).hostname))
    page.goto(url)
    open_viewer(page, f"{url}/models/{ID}")
    page.goto(url + "/models/new")
    page.goto(url + "/settings")
    assert hosts == {"127.0.0.1"}
