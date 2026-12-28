"""Keywords in a real browser (specs/areas/keywords.md)."""

import json
import re

import pytest
from browser import card, shot
from conftest import make_group, make_model
from playwright.sync_api import expect

from threedbutler.sidecar import read_sidecar

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
RACK = "9a1e0c6e-0000-4000-8000-000000002111"
STAND = "9a1e0c6e-0000-4000-8000-000000002112"
GROUP = "9a1e0c6e-0000-4000-8000-000000002113"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e94"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e95"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e56"
LOOSE = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e57"
DEEP = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e58"
LONG = [f"{name} with a rather long name" for name in ("Household", "Kitchen", "Drawers", "Dividers", "Cutlery", "Forks")]


@pytest.fixture
def live_rack(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=ID, keywords=["gift", "old"])
    make_model(library, "Home/Desk organizer", keywords=["desk"])
    return serve(library), library


def keywords_of(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))["keywords"]


@pytest.fixture
def live_cards(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=RACK, keywords=["gift"])
    make_model(library, "Home/Battery stand", id=STAND)
    for i in range(24):  # enough cards to scroll
        make_model(library, f"Home/Spare {i:02}", keywords=["kitchen"] if i == 0 else [])
    make_group(library, "Workshop/Tools/Gear Kit", id=GROUP)
    make_model(library, "Workshop/Tools/Gear Kit/Core", keywords=["gears"])
    return serve(library), library


def keywords_button(page, title):
    return page.get_by_role("button", name=f"Edit keywords of {title}")


def panel(page, title):
    return page.get_by_role("dialog", name=f"Keywords of {title}")


def change_by_hand(library, keywords):
    sidecar = library / "Home" / "Lid rack" / "3dbutler.json"
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    data["keywords"] = keywords
    sidecar.write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def live_own_files(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["gift", "wall"],
               description="Two hooks.\nPrint both.")
    make_model(library, "Home/Shelf/Cloud", keywords=["gift"])
    make_group(library, "Home/Shelf", id=SHELF)
    for name in ("screw.stl", "bolt.stl"):
        (library / "Home/Shelf" / name).write_bytes(b"solid x\nendsolid x\n")
    return serve(library), library


@pytest.fixture
def live_trail(tmp_path, serve):
    library = tmp_path / "library"
    make_group(library, "Home/Slatwall/Shelf", id=SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD, keywords=["wall"])
    make_model(library, "Home/Slatwall/Hook", id=HOOK, keywords=["wall", "metal"], files=("a.stl", "b.stl"))
    make_model(library, "Loose", id=LOOSE)
    make_model(library, "/".join([*LONG, "Fork tray"]), id=DEEP)
    return serve(library), library


