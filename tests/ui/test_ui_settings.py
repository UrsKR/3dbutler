"""Choosing the library folder in a real browser (specs/areas/settings.md, SET-07 to SET-18)."""

import re

import pytest
from browser import shot
from conftest import make_model, put, snapshot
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
    field = page.get_by_label("Library folder", exact=True)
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
    field = page.get_by_label("Library folder", exact=True)
    field.fill(str(base))
    page.locator('[data-pick="directory"]').click()
    page.locator("dialog.picker").get_by_role("button", name="Cancel").click()
    assert field.input_value() == str(base)
    assert not page.locator("dialog.picker").is_visible()


def test_typed_path_is_validated_immediately(page, live, tmp_path):
    """SET-07."""
    (tmp_path / "file.txt").write_text("x")
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder", exact=True)
    field.fill(str(tmp_path / "file.txt"))
    field.blur()
    page.locator(".field-error", has_text="not a folder").wait_for()


# --- folders that are created (SET-15, SET-18) --------------------------------------------------------------

def test_missing_library_path_shows_notice(page, live, tmp_path):
    """SET-15."""
    page.goto(live + "/settings")
    field = page.get_by_label("Library folder", exact=True)
    field.fill(str(tmp_path / "new" / "3D Models"))
    field.blur()
    page.locator(".field-notice", has_text="will be created").wait_for()


def test_a_folder_created_while_choosing(page, live, folders):
    """SET-18."""
    base, _ = folders
    page.goto(live + "/settings")
    page.get_by_label("Library folder", exact=True).fill(str(base))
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


NEW, COLLECTION = "A new or empty folder", "The folder with your current collection"


def choose(page, kind, folder):
    welcome(page).get_by_role("link", name=kind).click()
    page.get_by_label("Library folder", exact=True).fill(str(folder))


def folder_screen(page, kind=NEW):
    return page.get_by_role("dialog", name={NEW: "Choose a new or empty folder",
                                            COLLECTION: "Choose the folder with your current collection"}[kind])


def import_models(page):
    return page.get_by_role("dialog", name="Import your models")


def add_folder(page):
    return page.get_by_role("dialog", name="Add folder")


def library_guide(page):
    return page.get_by_role("complementary", name="How your library is organized")


def hint(page):
    return page.get_by_role("complementary", name="Adding models")


def test_the_first_start_is_a_dialog_in_front_of_the_overview(page, serve):
    """AC-SET-29 (SET-29, SET-30)."""
    page.goto(serve())
    expect(welcome(page)).to_be_visible()
    expect(page.locator("dialog")).to_be_focused()  # Q-518: neither choice looks selected
    for behind in (".topbar", ".categories", "input[type=search]"):
        expect(page.locator(behind)).to_be_visible()
    assert page.locator(".thumbnail").evaluate("image => image.complete && image.naturalWidth > 100")
    shot(page, "first-start")
    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name=NEW)).to_be_focused()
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
    """AC-SET-31 (SET-31): on both screens; what was typed stays, too."""
    page.goto(serve())
    for _ in range(3):
        page.keyboard.press("Escape")
        page.wait_for_timeout(100)
        expect(welcome(page)).to_be_visible()
    welcome(page).get_by_role("link", name=NEW).click()
    expect(page.get_by_label("Library folder", exact=True)).to_be_focused()
    page.keyboard.type("/Mod")
    page.evaluate("""() => {
        window.timesClosed = 0;
        document.querySelector('dialog').addEventListener('close', () => window.timesClosed++);
    }""")
    for _ in range(4):
        page.keyboard.press("Escape")
        page.wait_for_timeout(100)
        expect(folder_screen(page)).to_be_visible()
        assert page.evaluate("document.querySelector('dialog').matches(':modal')")
    assert page.evaluate("window.timesClosed") == 0  # it does not flicker
    page.evaluate("document.querySelector('dialog').close()")  # as a browser does that ignores this
    expect(folder_screen(page)).to_be_visible()
    expect(page.get_by_label("Library folder", exact=True)).to_have_value("/Mod")


def test_quitting_on_the_first_start(page, serve, tmp_path):
    """AC-SET-30 and AC-SET-31 (SET-30, SET-31): nothing was written."""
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
    """AC-SET-39 (SET-32, SET-40): managed with 3D Butler before, so nothing is asked."""
    for name in ("Hook", "Pot"):
        make_model(tmp_path / "Models", f"Home/{name}")
    page.goto(serve())
    choose(page, COLLECTION, tmp_path / "Models")
    page.get_by_role("button", name="Continue").click()
    expect(page.locator(".model-card .title")).to_have_text(["Hook", "Pot"])
    expect(page.locator("dialog")).to_have_count(0)
    expect(library_guide(page)).to_be_visible()


