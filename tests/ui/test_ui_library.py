"""Deleting in a real browser (specs/areas/library.md, TRS-01, TRS-02)."""

import pytest
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Shelf", id=ID, files=("bracket_final2.stl", "shelf.stl", "readme.pdf"),
               file_info={"bracket_final2.stl": {"part_name": "bracket"}, "shelf.stl": {"part_name": "shelf"}})
    return serve(library), library / "Home" / "Shelf"


def files(model):
    return sorted(p.name for p in model.iterdir())


def test_delete_file_asks_first(page, live):
    """AC-LIB-15, INE-18, INE-11; since step 25d in the row of the file."""
    url, model = live
    page.goto(f"{url}/models/{ID}/edit")
    page.on("dialog", lambda d: pytest.fail(f"browser dialog shown: {d.message}"))
    page.get_by_role("button", name="Delete readme.pdf").click()
    expect(page.get_by_text("Delete readme.pdf for good? It cannot be restored.")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("button", name="Delete readme.pdf")).to_be_visible()
    assert "readme.pdf" in files(model)
    page.get_by_role("button", name="Delete readme.pdf").click()
    page.get_by_role("button", name="Delete", exact=True).click()
    expect(page.get_by_text("readme.pdf")).to_have_count(0)
    expect(page).to_have_url(f"{url}/models/{ID}/edit")
    assert "readme.pdf" not in files(model)


def test_unsaved_changes_block_delete(page, live):
    """INE-18, INE-11, TDY-01, TDY-04: save first."""
    url, model = live
    page.goto(f"{url}/models/{ID}/edit")
    page.get_by_label("Part name for bracket_final2.stl").fill("arm")
    page.get_by_role("button", name="Delete readme.pdf").click()
    expect(page.locator(".form-status")).to_have_text("Save or cancel your changes first.")
    assert "readme.pdf" in files(model)
    expect(page).to_have_url(f"{url}/models/{ID}/edit")


def test_delete_model(page, live):
    """AC-LIB-17, INE-18, INE-11."""
    url, model = live
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("link", name="Delete model").click()
    page.get_by_role("button", name="Delete model and files").click()
    expect(page).to_have_url(f"{url}/?deleted=Shelf")
    expect(page.get_by_role("status")).to_contain_text("Shelf")
    assert not model.exists()
