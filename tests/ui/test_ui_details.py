"""The details page in a real browser (specs/areas/details.md)."""

import re
from urllib.parse import urlparse

import pytest
from browser import shot
from conftest import make_group, make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e94"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e95"
LONG = "x" * 200
CLIP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e66"
GROUP = "9a1e0c6e-0000-4000-8000-000000001511"
CORE = "9a1e0c6e-0000-4000-8000-000000001512"
GEARS = "9a1e0c6e-0000-4000-8000-000000001513"
BASE = "9a1e0c6e-0000-4000-8000-000000001514"
BOX = "9a1e0c6e-0000-4000-8000-000000001515"
OTHER = "9a1e0c6e-0000-4000-8000-000000001516"
SDFL_ID = "1b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", files=("lid.FCStd", "lid.stl", "info.pdf"),
               description="Line 1\nLine 2", source_urls=["https://www.printables.com/model/1"])
    return serve(library)


@pytest.fixture
def live_rack(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=ID, creator_name="Maker Max")
    return serve(library)


@pytest.fixture
def live_hooks(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["gift", "wall"],
               description="Two hooks.\nPrint both.")
    make_model(library, "Home/Shelf/Cloud", keywords=["gift"])
    make_group(library, "Home/Shelf", id=SHELF)
    for name in ("screw.stl", "bolt.stl"):
        (library / "Home/Shelf" / name).write_bytes(b"solid x\nendsolid x\n")
    return serve(library), library


@pytest.fixture
def live_hook(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK)
    return lambda: serve(library), library


@pytest.fixture
def live_shelf(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], license="CC BY 4.0")
    make_model(library, "Home/Clip", id=CLIP, files=("Clip.stl", "notes.txt"))
    make_model(library, "Home/Shelf/Cloud", keywords=["wall"])
    make_group(library, "Home/Shelf", id=SHELF)
    (library / "Home/Shelf/screw.stl").write_bytes(b"solid x\nendsolid x\n")
    return serve(library), library


@pytest.fixture
def live_files(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=ID, files=("lid.FCStd", "lid.stl", "info.pdf", "setup.command"),
               keywords=["gift"], description="Line 1", source_urls=["https://example.org/x"], license="CC BY 4.0")
    make_model(library, "Garden Clip", files=("clip.stl",))
    broken = library / "Broken"
    broken.mkdir(parents=True)
    (broken / "3dbutler.json").write_text("{broken", encoding="utf-8")  # shows the problems box
    return serve(library), tmp_path / "config", library