@pytest.fixture
def live_adopted(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Shelf", id=ID)
    return serve(library), library


# --- in place (KEY-04, KWO-01, KWO-02, KWO-09) --------------------------------------------------------------

def test_keyword_chips(page, live_rack):
    """KEY-04: remove a chip, add with Enter, several separated by commas."""
    url, library = live_rack
    page.goto(f"{url}/models/{ID}")
    page.get_by_role("button", name="Edit keywords of Lid rack").click()
    panel = page.locator(".keyword-panel")
    expect(panel.get_by_text("Home")).to_have_count(0)  # TRL-12
    panel.get_by_role("button", name="Remove old").click()
    expect(panel.locator(".chip-remove")).to_have_count(1)
    field = panel.get_by_role("combobox")
    field.fill("DESK")
    field.press("Enter")
    expect(panel.locator(".chip-remove")).to_have_count(2)
    field.fill("lamp, shelf")
    field.press("Enter")
    expect(panel.locator(".chip-remove")).to_have_count(4)
    assert keywords_of(library / "Home" / "Kitchen" / "Lid rack") == ["gift", "desk", "lamp", "shelf"]


def test_add_keeps_filter_and_scroll(page, live_cards):
    """AC-KEY-05 (KWO-01, KWO-02, INE-07)."""
    url, library = live_cards
    page.set_viewport_size({"width": 1000, "height": 600})
    page.goto(f"{url}/?cat=Home")
    page.mouse.wheel(0, 200)
    page.wait_for_function("window.scrollY > 0")
    before = page.evaluate("window.scrollY")
    keywords_button(page, "Lid rack").click()
    box = panel(page, "Lid rack")
    expect(box).to_be_visible()
    box.get_by_role("combobox", name="Add keywords").fill("kitchen")
    page.keyboard.press("Enter")
    expect(box.locator(".chip")).to_have_text(["gift", "kitchen"])
    expect(card(page, "Lid rack").locator(".keywords-button .chip")).to_have_text(["gift", "kitchen"])
    assert read_sidecar(library / "Home" / "Lid rack").keywords == ["gift", "kitchen"]
    expect(page).to_have_url(f"{url}/?cat=Home")
    assert page.evaluate("window.scrollY") == before


def test_remove_a_keyword(page, live_cards):
    """AC-KEY-05."""
    url, library = live_cards
    page.goto(url)
    keywords_button(page, "Lid rack").click()
    panel(page, "Lid rack").get_by_role("button", name="Remove gift").click()
    expect(panel(page, "Lid rack").locator(".chip")).to_have_count(0)
    expect(card(page, "Lid rack").locator(".keywords-button .chip")).to_have_count(0)
    assert read_sidecar(library / "Home" / "Lid rack").keywords == []


def test_keyboard(page, live_cards):
    """AC-EDT-02 (INE-31, INE-05)."""
    url, _ = live_cards
    page.goto(url)
    button = keywords_button(page, "Lid rack")
    button.focus()
    page.keyboard.press("Enter")
    expect(panel(page, "Lid rack").get_by_role("combobox", name="Add keywords")).to_be_focused()
    expect(button).to_have_attribute("aria-expanded", "true")
    page.keyboard.press("Escape")
    expect(panel(page, "Lid rack")).to_have_count(0)
    expect(button).to_be_focused()


def test_change_elsewhere(page, live_cards):
    """AC-KEY-07 (KWO-02, MOD-09)."""
    url, library = live_cards
    page.goto(url)
    change_by_hand(library, ["by hand"])
    keywords_button(page, "Lid rack").click()
    box = panel(page, "Lid rack")
    expect(box.get_by_role("status")).to_contain_text("changed elsewhere")
    expect(box.locator(".chip")).to_have_text(["by hand"])
    change_by_hand(library, ["again by hand"])
    box.get_by_role("combobox", name="Add keywords").fill("new")
    page.keyboard.press("Enter")
    expect(box.get_by_role("status")).to_contain_text("Nothing was saved")
    expect(box.locator(".chip")).to_have_text(["again by hand"])
    assert read_sidecar(library / "Home" / "Lid rack").keywords == ["again by hand"]


def test_add_hint_on_hover_only(page, live_cards):
    """AC-EDT-01 (KWO-01, Q-252): a card without keywords shows "Add keywords" only under the pointer."""
    url, _ = live_cards
    page.goto(url)
    hint = card(page, "Battery stand").locator(".add-hint")
    expect(hint).to_be_hidden()
    card(page, "Battery stand").hover()
    expect(hint).to_be_visible()
    hint.click()
    expect(panel(page, "Battery stand")).to_be_visible()


def test_comma_and_suggestions(page, live_cards):
    """KWO-01 with KEY-04: a comma ends a keyword; the input offers the library's keywords."""
    url, library = live_cards
    page.goto(url)
    keywords_button(page, "Battery stand").click()
    field = panel(page, "Battery stand").get_by_role("combobox", name="Add keywords")
    expect(field).to_have_attribute("list", "keyword-suggestions")
    field.press_sequentially("KITCHEN,")
    expect(panel(page, "Battery stand").locator(".chip")).to_have_text(["kitchen"])  # the library's spelling
    expect(field).to_have_value("")
    assert read_sidecar(library / "Home" / "Battery stand").keywords == ["kitchen"]


def test_list_view_and_groups(page, live_cards):
    """KWO-01 in the list view; KWO-09: a group card offers no panel."""
    url, _ = live_cards
    page.goto(f"{url}/?view=list")
    keywords_button(page, "Lid rack").click()
    expect(panel(page, "Lid rack")).to_be_visible()
    page.goto(f"{url}/?view=grid")  # the list view is remembered (OVR-07)
    expect(keywords_button(page, "Gear Kit")).to_have_count(0)
    expect(card(page, "Gear Kit").locator(".chip")).to_have_text(["gears"])


def test_group_keywords_react_in_red(page, live_cards):
    """KWO-09, AC-KEY-10: light red on hover, with the tooltip; a click opens nothing."""
    url, _ = live_cards
    page.goto(f"{url}/?view=grid")
    keywords = card(page, "Gear Kit").locator(".group-keywords")
    pointer = "e => getComputedStyle(e).cursor"
    assert "pen-off.png" in keywords.evaluate(pointer)
    page.evaluate("document.documentElement.setAttribute('data-system-cursor', '')")  # INE-15
    assert keywords.evaluate(pointer) == "not-allowed"
    page.evaluate("document.documentElement.removeAttribute('data-system-cursor')")
    expect(keywords).to_have_attribute("title", "Keywords of a group come from its members; edit them on the members' pages.")
    before = keywords.evaluate("e => getComputedStyle(e).backgroundColor")
    keywords.hover()
    page.wait_for_timeout(100)
    after = keywords.evaluate("e => getComputedStyle(e).backgroundColor")
    error_bg = page.evaluate("""() => { const p = document.createElement("p"); p.style.background = "var(--error-bg)";
        document.body.append(p); const c = getComputedStyle(p).backgroundColor; p.remove(); return c; }""")
    assert before != after and after == error_bg
    keywords.click()
    expect(page.locator(".keyword-panel")).to_have_count(0)


def test_after_live_search(page, live_cards):
    """KWO-01: the results the live search puts in place get the buttons too."""
    url, _ = live_cards
    page.goto(url)
    page.get_by_role("searchbox").press_sequentially("lid")
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    keywords_button(page, "Lid rack").click()
    expect(panel(page, "Lid rack")).to_be_visible()


def test_keywords_without_javascript(browser, live_cards):
    """INE-13: plain keywords, no button and no hint."""
    url, _ = live_cards
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    try:
        page.goto(url)
        expect(page.locator(".keywords-button")).to_have_count(0)
        expect(card(page, "Lid rack").locator(".chip")).to_have_text(["gift"])
    finally:
        context.close()


def test_typed_text_is_kept_by_a_click_elsewhere(page, live_cards):
    """AC-KEY-04, KEY-04: text left in the field when the panel closes is added."""
    url, library = live_cards
    page.goto(url)
    keywords_button(page, "Battery stand").click()
    panel(page, "Battery stand").get_by_role("combobox", name="Add keywords").fill("pantry")
    page.get_by_role("heading", name="Categories").click()
    expect(card(page, "Battery stand").locator(".keywords-button .chip")).to_have_text(["pantry"])
    assert read_sidecar(library / "Home" / "Battery stand").keywords == ["pantry"]


def test_esc_discards_typed_text(page, live_cards):
    """AC-KEY-04, KEY-04 (Q-423): only the text that was not added yet."""
    url, library = live_cards
    page.goto(url)
    keywords_button(page, "Battery stand").click()
    field = panel(page, "Battery stand").get_by_role("combobox", name="Add keywords")
    field.fill("shelf")
    field.press("Enter")
    expect(panel(page, "Battery stand").locator(".chip")).to_have_count(1)
    field.fill("pantry")
    field.press("Escape")
    expect(panel(page, "Battery stand")).to_have_count(0)
    page.reload()
    expect(card(page, "Battery stand").locator(".keywords-button .chip")).to_have_text(["shelf"])
    assert read_sidecar(library / "Home" / "Battery stand").keywords == ["shelf"]


def test_keywords_on_the_details_page(page, live_cards):
    """AC-KEY-06, AC-EDT-01 (INE-12): one-click editing on the details page; the category stays outside the button."""
    url, library = live_cards
    page.goto(f"{url}/models/{RACK}")
    expect(page.locator(".model-keywords .category-path")).to_have_text("Home")
    button = keywords_button(page, "Lid rack")
    expect(button.locator(".chip")).to_have_text(["gift"])
    button.click()
    panel(page, "Lid rack").get_by_role("combobox", name="Add keywords").fill("kitchen")
    page.keyboard.press("Enter")
    expect(button.locator(".chip")).to_have_text(["gift", "kitchen"])
    expect(page).to_have_url(f"{url}/models/{RACK}")
    assert read_sidecar(library / "Home" / "Lid rack").keywords == ["gift", "kitchen"]


def test_details_page_add_hint(page, live_cards):
    """AC-KEY-06, AC-EDT-01 (INE-12): "Add keywords" only while the pointer is over the page's top block."""
    url, _ = live_cards
    page.goto(f"{url}/models/{STAND}")
    page.mouse.move(5, 5)  # on the top bar, outside the block
    hint = page.locator(".model-keywords .add-hint")
    expect(hint).to_be_hidden()
    page.locator(".details-main h1").hover()
    expect(hint).to_be_visible()
    hint.click()
    expect(panel(page, "Battery stand")).to_be_visible()


# --- the Keywords page (KEY-06, KEY-07, KEY-10, INE-25, INE-30) ---------------------------------------------

def test_rename_on_keywords_page(page, live_rack):
    """KEY-06."""
    url, library = live_rack
    page.goto(url)
    page.get_by_role("link", name="All keywords").click()
    page.get_by_role("button", name="Rename gift").click()
    page.get_by_role("dialog", name="Rename gift").get_by_label("New name").fill("present")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_role("status")).to_contain_text("1 model")
    assert keywords_of(library / "Home" / "Kitchen" / "Lid rack") == ["present", "old"]


