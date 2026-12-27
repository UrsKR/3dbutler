"""No request leaves the computer, in a real browser (specs/areas/vision.md, NFR-01)."""

from urllib.parse import urlparse

import pytest
from conftest import make_model

pytestmark = pytest.mark.ui



@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", keywords=["desk"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return serve(library), library


def test_no_requests_leave_the_machine(page, live):
    """NFR-01."""
    url, _ = live
    hosts = set()
    page.on("request", lambda request: hosts.add(urlparse(request.url).hostname))
    page.goto(url)
    page.goto(url + "/models/new")
    page.goto(url + "/settings")
    assert hosts == {"127.0.0.1"}
