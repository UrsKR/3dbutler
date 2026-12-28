"""Choosing the library folder in a real browser (specs/areas/settings.md, SET-07 to SET-18)."""

import pytest
from browser import shot
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui



@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Study/Cable Clip", files=("clip.FCStd", "clip.stl"))
    make_model(library, "Home/Battery stand", files=("battery.3mf",))
    make_model(library, "Node Panel", files=("case.FCStd",))
    return serve(library)


@pytest.fixture
def folders(tmp_path):
    base = tmp_path / "disk"
    (base / "Models").mkdir(parents=True)
    (base / ".secret").mkdir()
    (base / "notes.txt").write_text("x")
    return base, None


def test_pick_library_directory(page, live, folders):
    """AC-SET-11, AC-SET-12 (SET-09, SET-11, SET-14)."""
    base, _ = folders
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder")
    field.fill(str(base))
    page.locator('[data-pick="directory"]').click()
    dialog = page.locator("dialog.picker")
    dialog.wait_for()
    expect(dialog.locator(".picker-path")).to_have_text(str(base))
    expect(dialog.locator(".picker-entry")).to_have_text(["Models"])
    dialog.get_by_label("Show hidden folders").check()
    dialog.locator(".picker-entry", has_text=".secret").wait_for()
    dialog.locator(".picker-entry", has_text="Models").click()
    expect(dialog.locator(".picker-path")).to_have_text(str(base / "Models"))
    dialog.get_by_role("button", name="Choose this folder").click()
    assert field.input_value() == str(base / "Models")
    page.wait_for_timeout(300)  # let the validation request finish
    expect(page.locator('.field-error[data-for="library_root"]')).to_have_text("")


def test_cancel_leaves_field_unchanged(page, live, folders):
    """AC-SET-11 (SET-09)."""
    base, _ = folders
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder")
    field.fill(str(base))
    page.locator('[data-pick="directory"]').click()
    page.locator("dialog.picker").get_by_role("button", name="Cancel").click()
    assert field.input_value() == str(base)
    assert not page.locator("dialog.picker").is_visible()


def test_typed_path_is_validated_immediately(page, live, tmp_path):
    """SET-07."""
    (tmp_path / "file.txt").write_text("x")
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder")
    field.fill(str(tmp_path / "file.txt"))
    field.blur()
    page.locator(".field-error", has_text="not a folder").wait_for()


# --- folders that are created (SET-15, SET-18) --------------------------------------------------------------

def test_missing_library_path_shows_notice(page, live, tmp_path):
    """SET-15."""
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder")
    field.fill(str(tmp_path / "new" / "3D Models"))
    field.blur()
    page.locator(".field-notice", has_text="will be created").wait_for()


def test_a_folder_created_while_choosing(page, live, folders):
    """SET-18."""
    base, _ = folders
    page.goto(live + "/settings")
    page.get_by_label("Library folder").fill(str(base))
    page.locator('[data-pick="directory"]').click()
    dialog = page.locator("dialog.picker")
    dialog.wait_for()
    dialog.get_by_role("button", name="New folder").click()
    dialog.get_by_label("Name of the new folder").fill("Fresh")
    dialog.get_by_role("button", name="Create").click()
    expect(dialog.locator(".picker-path")).to_have_text(str(base / "Fresh"))
    assert (base / "Fresh").is_dir()


# --- the first start (SET-29 to SET-34) ---------------------------------------------------------------------

def welcome(page):
    return page.get_by_role("dialog", name="Welcome to 3D Butler")


def test_the_first_start_is_a_dialog_in_front_of_the_overview(page, serve):
    """AC-1 of SPEC-069 (SET-29, SET-30)."""
    page.goto(serve())
    expect(welcome(page)).to_be_visible()
    expect(page.get_by_label("Library folder")).to_be_focused()
    for behind in (".topbar", ".categories", "input[type=search]"):
        expect(page.locator(behind)).to_be_visible()
    assert "There are no models yet" not in page.locator("body").inner_text()
    shot(page, "first-start")
    seen = set()
    for _ in range(12):
        page.keyboard.press("Tab")
        seen.add(page.evaluate("document.activeElement === document.body || !!document.activeElement.closest('dialog')"))
    assert seen == {True}
    for behind in (page.locator(".topbar .brand"), page.locator("input[type=search]")):
        box = behind.bounding_box()
        page.mouse.click(box["x"] + 5, box["y"] + box["height"] / 2)
        expect(welcome(page)).to_be_visible()
        assert page.evaluate("!document.activeElement.closest('header, main')")


def test_the_first_start_cannot_be_dismissed(page, serve, tmp_path):
    """AC-3 of SPEC-069 (SET-31): what was typed stays, too."""
    page.goto(serve())
    page.get_by_label("Library folder").press_sequentially("/Mod")
    page.evaluate("""() => {
        window.timesClosed = 0;
        document.querySelector('dialog').addEventListener('close', () => window.timesClosed++);
    }""")
    for _ in range(4):
        page.keyboard.press("Escape")
        page.wait_for_timeout(100)
        expect(welcome(page)).to_be_visible()
        assert page.evaluate("document.querySelector('dialog').matches(':modal')")
    assert page.evaluate("window.timesClosed") == 0  # it does not flicker
    page.evaluate("document.querySelector('dialog').close()")  # as a browser does that ignores this
    expect(welcome(page)).to_be_visible()
    expect(page.get_by_label("Library folder")).to_have_value("/Mod")


