""""Add folder / archive" with a ZIP archive in a real browser (specs/areas/adding.md)."""

import threading
import zipfile

import pytest
from browser import shot
from conftest import STL_BYTES
from playwright.sync_api import expect

from threedbutler import unpacking

pytestmark = pytest.mark.ui


def pack(archive, *names):
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "w") as target:
        for name in names:
            target.writestr(name, STL_BYTES)
    return archive


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    library.mkdir()
    return serve(library), library, tmp_path / "Downloads"


def open_dialog(page, url):
    page.goto(url)
    page.get_by_text("Add", exact=True).click()
    page.get_by_role("link", name="Add folder / archive").click()
    dialog = page.get_by_role("dialog", name="Add folder / archive")
    expect(dialog).to_be_visible()
    return dialog


def test_an_archive_from_the_folder_browser(page, live):
    """AC-ADD-51, AC-ADD-55 (ADD-31, ADD-62)."""
    url, library, downloads = live
    pack(downloads / "Home" / "Hook.zip", "hook.stl")
    dialog = open_dialog(page, url)
    dialog.get_by_label("Folder or ZIP archive").fill(str(downloads / "Home"))
    dialog.get_by_role("button", name="Choose ...").click()
    browser = page.get_by_role("dialog", name="Choose a folder or ZIP archive")
    expect(browser.locator('.picker-entry.archive [data-icon="file-archive"]')).to_be_visible()
    shot(page, "folder-browser")
    browser.get_by_role("button", name="Hook.zip").click()
    expect(dialog.get_by_label("Title")).to_have_value("Hook")
    expect(dialog.get_by_label("Category")).to_have_value("Home")
    shot(page, "chosen")
    dialog.get_by_role("button", name="Add archive").click()
    expect(page.get_by_role("heading", name="Hook")).to_be_visible()
    assert (library / "Home" / "Hook" / "hook.stl").is_file()


def test_the_dialog_says_that_it_unpacks(page, live, monkeypatch):
    """ADD-66."""
    url, _, downloads = live
    archive = pack(downloads / "Hook.zip", "hook.stl")
    go_on, original = threading.Event(), unpacking.unpack
    monkeypatch.setattr(unpacking, "unpack", lambda *args: go_on.wait(20) and original(*args))
    dialog = open_dialog(page, url)
    dialog.get_by_label("Folder or ZIP archive").fill(str(archive))
    dialog.get_by_role("button", name="Continue").click()
    expect(dialog.get_by_role("status")).to_have_text("Unpacking the archive ...")
    shot(page, "unpacking")
    go_on.set()
    expect(dialog.get_by_label("Title")).to_have_value("Hook")
    expect(dialog.get_by_text("Unpacking the archive ...")).to_have_count(0)


def test_a_large_archive(page, live, monkeypatch):
    """AC-ADD-62 (ADD-71)."""
    url, _, downloads = live
    monkeypatch.setattr(unpacking, "ASK_ABOVE", 5)
    archive = pack(downloads / "Hook.zip", "hook.stl")
    for button in ("Cancel", "Unpack"):
        dialog = open_dialog(page, url)
        dialog.get_by_label("Folder or ZIP archive").fill(str(archive))
        dialog.get_by_role("button", name="Continue").click()
        expect(dialog).to_contain_text("This archive is large")
        shot(page, "large")
        dialog.get_by_role("button", name=button).or_(dialog.get_by_role("link", name=button)).click()
        if button == "Cancel":
            expect(dialog).to_have_count(0)
    expect(dialog.get_by_label("Title")).to_have_value("Hook")


def test_several_models_in_an_archive(page, live):
    """AC-ADD-53 (ADD-31): the list is a page of its own (ADD-48)."""
    url, library, downloads = live
    archive = pack(downloads / "Set.zip", "Knight/knight.stl", "Dragon/dragon.stl")
    dialog = open_dialog(page, url)
    dialog.get_by_label("Folder or ZIP archive").fill(str(archive))
    dialog.get_by_role("button", name="Continue").click()
    expect(page.get_by_role("heading", name="2 folders found")).to_be_visible()
    shot(page, "list")
    page.get_by_role("button", name="Import selected folders").click()
    expect(page.get_by_text("2 models were imported")).to_be_visible(timeout=20_000)
    assert (library / "Knight" / "knight.stl").is_file()


def test_only_an_archive_in_add_model(page, live):
    """AC-ADD-61 (ADD-70): said as soon as it is chosen, and the link leads on."""
    url, _, downloads = live
    archive = pack(downloads / "Hook.zip", "hook.stl")
    model = downloads / "peg.stl"
    model.write_bytes(STL_BYTES)
    page.goto(url)
    page.get_by_text("Add", exact=True).click()
    page.get_by_role("link", name="Add model").click()
    dialog = page.get_by_role("dialog", name="Add model")
    hint = dialog.get_by_text("This is an archive.")
    expect(hint).to_be_hidden()
    dialog.locator("input[type=file]").set_input_files([str(archive)])
    expect(hint).to_be_visible()
    shot(page, "add-model")
    dialog.locator("input[type=file]").set_input_files([str(archive), str(model)])
    expect(hint).to_be_hidden()
    dialog.locator("input[type=file]").set_input_files([str(archive)])
    hint.get_by_role("link", name="Add folder / archive").click()
    expect(page.get_by_role("dialog", name="Add folder / archive")).to_be_visible()
