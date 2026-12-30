"""Unpacking ZIP archives in the library, in a real browser (specs/areas/sorting.md)."""

import zipfile

import pytest
from browser import shot
from conftest import make_group, make_model
from meshes import binary_stl
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8f21"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8f21"


@pytest.fixture
def pack(tmp_path):
    cube = binary_stl(tmp_path / "cube.stl").read_bytes()

    def make(archive, *names):
        archive.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
            for name in names:
                target.writestr(name, cube)
    return make


@pytest.fixture
def live_set(tmp_path, serve, pack):
    library = tmp_path / "library"
    pack(library / "Set" / "Knight.zip", "Knight/knight.stl", "Knight/readme.txt")
    pack(library / "Set" / "Dragon.zip", "dragon.stl")
    pack(library / "Set" / "Both.zip", "A/a.stl", "B/b.stl")
    pack(library / "Set" / "photos.zip", "photo.jpg")
    return serve(library), library


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_a_folder_of_archives(page, live_set, theme):
    """AC-SRT-33, AC-SRT-36, AC-SRT-42 (ZIP-11, ZIP-13, ZIP-18)."""
    base, library = live_set
    page.emulate_media(color_scheme=theme)
    page.goto(f"{base}/sort")
    group = page.get_by_role("radio", name="A group of related models")
    expect(group).to_be_disabled()
    expect(page.locator("[data-group-refused]")).to_have_text(
        "Not possible with Both.zip. To form a group, every archive needs model files directly in its folder.")
    expect(page.get_by_text("It has no model file.")).to_be_visible()
    expect(page.get_by_role("checkbox", name="Delete the unpacked archives for good")).not_to_be_checked()
    shot(page, f"set-{theme}")
    page.get_by_role("checkbox", name="Unpack Both.zip").uncheck()
    expect(group).to_be_enabled()
    expect(page.locator("[data-group-refused]")).to_be_hidden()
    group.check()
    page.get_by_role("checkbox", name="Unpack Both.zip").check()
    expect(group).to_be_disabled()
    expect(group).not_to_be_checked()
    page.get_by_role("checkbox", name="Unpack Both.zip").uncheck()
    group.check()
    page.get_by_role("checkbox", name="Delete the unpacked archives for good").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("Set is a group now.")).to_be_visible()
    assert sorted(p.name for p in (library / "Set").glob("*.zip")) == ["Both.zip", "photos.zip"]
    assert (library / "Set" / "Knight" / "knight.stl").is_file()


def test_the_page_says_that_it_is_unpacking(page, live_set):
    """ZIP-15: also, a second click changes nothing."""
    base, _ = live_set
    page.goto(f"{base}/sort")
    sent = []
    page.route("**/sort", lambda route: (sent.append(route.request.method), route.fulfill(status=204)))  # the page stays
    page.get_by_role("radio", name="One model").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.locator("[data-unpacking]")).to_have_text("Unpacking the archives ...")
    page.get_by_role("button", name="Continue").click()
    page.wait_for_timeout(200)
    assert sent == ["POST"]


def test_nothing_ticked(page, live_set):
    """ZIP-13."""
    page.goto(f"{live_set[0]}/sort")
    for name in ("Both.zip", "Dragon.zip", "Knight.zip"):
        page.get_by_role("checkbox", name=f"Unpack {name}").uncheck()
    page.get_by_role("radio", name="One model").check()
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_role("alert")).to_have_text("Please tick at least one archive.")
    expect(page.get_by_role("radio", name="One model")).to_be_checked()


def test_a_single_archive(page, tmp_path, serve, pack):
    """AC-SRT-34, AC-SRT-35 (ZIP-12)."""
    library = tmp_path / "library"
    pack(library / "Box" / "box.zip", "box.stl", "Lid/lid.stl")
    pack(library / "Hook" / "download-123.zip", "Hook v2/hook.stl")
    page.goto(f"{serve(library)}/sort")
    shot(page, "single")
    page.get_by_role("button", name="Unpack").click()
    expect(page.get_by_text("Unpacked box.zip.")).to_be_visible()
    expect(page.get_by_role("radio", name="Several unrelated models")).to_be_visible()
    page.get_by_role("link", name="Later").click()
    expect(page.locator(".sort-folder code")).to_have_text("Hook")
    page.wait_for_load_state()  # the keys work once the scripts have run
    page.keyboard.press("ControlOrMeta+Enter")
    expect(page.get_by_text("Hook is one model now.")).to_be_visible()
    assert (library / "Hook" / "hook.stl").is_file()


