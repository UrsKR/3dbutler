"""Adding, opening and showing files in a real browser (specs/areas/file-types.md, FIL-05, FIL-09, FIL-10)."""

import pytest
from conftest import STL_BYTES, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


class FakeOpener:
    def __init__(self):
        self.calls = []

    def open(self, path):
        self.calls.append(("open", path.name))

    def reveal(self, path):
        self.calls.append(("reveal", path.name))


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=ID, files=("lid.stl", "info.pdf"))
    opener = FakeOpener()
    return serve(library, opener=opener), library, opener


def test_add_open_and_show(page, live, tmp_path):
    url, _library, opener = live
    new = tmp_path / "upload" / "lid.stl"
    new.parent.mkdir()
    new.write_bytes(STL_BYTES)
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("link", name="Edit files").click()  # INE-26
    with page.expect_file_chooser() as chooser:  # DET-11: the button opens the dialog, confirming adds
        page.get_by_role("button", name="Add files").click()
    chooser.value.set_files([str(new)])
    expect(page.get_by_role("dialog").get_by_label("Part name for lid (2).stl")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    expect(page.locator(".files-printable")).to_contain_text("lid (2).stl")

    page.get_by_role("button", name="Open info.pdf").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    expect(page.get_by_role("button", name="Show lid.stl in file manager")).to_have_count(0)
    page.get_by_role("button", name="Show folder in file manager").click()
    expect(page).to_have_url(f"{url}/models/{ID}")
    assert opener.calls == [("open", "info.pdf"), ("reveal", "Lid rack")]


def test_cancelled_file_dialog_adds_nothing(page, live):
    """DET-11: cancelling the dialog leaves the page as it is."""
    url, _library, _ = live
    page.goto(f"{url}/models/{ID}")
    before = page.locator("table.files").inner_text()
    page.get_by_role("link", name="Edit files").click()  # INE-26
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Add files").click()
    chooser.value.set_files([])
    expect(page).to_have_url(f"{url}/models/{ID}")
    expect(page.locator(".error")).to_have_count(0)
    assert page.locator("table.files").inner_text() == before
