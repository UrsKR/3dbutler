"""UI acceptance tests in a real browser (Playwright): SPEC-005, NFR-02."""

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


def card_titles(page):
    return sorted(page.locator(".model-card .title").all_inner_texts())


def test_overview_shows_all_models(page, live):
    url, _ = live
    page.goto(url)
    assert card_titles(page) == ["Cable Clip", "Lid rack", "Node Panel"]


def test_search_updates_while_typing(page, live):
    """OVR-04 AC-OVR-05: no Enter, no button."""
    url, _ = live
    page.goto(url)
    page.get_by_role("searchbox").press_sequentially("clip")
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert card_titles(page) == ["Cable Clip"]


def test_no_requests_leave_the_machine(page, live):
    """NFR-01."""
    url, _ = live
    hosts = set()
    page.on("request", lambda request: hosts.add(urlparse(request.url).hostname))
    page.goto(url)
    page.goto(url + "/models/new")
    page.goto(url + "/settings")
    assert hosts == {"127.0.0.1"}