def test_quitting_on_the_first_start(page, serve, tmp_path):
    """AC-2 and AC-3 of SPEC-069 (SET-30, SET-31): nothing was written."""
    page.goto(serve())
    leave = welcome(page).get_by_role("button", name="Quit 3D Butler")
    assert leave.bounding_box()["x"] - welcome(page).bounding_box()["x"] < 40  # on the left
    leave.click()
    question = page.get_by_role("dialog", name="3D Butler", exact=True)
    expect(question).to_contain_text("Quit 3D Butler?")
    page.keyboard.press("Escape")
    expect(question).to_have_count(0)
    expect(welcome(page)).to_be_visible()
    leave.click()
    with page.expect_request(lambda request: request.url.endswith("/quit") and request.method == "POST"):
        question.get_by_role("button", name="Quit").click()
    assert not (tmp_path / "config" / "settings.json").exists()
    assert not (tmp_path / "Models").exists()


def test_the_first_start_after_an_interruption(page, serve):
    """SET-31, LCH-14: the notice that 3D Butler has stopped lies over the dialog, and the dialog is still there after it."""
    page.goto(serve())
    page.route("**/api/health", lambda route: route.abort())
    page.evaluate("window.dispatchEvent(new Event('focus'))")
    notice = page.locator(".liveness-notice")
    expect(notice).to_be_visible(timeout=10000)
    page.wait_for_timeout(200)
    assert page.evaluate("!!document.elementFromPoint(innerWidth / 2, innerHeight / 2).closest('.liveness-notice')")
    page.unroute("**/api/health")
    page.evaluate("window.dispatchEvent(new Event('focus'))")
    expect(notice).to_have_count(0, timeout=10000)
    expect(welcome(page)).to_be_visible()


def test_a_folder_with_models_on_the_first_start(page, serve, tmp_path):
    """AC-4 of SPEC-069 (SET-32); the other half, a new folder, is AC-DLG-19."""
    for name in ("Hook", "Pot"):
        make_model(tmp_path / "Models", f"Home/{name}")
    page.goto(serve())
    page.get_by_label("Library folder").fill(str(tmp_path / "Models"))
    page.get_by_role("button", name="Save").click()
    expect(page.locator(".model-card .title")).to_have_text(["Hook", "Pot"])
    expect(welcome(page)).to_have_count(0)
    expect(page.get_by_role("heading", name="How your library is organized")).to_be_visible()


def test_a_refused_folder_on_the_first_start(page, serve, tmp_path):
    """AC-5 of SPEC-069 (SET-33)."""
    file = tmp_path / "notes.txt"
    file.write_text("x")
    page.goto(serve())
    page.get_by_label("Library folder").fill(str(file))
    page.get_by_label("Library folder").press("Enter")
    expect(welcome(page).get_by_role("alert")).to_contain_text("not a folder")
    expect(page.get_by_label("Library folder")).to_have_value(str(file))
    assert page.evaluate("document.querySelector('dialog').matches(':modal')")
    shot(page, "first-start-refused")


def test_the_folder_browser_on_the_first_start(page, serve, tmp_path):
    """AC-6 of SPEC-069 (SET-29)."""
    page.goto(serve())
    page.get_by_label("Library folder").fill(str(tmp_path))
    page.get_by_role("button", name="Choose ...").click()
    browser = page.get_by_role("dialog", name="Choose a folder")
    expect(browser.locator(".picker-path")).to_have_text(str(tmp_path))
    shot(page, "first-start-browser")
    page.keyboard.press("Escape")
    expect(browser).to_have_count(0)
    expect(welcome(page)).to_be_visible()
    page.get_by_role("button", name="Choose ...").click()
    browser.get_by_role("button", name="Choose this folder").click()
    expect(page.get_by_label("Library folder")).to_have_value(str(tmp_path))


@pytest.mark.parametrize("size", [(480, 700), (900, 300)])
def test_the_first_start_in_a_small_window(page, serve, size):
    """SET-29, DLG-16."""
    page.set_viewport_size({"width": size[0], "height": size[1]})
    page.goto(serve())
    for name in ("Quit 3D Butler", "Save"):
        expect(welcome(page).get_by_role("button", name=name)).to_be_in_viewport(ratio=1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    shot(page, f"first-start-{size[0]}")


def test_the_first_start_without_javascript(browser, serve, tmp_path):
    """SET-34: nothing behind the dialog can be used either."""
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    url = serve()
    page.goto(url)
    expect(welcome(page)).to_be_visible()
    shot(page, "first-start-no-js")
    for behind in ("header", "main", "footer"):
        expect(page.locator(behind)).to_have_attribute("inert", "")
    page.get_by_label("Library folder").fill(str(tmp_path / "Models"))
    page.get_by_role("button", name="Save").click()
    expect(page).to_have_url(f"{url}/")
    expect(page.locator(".model-card")).to_have_count(1)
    context.close()