@pytest.fixture
def live_gears(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Workshop/Gear Kit", id=GROUP)
    make_model(library, "Workshop/Gear Kit/Core", id=CORE, files=("a.stl", "b.stl", "c.stl"))
    make_model(library, "Workshop/Gear Kit/Gear Set", id=GEARS, files=("gear.stl",))
    make_model(library, "Workshop/Gear Kit/Base", id=BASE, files=("base.stl", "plate.stl"))
    make_model(library, "Workshop/Gear Box", id=BOX,
               files=("box.scad", "lid.scad", "box.stl", "lid.stl", "spare.stl", "notes.txt"),
               file_info={"box.scad": {"part_name": "Box"}, "box.stl": {"part_name": "Box"},
                          "lid.scad": {"part_name": "Lid"}, "lid.stl": {"part_name": "Lid"}})
    make_model(library, "Workshop/Pen Tray", id=OTHER, files=("tray.scad", "tray.stl", "readme.txt"))
    return serve(library)


def member(page, member_id):
    return page.locator(f'details.member[data-member="{member_id}"]')


def toggle(page, member_id):
    """The disclosure control of a member: its summary, outside the title link."""
    return member(page, member_id).locator("summary .member-count")


def section(page, key):
    return page.locator(f'tbody[data-section="{key}"]')


def section_toggle(page, key):
    return section(page, key).locator("button.section-toggle")


@pytest.fixture
def live_licenses(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=ID, license="CC BY-NC 4.0")
    make_model(library, "Home/Clip", id=SDFL_ID, creator_name="Ann", license="Standard Digital File License",
               source_urls=["https://makerworld.com/en/models/1"])
    return serve(library)


# --- the page (DET-01, DET-02, DET-02a, INE-21) -------------------------------------------------------------

def test_details_page_from_the_overview(page, live):
    """DET-01, DET-04, DET-10, DET-06."""
    page.goto(live)
    page.locator(".model-card").first.click()
    expect(page.get_by_role("heading", name="Lid rack", level=1)).to_be_visible()
    expect(page.locator(".group-row")).to_have_text(["CAD files · 1", "Printable files · 1", "Other files · 1"])

    description = page.locator(".description")
    assert description.inner_text() == "Line 1\nLine 2"
    assert description.evaluate("e => getComputedStyle(e).whiteSpace") in ("pre-wrap", "pre-line")

    link = page.get_by_role("link", name="https://www.printables.com/model/1")
    expect(link).to_have_attribute("target", "_blank")

    page.get_by_role("navigation", name="Location").get_by_role("link", name="Kitchen").click()
    expect(page.locator(".model-card")).to_have_count(1)


def test_more_information_on_demand(page, live_rack):
    """AC-DET-02."""
    page.goto(f"{live_rack}/models/{ID}")
    info = page.locator(".details")
    expect(info.get_by_text("Maker Max")).to_be_visible()
    for name in ("Thumbnail file", "Added", "Changed", "ID"):
        expect(info.get_by_text(name, exact=True)).to_be_hidden()
    page.get_by_text("More information").click()
    for name in ("Thumbnail file", "Added", "Changed", "ID"):
        expect(info.get_by_text(name, exact=True)).to_be_visible()
    page.reload()
    expect(info.get_by_text("Added", exact=True)).to_be_hidden()


def test_more_information_is_last(page, live_hooks):
    """AC-DET-03, AC-DET-07, INE-21: also the time of the change follows an edited field."""
    url, _ = live_hooks
    page.goto(f"{url}/groups/{SHELF}")
    more = page.locator(".more-info")
    assert more.bounding_box()["y"] > page.locator(".members .member").last.bounding_box()["y"]
    page.goto(f"{url}/models/{HOOK}")
    assert more.bounding_box()["y"] > page.locator("table.files").bounding_box()["y"]
    more.locator("summary").click()
    size = "e => parseFloat(getComputedStyle(e).fontSize)"
    files = page.locator("table.files td").first.evaluate(size)
    for part in ("summary", "dt", "dd", "code"):
        assert more.locator(part).first.evaluate(size) < files
    pens = [page.get_by_role("button", name="Rename Hook").locator("svg"),
            page.get_by_role("button", name="Edit part names").locator("svg")]
    look = "e => [getComputedStyle(e).width, getComputedStyle(e).height, getComputedStyle(e).color]"
    assert pens[0].evaluate(look) == pens[1].evaluate(look)  # FED-01
    changed = more.locator("dt", has_text="Changed").locator("+ dd")
    before = changed.inner_text()
    page.get_by_role("button", name="Edit creator of Hook").click()
    page.get_by_label("Creator", exact=True).fill("Maker Max")
    page.keyboard.press("Enter")
    expect(changed).not_to_have_text(before)
    expect(more).to_have_attribute("open", "")


def test_the_order_on_the_page(page, live_hooks):
    """INE-20, INE-21, INE-23."""
    url, _ = live_hooks
    page.goto(f"{url}/models/{HOOK}")
    pen = page.get_by_role("button", name="Rename Hook").locator("svg")
    icon = page.locator(".title-row a.icon-link svg").first
    expect(pen).to_be_visible()
    assert pen.bounding_box()["width"] == icon.bounding_box()["width"]
    assert pen.evaluate("e => getComputedStyle(e).color") == icon.evaluate("e => getComputedStyle(e).color")
    text, view = page.locator(".description").bounding_box(), page.locator(".viewer").bounding_box()
    assert text["y"] < view["y"] + view["height"] and text["x"] + text["width"] <= view["x"]
    page.get_by_text("More information").click()
    shot(page, "details")
    page.goto(f"{url}/groups/{SHELF}")
    page.locator(".members").scroll_into_view_if_needed()
    shot(page, "group")
    page.goto(url)
    shot(page, "overview")
    mark = page.locator(".model-card .group-mark")
    # as wide as its text, whatever the width of the system's font
    text, padding = mark.evaluate("""node => {
        const range = document.createRange(), style = getComputedStyle(node);
        range.selectNodeContents(node);
        return [range.getBoundingClientRect().width, parseFloat(style.paddingLeft) + parseFloat(style.paddingRight)];
    }""")
    assert abs(mark.bounding_box()["width"] - text - padding) < 1


@pytest.mark.parametrize("width", [1100, 600])
def test_long_texts_wrap(page, live_hook, width):
    """AC-DET-06: on the page of a model and of a group."""
    start, library = live_hook
    texts = {"description": f"https://example.org/{LONG}"}
    files = ("a.stl", "b.stl")
    make_model(library, "Long", title=LONG, id="long", keywords=[LONG], creator_name=LONG, license=LONG, files=files,
               file_info={"a.stl": {"part_name": LONG}}, **texts)
    make_model(library, "Shelf/Member", title=LONG, keywords=[LONG], files=files)
    make_group(library, "Shelf", id=SHELF, title=LONG, **texts)
    url = start()
    page.set_viewport_size({"width": width, "height": 800})
    for address in ("/models/long", "/models/long?group=part", f"/groups/{SHELF}"):
        page.goto(url + address)
        expect(page.locator(".title-row .field-label")).to_be_visible()  # the scripts have run
        wide = page.evaluate("""[...document.querySelectorAll("main *")].filter((n) => n.getClientRects().length
            && n.getBoundingClientRect().right > innerWidth + 1).map((n) => `${n.tagName}.${n.className}`)""")
        assert wide == [], address
        assert page.evaluate("document.documentElement.scrollWidth") <= width, address
        right = page.locator(".title-row a").last.bounding_box()
        assert right["x"] + right["width"] <= width, address
        for text in page.locator(".details .chip, .details .description, .member h3").all():
            box = text.bounding_box()
            assert text.evaluate("(n) => n.scrollWidth <= n.clientWidth + 1 || getComputedStyle(n).display === 'inline'")
            assert box["x"] + box["width"] <= width, address


@pytest.mark.parametrize("title", ["Hook", "Wall hook + Expansion", "Hook " * 30])
def test_a_title_uses_the_room_there_is(page, live_hook, title):
    """DET-17: a short title and its pen icon are on one line; a long one fills its lines up to the icons."""
    start, library = live_hook
    make_model(library, "Other", title=title.strip(), id="other")
    page.set_viewport_size({"width": 1100, "height": 800})
    page.goto(f"{start()}/models/other")
    button = page.locator(".title-row .field-label")
    height = button.bounding_box()["height"]
    if len(title) < 30:
        assert height < 45, height
    else:
        assert height > 60
    icons = page.locator(".title-row > a").first.bounding_box()
    box = button.bounding_box()
    assert 0 <= icons["x"] - box["x"] - box["width"] < 20


# --- the category and the icons at the title (TRL-07, INE-11) -----------------------------------------------

def test_the_pen_at_the_title(page, live_shelf):
    """INE-04, INE-20: always there, blue under the pointer; nothing moves."""
    url, _ = live_shelf
    page.goto(f"{url}/models/{HOOK}")
    title = page.get_by_role("button", name="Rename Hook")
    icons = page.locator(".title-row a.icon-link")
    before = icons.first.bounding_box()
    color = "e => getComputedStyle(e).color"
    muted = title.locator("svg").evaluate(color)
    title.hover()
    assert title.locator("svg").evaluate(color) != muted
    assert icons.first.bounding_box() == before
    shot(page, "title")


@pytest.mark.parametrize(("address", "title", "noun", "confirm"), [
    (f"models/{HOOK}", "Hook", "model", "Delete model and files"),
    (f"groups/{SHELF}", "Shelf", "group", "Delete group, members and files")])
def test_deleting(page, live_shelf, address, title, noun, confirm):
    """AC-DET-28."""
    url, library = live_shelf
    page.goto(f"{url}/{address}")
    trash = page.get_by_role("link", name=f"Delete {noun}")
    trash.hover()
    shot(page, f"delete-{noun}")
    expect(trash).to_have_css("color", page.evaluate("""() => {
        const probe = document.createElement("i"); probe.style.color = "var(--error)"; document.body.append(probe);
        const color = getComputedStyle(probe).color; probe.remove(); return color; }"""))
    trash.click()
    dialog = page.get_by_role("dialog", name=f"Delete {title}")
    dialog.get_by_role("link", name="Cancel").click()
    expect(dialog).to_have_count(0)
    expect(page).to_have_url(f"{url}/{address}")
    assert (library / "Home" / title).is_dir()
    trash.click()
    dialog.get_by_role("button", name=confirm).click()
    expect(page.get_by_role("status")).to_contain_text(title)
    assert not (library / "Home" / title).exists()


# --- the files (DET-04, DET-11, SUB-02) ---------------------------------------------------------------------

def test_single_file_list(page, live_files):
    """AC-DET-08, AC-DET-10 (DET-04, DET-11)."""
    url, _, _ = live_files
    page.goto(f"{url}/models/{ID}")
    expect(page.locator("table.files")).to_have_count(1)
    expect(page.locator(".group-row")).to_have_text(["CAD files · 1", "Printable files · 1", "Other files · 2"])
    header = page.locator(".files-header")
    expect(header.get_by_role("button", name="Add files")).to_be_visible()
    expect(header.get_by_role("button", name="Show folder in file manager")).to_be_visible()


# --- collapsing (COL-01, COL-05, COL-06) --------------------------------------------------------------------

def test_collapse_one_member(page, live_gears):
    """AC-DET-11 (COL-01): only that member's table is hidden; its title and count stay."""
    page.goto(f"{live_gears}/groups/{GROUP}")
    toggle(page, CORE).click()
    core = member(page, CORE)
    expect(core.locator("table")).to_be_hidden()
    expect(core.locator("summary")).to_contain_text("Core")
    expect(core.locator("summary")).to_contain_text("3 files")
    expect(member(page, GEARS).locator("table")).to_be_visible()


def test_title_opens_the_member_and_the_control_expands(page, live_gears):
    """AC-DET-11 (COL-01): the title is a link; the control expands; the keyboard works too."""
    page.goto(f"{live_gears}/groups/{GROUP}")
    toggle(page, CORE).click()
    toggle(page, CORE).click()
    expect(member(page, CORE).locator("table")).to_be_visible()
    member(page, CORE).locator("summary").focus()
    page.keyboard.press("Enter")
    expect(member(page, CORE).locator("table")).to_be_hidden()
    member(page, CORE).get_by_role("link", name="Core").click()
    expect(page).to_have_url(f"{live_gears}/models/{CORE}")


def test_first_visit_all_expanded(page, live_gears):
    """AC-DET-12 (COL-05)."""
    page.goto(f"{live_gears}/groups/{GROUP}")
    for member_id in (CORE, GEARS, BASE):
        expect(member(page, member_id).locator("table")).to_be_visible()


def test_state_survives_a_preview_click(page, live_gears):
    """AC-DET-12 (COL-05): previewing a file reloads the page; "Core" stays collapsed."""
    page.goto(f"{live_gears}/groups/{GROUP}")
    toggle(page, CORE).click()
    member(page, GEARS).get_by_role("link", name="Preview gear.stl").click()
    expect(page).to_have_url(re.compile(r"\?preview=.*gear\.stl$"))
    expect(member(page, CORE).locator("table")).to_be_hidden()
    expect(member(page, GEARS).locator("table")).to_be_visible()


def test_state_survives_leaving_and_coming_back(page, live_gears):
    """AC-DET-12 (COL-05)."""
    page.goto(f"{live_gears}/groups/{GROUP}")
    toggle(page, CORE).click()
    toggle(page, GEARS).click()
    page.goto(f"{live_gears}/")
    page.goto(f"{live_gears}/groups/{GROUP}")
    expect(member(page, CORE).locator("table")).to_be_hidden()
    expect(member(page, GEARS).locator("table")).to_be_hidden()
    expect(member(page, BASE).locator("table")).to_be_visible()


def test_state_survives_leaving_right_after_the_click(page, live_gears):
    """COL-05: the browser reports a collapsed member a moment later, perhaps only after the page was left."""
    page.goto(f"{live_gears}/groups/{GROUP}")
    stored = page.evaluate("""(id) => {
        document.querySelector(`details.member[data-member="${id}"] summary`).click();
        window.dispatchEvent(new Event("pagehide"));
        return JSON.stringify(localStorage);
    }""", GEARS)
    assert GEARS in stored


def test_leaving_without_a_change_stores_nothing(page, live_gears):
    """COL-05: a page that was open for long does not overwrite what another one stored meanwhile."""
    page.goto(f"{live_gears}/groups/{GROUP}")
    toggle(page, CORE).click()
    page.wait_for_function("localStorage.length > 0")
    stored = page.evaluate("""() => {
        localStorage.clear();
        window.dispatchEvent(new Event("pagehide"));
        return localStorage.length;
    }""")
    assert stored == 0


def test_collapse_a_file_section(page, live_gears):
    """AC-DET-11 (COL-01): "Other" collapses to its heading row and expands again."""
    page.goto(f"{live_gears}/models/{BOX}")
    button = section_toggle(page, "other")
    expect(button).to_have_attribute("aria-expanded", "true")
    expect(button).to_have_text("Other files · 1")
    button.click()
    expect(button).to_have_attribute("aria-expanded", "false")
    expect(page.get_by_role("cell", name="notes.txt", exact=True)).to_be_hidden()
    expect(section(page, "other").locator(".group-row")).to_have_text("Other files · 1")
    expect(page.get_by_role("cell", name="box.scad", exact=True)).to_be_visible()
    expect(page.get_by_role("cell", name="box.stl", exact=True)).to_be_visible()
    button.press("Enter")
    expect(page.get_by_role("cell", name="notes.txt", exact=True)).to_be_visible()


def test_file_sections_remembered_per_model(page, live_gears):
    """AC-DET-12 (COL-05)."""
    page.goto(f"{live_gears}/models/{BOX}")
    section_toggle(page, "other").click()
    page.goto(f"{live_gears}/")
    page.goto(f"{live_gears}/models/{BOX}")
    expect(page.get_by_role("cell", name="notes.txt", exact=True)).to_be_hidden()
    page.goto(f"{live_gears}/models/{OTHER}")
    for key in ("cad", "printable", "other"):
        expect(section_toggle(page, key)).to_have_attribute("aria-expanded", "true")
    expect(page.get_by_role("cell", name="readme.txt", exact=True)).to_be_visible()


def test_file_sections_remembered_per_grouping(page, live_gears):
    """AC-DET-12 (COL-05): a part section and the type sections are remembered apart."""
    page.goto(f"{live_gears}/models/{BOX}?group=part")
    section_toggle(page, "Lid").click()
    expect(page.get_by_role("cell", name="lid.stl", exact=True)).to_be_hidden()
    page.get_by_role("link", name="Type", exact=True).click()
    expect(page.get_by_role("cell", name="lid.stl", exact=True)).to_be_visible()
    for key in ("cad", "printable", "other"):
        expect(section_toggle(page, key)).to_have_attribute("aria-expanded", "true")
    page.get_by_role("link", name="Part", exact=True).click()
    expect(section_toggle(page, "Lid")).to_have_attribute("aria-expanded", "false")
    expect(page.get_by_role("cell", name="lid.stl", exact=True)).to_be_hidden()
    expect(page.get_by_role("cell", name="box.stl", exact=True)).to_be_visible()


def test_without_javascript(browser, live_gears):
    """AC-DET-13 (COL-06): file sections expanded without a control; members still collapse."""
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    try:
        page.goto(f"{live_gears}/models/{BOX}")
        expect(page.locator("button.section-toggle")).to_have_count(0)
        for name in ("box.scad", "lid.stl", "notes.txt"):
            expect(page.get_by_role("cell", name=name, exact=True)).to_be_visible()
        page.goto(f"{live_gears}/groups/{GROUP}")
        toggle(page, CORE).click()
        expect(member(page, CORE).locator("table")).to_be_hidden()
    finally:
        context.close()


# --- licenses (LCS-01, LCS-14) ------------------------------------------------------------------------------

def test_license_link_without_requests(page, live_licenses):
    """AC-DET-29: the details page and the license field with a recognised license make no request outside the machine."""
    hosts = set()
    page.on("request", lambda request: hosts.add(urlparse(request.url).hostname))
    page.goto(f"{live_licenses}/models/{ID}")
    expect(page.get_by_role("link", name="CC BY-NC 4.0")).to_have_attribute(
        "href", "https://creativecommons.org/licenses/by-nc/4.0/")
    # AC-DET-31: the bundled button is loaded and drawn
    button = page.locator("img.license-button")
    expect(button).to_be_visible()
    assert button.evaluate("img => img.complete && img.naturalWidth > 0")
    # AC-DET-32: right of the Creator and License values; the License row is no taller than the Creator row
    creator = page.locator("dt", has_text="Creator").bounding_box()
    license_label = page.locator("dt", has_text="License").bounding_box()
    box = button.bounding_box()
    license_value = page.get_by_role("link", name="CC BY-NC 4.0").bounding_box()
    assert abs(license_label["height"] - creator["height"]) < 1
    assert box["x"] > license_value["x"] + license_value["width"]
    values = page.locator("dd.beside-badge")
    right = max(values.nth(i).evaluate("dd => { const r = document.createRange(); r.selectNodeContents(dd);"
                                       " return r.getBoundingClientRect().right; }") for i in range(2))
    assert box["x"] - right < 30  # directly after the longer value (column gap 1.5rem)
    assert box["y"] < license_label["y"] and box["y"] + box["height"] > license_label["y"]  # spans both rows
    page.get_by_role("button", name="Edit license of").click()
    page.locator(".field-panel input").fill("CC BY")
    assert hosts == {"127.0.0.1"}


def test_note_below_the_button(page, live_licenses):
    """AC-DET-32 (LCS-14): the note runs below the button and does not push it to the right."""
    page.goto(f"{live_licenses}/models/{SDFL_ID}")
    button = page.locator("img.license-button").bounding_box()
    name = page.locator("dd.beside-badge", has_text="Standard Digital File License").evaluate(
        "dd => { const r = document.createRange(); r.selectNodeContents(dd); return r.getBoundingClientRect().right; }")
    note = page.get_by_text("Terms set by the foundry").bounding_box()
    assert 0 < button["x"] - name < 30
    assert note["y"] >= button["y"] + button["height"]