def test_renaming_a_keyword(page, live_own_files):
    """AC-KEY-12, INE-25."""
    url, library = live_own_files
    page.goto(f"{url}/keywords")
    chip = page.get_by_role("button", name="Rename gift")
    panel = page.get_by_role("dialog", name="Rename gift")
    chip.click()
    field = panel.get_by_label("New name")
    expect(field).to_be_focused()
    shot(page, "keywords")
    page.keyboard.press("Escape")
    expect(panel).to_be_hidden()
    expect(chip).to_be_focused()
    page.get_by_role("button", name="Rename wall").click()
    chip.click()  # nothing typed: the other one opens
    expect(page.get_by_role("dialog", name="Rename wall")).to_be_hidden()
    field.fill("present")
    page.get_by_role("heading", name="Keywords").click()
    expect(panel.get_by_role("status")).to_have_text("Save or cancel your changes first.")
    field.press("ControlOrMeta+Enter")
    expect(page.locator(".notice")).to_contain_text("2 models")
    record = json.loads((library / "Home/Hook/3dbutler.json").read_text(encoding="utf-8"))
    assert record["keywords"] == ["present", "wall"]
    page.get_by_role("row").filter(has_text="present").get_by_role("link", name="2 models").click()
    expect(page).to_have_url(f"{url}/?kw=present")