def test_archives_next_to_models(page, tmp_path, serve, pack):
    """AC-SRT-44 (ZIP-19)."""
    library = tmp_path / "library"
    make_model(library, "Figures/Knight")
    pack(library / "Figures" / "Dragon.zip", "dragon.stl")
    pack(library / "Figures" / "Orc.zip", "orc.stl")
    page.goto(serve(library) + "/?problems=1")
    page.get_by_role("link", name="Unpack 2 archives").scroll_into_view_if_needed()
    shot(page, "problems")
    page.get_by_role("link", name="Unpack 2 archives").click()
    dialog = page.locator("dialog.page-dialog")
    expect(dialog.get_by_role("heading")).to_have_text("Unpack 2 archives")
    shot(page, "beside")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    assert not (library / "Figures" / "Dragon").exists()
    page.get_by_role("link", name="Unpack 2 archives").click()
    dialog.get_by_role("checkbox", name="Unpack Orc.zip").uncheck()
    dialog.get_by_role("button", name="Unpack").click()
    expect(page.get_by_text("Unpacked Dragon.zip.")).to_be_visible()
    expect(page.get_by_role("link", name="Unpack archive")).to_be_visible()  # Dragon.zip is ignored now
    shot(page, "beside-done")
    assert (library / "Figures" / "Dragon" / "dragon.stl").is_file() and not (library / "Figures" / "Orc").exists()
    page.get_by_role("button", name="Ignore archive").click()
    question = page.locator("dialog.app-dialog")
    expect(question.get_by_text("Ignore Orc.zip in Figures?")).to_be_visible()
    shot(page, "ignore")
    question.get_by_role("button", name="Ignore").click()
    expect(page.get_by_text("1 archive is ignored now.")).to_be_visible()
    expect(page.locator("#problems")).to_have_count(0)


def test_an_archive_of_a_model(page, tmp_path, serve, pack):
    """AC-SRT-45, AC-SRT-39 (ZIP-15, ZIP-20)."""
    library = tmp_path / "library"
    hook = make_model(library, "Hook", id=ID, files=("hook.stl",))
    pack(hook / "more.zip", "peg.stl")
    page.goto(f"{serve(library)}/models/{ID}")
    shot(page, "model")
    unpack = page.get_by_role("link", name="Unpack more.zip")
    unpack.click()
    dialog = page.locator("dialog.page-dialog")
    expect(dialog.get_by_role("heading")).to_have_text("Unpack more.zip")
    shot(page, "model-question")
    pack(hook / "more.zip", "peg.stl", "another.stl")
    dialog.get_by_role("button", name="Unpack").click()
    expect(dialog.get_by_role("alert")).to_contain_text("more.zip has changed")
    dialog.get_by_role("button", name="Unpack").click()
    expect(dialog).to_have_count(0)
    expect(page.get_by_text("Unpacked more.zip into the new folder more.")).to_be_visible()
    expect(page.get_by_role("link", name="Preview more/peg.stl")).to_be_visible()
    shot(page, "model-done")


def test_an_archive_of_a_group(page, tmp_path, serve, pack):
    """AC-SRT-45 (ZIP-20)."""
    library = tmp_path / "library"
    group = make_group(library, "Shelf", id=SHELF)
    make_model(group, "Hook")
    pack(group / "Dragon.zip", "dragon.stl")
    page.goto(f"{serve(library)}/groups/{SHELF}")
    page.get_by_role("link", name="Unpack Dragon.zip").click()
    dialog = page.locator("dialog.page-dialog")
    dialog.get_by_role("checkbox", name="Delete the unpacked archive for good").check()
    shot(page, "group-question")
    dialog.get_by_role("button", name="Unpack").click()
    expect(page.get_by_role("heading", name="Members · 2")).to_be_visible()
    assert not (group / "Dragon.zip").exists() and (group / "Dragon" / "dragon.stl").is_file()