def test_a_refused_folder_on_the_first_start(page, serve, tmp_path):
    """AC-SET-33 (SET-33)."""
    file = tmp_path / "notes.txt"
    file.write_text("x")
    page.goto(serve())
    choose(page, NEW, file)
    page.get_by_label("Library folder", exact=True).press("Enter")
    expect(folder_screen(page).get_by_role("alert")).to_contain_text("not a folder")
    expect(page.get_by_label("Library folder", exact=True)).to_have_value(str(file))
    assert page.evaluate("document.querySelector('dialog').matches(':modal')")
    shot(page, "first-start-refused")


def test_the_folder_browser_on_the_first_start(page, serve, tmp_path):
    """AC-SET-34 (SET-45)."""
    page.goto(serve())
    choose(page, NEW, tmp_path)
    page.get_by_role("button", name="Choose ...").click()
    browser = page.get_by_role("dialog", name="Choose a folder")
    expect(browser.locator(".picker-path")).to_have_text(str(tmp_path))
    shot(page, "first-start-browser")
    page.keyboard.press("Escape")
    expect(browser).to_have_count(0)
    expect(folder_screen(page)).to_be_visible()
    page.get_by_role("button", name="Choose ...").click()
    browser.get_by_role("button", name="Choose this folder").click()
    expect(page.get_by_label("Library folder", exact=True)).to_have_value(str(tmp_path))