def test_pen_on_the_keywords_page(page, live_own_files):
    """INE-30."""
    url, _ = live_own_files
    page.goto(f"{url}/keywords")
    row = page.get_by_role("row").filter(has_text="gift")
    pen = row.locator(".keyword-name button svg").first
    page.get_by_role("heading", name="Keywords").hover()
    expect(pen).to_be_hidden()
    row.get_by_role("link").hover()
    expect(pen).to_be_visible()
    shot(page, "keyword-pen")
    table, area = page.locator(".keyword-table").bounding_box(), page.locator(".keywords-page").bounding_box()
    assert table["width"] < area["width"] * 0.7


def test_the_keywords_page_has_icons(page, live_trail):
    """KEY-10: a trash icon."""
    url, _ = live_trail
    page.goto(f"{url}/keywords")
    remove = page.get_by_role("button", name="Remove metal from all models")
    expect(remove).to_have_attribute("title", "Remove metal from all models")


def test_remove_label_from_all_models(page, live_adopted):
    """AC-KEY-14: cancelling changes nothing; confirming removes the keyword everywhere."""
    url, library = live_adopted
    models = [make_model(library, f"Home/M{i}", keywords=["auto-adopted"]) for i in range(3)]
    page.goto(f"{url}/")
    page.get_by_role("button", name="Rescan library").click()
    page.goto(f"{url}/keywords")
    row = page.get_by_role("row", name="auto-adopted")
    row.get_by_role("button", name=re.compile("^Remove .* from all models$")).click()
    box = page.get_by_role("dialog")
    expect(box).to_contain_text("from 3 models")
    box.get_by_role("button", name="Cancel").click()
    assert all("auto-adopted" in (m / "3dbutler.json").read_text(encoding="utf-8") for m in models)
    row.get_by_role("button", name=re.compile("^Remove .* from all models$")).click()
    page.get_by_role("dialog").get_by_role("button", name="Remove").click()
    expect(page.get_by_role("status")).to_contain_text("from 3 models")
    assert not any("auto-adopted" in (m / "3dbutler.json").read_text(encoding="utf-8") for m in models)
