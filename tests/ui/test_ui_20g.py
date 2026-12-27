"""Step 20g in a real browser: dissolving a folder (SPEC-060 SPL-12 to SPL-15, AC-10, AC-12) and the options of the
import list (SPEC-050 CLN-19, CLN-21)."""

import re

import pytest
from browser import shot
from conftest import make_model, put
from playwright.sync_api import expect

pytestmark = pytest.mark.ui
ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e31"
DISSOLVE = "Dissolve it: Move the models to “Minis” and delete it afterwards"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Minis/Bundle", id=ID, files=("cat.stl", "dog.stl", "owl.stl", "license.txt", "notes.txt"),
               creator_name="Mini Maker")
    put(tmp_path, "Downloads/Lamp/lamp.stl", "Downloads/Hook/hook.stl")
    return serve(library), library, tmp_path / "Downloads"


def options(select):
    return select.locator("option").all_text_contents()


def test_dissolve(page, live):
    base, library, _ = live
    page.goto(f"{base}/models/{ID}")
    shot(page, "model")
    page.get_by_role("link", name="Split into models").click()
    page.get_by_label("Where owl.stl goes").select_option("Ignore and don't ask again")
    expect(page.locator(".split-model")).to_have_count(2)
    shot(page, "separate")
    page.get_by_label(DISSOLVE).check()
    expect(page.locator(".split-model")).to_have_count(3)  # SPL-13: a model file has to belong to a model
    notes = page.get_by_label("Where notes.txt goes")
    expect(notes).to_have_value("copy")
    assert options(notes) == ["cat", "dog", "owl", "New model", "Copy to every model", "Delete for good"]
    assert options(page.get_by_label("For all files in no model")) == [
        "For all...", "Copy to every model", "Delete for good"]
    expect(page.get_by_text("Each model gets a folder of its name in “Minis”.")).to_be_visible()
    expect(page.get_by_text("inside the present folder")).to_be_hidden()
    shot(page, "dissolve")
    page.get_by_role("link", name="By first word").click()  # keeps the choice
    expect(page.get_by_label(DISSOLVE)).to_be_checked()
    page.get_by_label("Where notes.txt goes").select_option("Delete for good")
    page.get_by_role("button", name="Split", exact=True).click()
    page.wait_for_url(re.compile(r"\?cat=Minis$"))
    expect(page.get_by_text("Bundle was dissolved. Its models are in “Minis” now.")).to_be_visible()
    shot(page, "dissolved")
    assert sorted(p.name for p in (library / "Minis").iterdir()) == ["cat", "dog", "owl"]
    assert sorted(p.name for p in (library / "Minis" / "owl").iterdir()) == ["3dbutler.json", "license.txt", "owl.stl"]


def test_not_possible(page, live):
    base, library, _ = live
    (library / "Minis/Bundle/images").mkdir()
    page.goto(f"{base}/models/{ID}/split")
    expect(page.get_by_text("The folder cannot be dissolved: the sub-folder “images” has no model files.")).to_be_visible()
    expect(page.get_by_label(DISSOLVE)).to_have_count(0)
    shot(page, "not-possible")


def test_import_options(page, live):
    """CLN-19, CLN-21."""
    base, _, source = live
    page.goto(f"{base}/models/import-folder?path={source}")
    expect(page.get_by_label("Import as one group")).to_be_hidden()
    shot(page, "import")
    page.get_by_text("Options", exact=True).click()
    page.get_by_label("Category", exact=True).fill("Home")
    page.get_by_role("button", name="Update list").click()
    expect(page.get_by_label("Category", exact=True)).to_be_visible()  # in use: open
    page.get_by_label("Import Lamp").uncheck()
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    overview = page.get_by_role("link", name="To the overview")
    expect(overview).to_have_count(1)
    expect(page.get_by_role("link", name="Import another folder")).to_have_count(0)
    assert overview.bounding_box()["y"] > page.locator(".bulk-list").bounding_box()["y"]
    shot(page, "imported")
    name = page.locator("#bulk-status code").first
    assert name.evaluate("e => getComputedStyle(e).fontSize === getComputedStyle(e.parentElement).fontSize")