@pytest.mark.parametrize("size", [(480, 700), (900, 300)])
def test_the_first_start_in_a_small_window(page, serve, size):
    """SET-29, DLG-16."""
    page.set_viewport_size({"width": size[0], "height": size[1]})
    page.goto(serve())
    expect(welcome(page).get_by_role("button", name="Quit 3D Butler")).to_be_in_viewport(ratio=1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    shot(page, f"first-start-{size[0]}")
    welcome(page).get_by_role("link", name=COLLECTION).click()
    for role, name in (("link", "Back"), ("button", "Continue")):
        expect(folder_screen(page, COLLECTION).get_by_role(role, name=name)).to_be_in_viewport(ratio=1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    shot(page, f"first-start-folder-{size[0]}")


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
    choose(page, NEW, tmp_path / "Models")
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("link", name="Continue").click()
    page.get_by_role("link", name="Not now").click()
    expect(page.locator(".model-card")).to_have_count(1)
    expect(hint(page)).to_be_visible()
    hint(page).get_by_role("link", name="Close").click()
    expect(page).to_have_url(f"{url}/")
    expect(hint(page)).to_have_count(0)
    context.close()


def test_the_picture_behind_the_first_start(page, serve, tmp_path):
    """SET-30: it shows what the overview shows with nothing but the sample model."""
    texts = """() => ['.sidebar', '.result-bar', '.cards'].map(
        (part) => document.querySelector(part).innerText.split(/\\s+/).filter(Boolean).join(' '))"""
    boxes = """() => ['.sidebar', '.filters', '.cards .model-card', '.thumbnail', '.keyword-filter', '.keywords-button'].map((part) => {
        const box = document.querySelector(part).getBoundingClientRect();
        return [box.x, box.y, box.width, box.height].map(Math.round);
    })"""
    url = serve()
    page.goto(url)
    picture = page.evaluate(texts), page.evaluate(boxes)
    choose(page, NEW, tmp_path / "Models")
    page.get_by_role("button", name="Continue").click()
    import_models(page).get_by_role("link", name="Not now").click()
    expect(page.locator(".keywords-button")).to_be_visible()
    page.goto(url)
    expect(page.locator(".keywords-button")).to_be_visible()
    assert (page.evaluate(texts), page.evaluate(boxes)) == picture


def test_one_question_per_screen(page, serve, tmp_path):
    """AC-SET-35 (SET-35, SET-45): the choice leads straight on, "Back" to the choice."""
    page.goto(serve())
    for kind in (NEW, COLLECTION):
        expect(page.get_by_label("Library folder", exact=True)).to_have_count(0)
        choose(page, kind, tmp_path / "Models")
        expect(folder_screen(page, kind)).to_be_visible()
        assert page.evaluate("document.querySelector('dialog').matches(':modal')")
        back = folder_screen(page, kind).get_by_role("link", name="Back")
        assert back.bounding_box()["x"] - folder_screen(page, kind).bounding_box()["x"] < 40  # on the left
        shot(page, f"first-start-folder-{'new' if kind == NEW else 'collection'}")
        back.click()
        expect(welcome(page)).to_be_visible()
    assert not (tmp_path / "Models").exists()


def test_a_folder_for_the_other_choice(page, serve, tmp_path):
    """AC-SET-36 (SET-41): said below the field, before anything is saved."""
    put(tmp_path / "Models", "Hook/hook.stl")
    page.goto(serve())
    choose(page, NEW, tmp_path / "Models")
    page.keyboard.press("Tab")
    problem = page.locator(".field-error")
    expect(problem).to_contain_text(f"is not empty. If it holds your models, choose “Back” and then “{COLLECTION}”")
    shot(page, "first-start-wrong-choice")
    folder_screen(page).get_by_role("link", name="Back").click()
    with page.expect_response("**/api/validate*") as answer:
        choose(page, COLLECTION, tmp_path / "Models")
        page.keyboard.press("Tab")
    assert answer.value.json()["error"] is None
    expect(problem).to_be_empty()


@pytest.mark.parametrize("way", ["button", "Escape"])
def test_not_now_after_the_first_start(page, serve, tmp_path, way):
    """AC-SET-32 and AC-SET-42 (SET-32, SET-38, SET-42, SET-44)."""
    url = serve()
    page.goto(url)
    choose(page, NEW, tmp_path / "Models")
    page.get_by_role("button", name="Continue").click()
    expect(import_models(page)).to_be_visible()
    expect(library_guide(page)).to_be_hidden()
    expect(hint(page)).to_have_count(0)
    for name in ("Cancel", "Back"):
        expect(import_models(page).get_by_role("link", name=name)).to_have_count(0)
    assert not (tmp_path / "Models" / "3D Printing").exists()
    shot(page, "first-start-add-folder")
    if way == "button":
        import_models(page).get_by_role("link", name="Not now").click()
    else:
        page.keyboard.press("Escape")
    expect(hint(page)).to_contain_text("You can import your models here at any time.")
    expect(page.locator(".model-card .title")).to_have_text(["3DBenchy"])
    expect(library_guide(page)).to_be_visible()
    shot(page, "first-start-hint")
    add, box = page.locator("details.menu").bounding_box(), hint(page).bounding_box()
    assert box["y"] >= add["y"] + add["height"] and box["x"] <= add["x"] + add["width"] / 2 <= box["x"] + box["width"]
    if way == "button":
        hint(page).get_by_role("link", name="Close").click()
    else:
        page.keyboard.press("Escape")
        expect(library_guide(page)).to_be_visible()  # one after the other
    expect(hint(page)).to_have_count(0)
    page.reload()
    expect(page.locator(".model-card")).to_have_count(1)
    expect(hint(page)).to_have_count(0)
    page.locator("details.menu summary").click()
    page.get_by_role("link", name="Add folder").click()
    add_folder(page).get_by_role("link", name="Cancel").click()
    expect(add_folder(page)).to_have_count(0)
    expect(hint(page)).to_have_count(0)


def test_opening_add_closes_the_hint(page, serve, tmp_path):
    """SET-44; also in a narrow window."""
    page.set_viewport_size({"width": 480, "height": 700})
    page.goto(serve())
    choose(page, NEW, tmp_path / "Models")
    page.get_by_role("button", name="Continue").click()
    import_models(page).get_by_role("link", name="Not now").click()
    expect(hint(page)).to_be_in_viewport(ratio=1)
    shot(page, "first-start-hint-480")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("details.menu summary").click()
    expect(hint(page)).to_have_count(0)
    expect(page.get_by_role("link", name="Add folder")).to_be_visible()


@pytest.mark.parametrize("several", [False, True])
def test_importing_after_the_first_start(page, serve, tmp_path, several):
    """AC-SET-40 (SET-42): a single model, and a list, which has a page of its own."""
    source = tmp_path / "Downloads"
    put(source, "Hook/hook.stl", "Pot/pot.stl")
    page.goto(serve())
    choose(page, NEW, tmp_path / "Models")
    page.get_by_role("button", name="Continue").click()
    import_models(page).get_by_label("Folder or ZIP archive").fill(str(source if several else source / "Hook"))
    page.keyboard.press("Enter")
    if several:
        expect(page.get_by_role("link", name="Not now")).to_be_visible()
        page.get_by_role("button", name="Import selected folders").click()
        expect(page.get_by_role("heading", name="Import finished")).to_be_visible()
    else:
        page.get_by_role("button", name="Add folder").click()
        expect(page.locator("main h1")).to_have_text("Hook")
    assert not (tmp_path / "Models" / "3D Printing").exists()
    page.locator(".topbar").get_by_role("link", name="Overview").click()
    expect(page.locator(".model-card .title")).to_have_text(["3DBenchy", "Hook", "Pot"] if several else ["3DBenchy", "Hook"])
    expect(library_guide(page)).to_be_visible()
    expect(hint(page)).to_have_count(0)


@pytest.fixture
def collection(tmp_path):
    return put(tmp_path / "Models", "Hook/hook.stl", "Kitchen/Pot/pot.3mf", "Box/box.stl", "Box/Lid/lid.stl")


def test_adopting_after_the_first_start(page, serve, collection):
    """AC-SET-38 (SET-39)."""
    before = snapshot(collection)
    page.goto(serve())
    choose(page, COLLECTION, collection)
    page.get_by_role("button", name="Continue").click()
    question = page.get_by_role("dialog", name="Adopt the 2 models in this folder?")
    expect(question).to_be_visible()
    expect(library_guide(page)).to_be_hidden()
    shot(page, "first-start-adopt")
    assert snapshot(collection) == before
    question.get_by_role("button", name="Adopt").click()
    expect(page.locator(".model-card .title")).to_have_text(["Hook", "Pot"])
    expect(page.locator(".rescan-report")).to_contain_text("2 models were adopted")
    expect(page.locator(".sort-notice")).to_contain_text("not sure about 1 folder")
    expect(library_guide(page)).to_be_visible()


@pytest.mark.parametrize("way", ["button", "Escape"])
def test_adopting_later(page, serve, collection, way):
    """AC-SET-39 (SET-40)."""
    before = snapshot(collection)
    page.goto(serve())
    choose(page, COLLECTION, collection)
    page.get_by_role("button", name="Continue").click()
    question = page.get_by_role("dialog", name="Adopt the 2 models in this folder?")
    expect(question).to_be_visible()
    if way == "button":
        question.get_by_role("link", name="Not now").click()
    else:
        page.keyboard.press("Escape")
    expect(library_guide(page)).to_be_visible()
    expect(question).to_have_count(0)
    shot(page, "first-start-adopt-later")
    assert snapshot(collection) == before
    page.get_by_role("link", name="Adopt them ...").click()
    question.get_by_role("button", name="Adopt").click()
    expect(page.locator(".model-card")).to_have_count(2)


def test_the_hint_about_new_models(page, serve, collection):
    """AC-SET-47, AC-SET-48 (SET-47, SET-48): "Not now" keeps the filter of the overview."""
    address = serve()
    page.goto(address)
    choose(page, COLLECTION, collection)
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("dialog", name="Adopt the 2 models in this folder?").get_by_role("link", name="Not now").click()
    library_guide(page).get_by_role("button").first.click()
    expect(library_guide(page)).to_be_hidden()
    page.get_by_role("link", name="Tell it what it is").click()
    page.locator('input[name="answer"][value="one"]').check()
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("3D Butler knows what all folders are.")).to_be_visible()
    page.goto(address + "/?q=box")
    notice = page.locator(".adopt-notice")
    expect(notice).to_have_text("2 new models are not adopted yet. Adopt them ...")
    shot(page, "adopt-hint")
    before = snapshot(collection)
    question = page.get_by_role("dialog", name="Adopt 2 new models?")
    notice.get_by_role("link").click()
    expect(question.locator("li")).to_have_text(["Hook", "Kitchen/Pot"])
    size = "e => getComputedStyle(e).fontSize === getComputedStyle(e.parentElement).fontSize"
    assert question.locator("li code").first.evaluate(size)  # Q-357
    shot(page, "adopt-hint-question")
    question.get_by_role("link", name="Not now").click()
    expect(question).to_have_count(0)
    expect(page).to_have_url(re.compile(r"/\?q=box$"))
    assert snapshot(collection) == before
    notice.get_by_role("link").click()
    question.get_by_role("button", name="Adopt").click()
    expect(page.locator(".rescan-report")).to_contain_text("2 models were adopted")
    expect(notice).to_have_count(0)
    expect(page.locator(".model-card .title")).to_have_text(["Box"])  # the search stays, as after a rescan (OVR-11)
    page.locator(".rescan-report").get_by_role("link").first.click()
    expect(page.locator(".model-card .title")).to_have_text(["Hook", "Pot"])
