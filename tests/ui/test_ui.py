"""UI acceptance tests in a real browser (Playwright): SPEC-005, import dialog, NFR-02."""

from urllib.parse import urlparse

import pytest
from conftest import STL_BYTES, make_model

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
    """OVR-04 AC-2: no Enter, no button."""
    url, _ = live
    page.goto(url)
    page.get_by_role("searchbox").press_sequentially("clip")
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert card_titles(page) == ["Cable Clip"]


def test_category_navigation_filters(page, live):
    """OVR-13."""
    url, _ = live
    page.goto(url)
    page.locator("nav.categories").get_by_role("link", name="Kitchen").click()
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    assert card_titles(page) == ["Lid rack"]


def test_import_dialog(page, live, tmp_path):
    """ADD-10, ADD-11: create a model from a file on disk."""
    url, library = live
    source = tmp_path / "Downloads" / "tidy.stl"
    source.parent.mkdir()
    source.write_bytes(STL_BYTES)
    page.goto(url)
    page.get_by_text("Add", exact=True).click()  # SPEC-005 OVR-17: in the "Add" menu
    page.get_by_role("link", name="Add model").click()
    dialog = page.get_by_role("dialog", name="Add model")  # SPEC-061 DLG-20
    dialog.get_by_label("Title").fill("Cable Tidy")
    dialog.get_by_label("Category", exact=True).fill("Home / Study")  # SPEC-048 DEP-06
    dialog.get_by_label("Files").set_input_files(str(source))
    dialog.get_by_role("button", name="Add model").click()
    page.wait_for_url("**/models/*")
    assert page.locator("h1").inner_text() == "Cable Tidy"
    assert (library / "Home" / "Study" / "Cable Tidy" / "tidy.stl").exists()


def test_no_requests_leave_the_machine(page, live):
    """NFR-01, NFR-02."""
    url, _ = live
    hosts = set()
    page.on("request", lambda request: hosts.add(urlparse(request.url).hostname))
    page.goto(url)
    page.goto(url + "/models/new")
    page.goto(url + "/settings")
    assert hosts == {"127.0.0.1"}
