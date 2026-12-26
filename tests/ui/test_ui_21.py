"""Step 21 in a real browser: keywords from the overview (SPEC-051 KWO-01 to KWO-06; AC-1 to AC-5)."""

import json
import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
RACK = "9a1e0c6e-0000-4000-8000-000000002111"
STAND = "9a1e0c6e-0000-4000-8000-000000002112"
GROUP = "9a1e0c6e-0000-4000-8000-000000002113"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Lid rack", id=RACK, keywords=["gift"])
    make_model(library, "Home/Battery stand", id=STAND)
    for i in range(24):  # enough cards to scroll
        make_model(library, f"Home/Spare {i:02}", keywords=["kitchen"] if i == 0 else [])
    group = library / "Workshop" / "Tools" / "Gear Kit"
    group.mkdir(parents=True)
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Gear Kit", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    make_model(library, "Workshop/Tools/Gear Kit/Core", keywords=["gears"])
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    app = create_app(config, cache_dir=tmp_path / "cache")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library
    server.should_exit = True
    thread.join(timeout=5)


def card(page, title):
    return page.locator("article.model-card", has=page.locator(".title", has_text=title))


def keywords_button(page, title):
    return page.get_by_role("button", name=f"Edit keywords of {title}")


def panel(page, title):
    return page.get_by_role("dialog", name=f"Keywords of {title}")


def test_add_keeps_filter_and_scroll(page, live):
    """AC-1 (KWO-01, KWO-02, KWO-05)."""
    url, library = live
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
    expect(box.locator(".chip")).to_have_text(["gift×", "kitchen×"])
    expect(card(page, "Lid rack").locator(".keywords-button .chip")).to_have_text(["gift", "kitchen"])
    assert read_sidecar(library / "Home" / "Lid rack").keywords == ["gift", "kitchen"]
    expect(page).to_have_url(f"{url}/?cat=Home")
    assert page.evaluate("window.scrollY") == before


def test_remove(page, live):
    """AC-2."""
    url, library = live
    page.goto(url)
    keywords_button(page, "Lid rack").click()
    panel(page, "Lid rack").get_by_role("button", name="Remove gift").click()
    expect(panel(page, "Lid rack").locator(".chip")).to_have_count(0)
    expect(card(page, "Lid rack").locator(".keywords-button .chip")).to_have_count(0)
    assert read_sidecar(library / "Home" / "Lid rack").keywords == []


def test_keyboard(page, live):
    """AC-3 (KWO-03)."""
    url, _ = live
    page.goto(url)
    button = keywords_button(page, "Lid rack")
    button.focus()
    page.keyboard.press("Enter")
    expect(panel(page, "Lid rack").get_by_role("combobox", name="Add keywords")).to_be_focused()
    expect(button).to_have_attribute("aria-expanded", "true")
    page.keyboard.press("Escape")
    expect(panel(page, "Lid rack")).to_have_count(0)
    expect(button).to_be_focused()


def change_by_hand(library, keywords):
    sidecar = library / "Home" / "Lid rack" / "3dbutler.json"
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    data["keywords"] = keywords
    sidecar.write_text(json.dumps(data), encoding="utf-8")


def test_change_elsewhere(page, live):
    """AC-4 (KWO-02, MOD-09)."""
    url, library = live
    page.goto(url)
    change_by_hand(library, ["by hand"])
    keywords_button(page, "Lid rack").click()
    box = panel(page, "Lid rack")
    expect(box.get_by_role("status")).to_contain_text("changed elsewhere")
    expect(box.locator(".chip")).to_have_text(["by hand×"])
    change_by_hand(library, ["again by hand"])
    box.get_by_role("combobox", name="Add keywords").fill("new")
    page.keyboard.press("Enter")
    expect(box.get_by_role("status")).to_contain_text("Nothing was saved")
    expect(box.locator(".chip")).to_have_text(["again by hand×"])
    assert read_sidecar(library / "Home" / "Lid rack").keywords == ["again by hand"]


def test_add_hint_on_hover_only(page, live):
    """AC-5 (KWO-01, Q-252): a card without keywords shows "Add keywords" only under the pointer."""
    url, _ = live
    page.goto(url)
    hint = card(page, "Battery stand").locator(".add-hint")
    expect(hint).to_be_hidden()
    card(page, "Battery stand").hover()
    expect(hint).to_be_visible()
    hint.click()
    expect(panel(page, "Battery stand")).to_be_visible()


def test_comma_and_suggestions(page, live):
    """KWO-01 with KEY-04: a comma ends a keyword; the input offers the library's keywords."""
    url, library = live
    page.goto(url)
    keywords_button(page, "Battery stand").click()
    field = panel(page, "Battery stand").get_by_role("combobox", name="Add keywords")
    expect(field).to_have_attribute("list", "keyword-suggestions")
    field.press_sequentially("KITCHEN,")
    expect(panel(page, "Battery stand").locator(".chip")).to_have_text(["kitchen×"])  # the library's spelling
    expect(field).to_have_value("")
    assert read_sidecar(library / "Home" / "Battery stand").keywords == ["kitchen"]


def test_list_view_and_groups(page, live):
    """KWO-01 in the list view; KWO-04: a group card offers no panel."""
    url, _ = live
    page.goto(f"{url}/?view=list")
    keywords_button(page, "Lid rack").click()
    expect(panel(page, "Lid rack")).to_be_visible()
    page.goto(f"{url}/?view=grid")  # the list view is remembered (OVR-07)
    expect(keywords_button(page, "Gear Kit")).to_have_count(0)
    expect(card(page, "Gear Kit").locator(".chip")).to_have_text(["gears"])


def test_group_keywords_react_in_red(page, live):
    """KWO-09, AC-7: light red on hover, with the tooltip; a click opens nothing."""
    url, _ = live
    page.goto(f"{url}/?view=grid")
    keywords = card(page, "Gear Kit").locator(".group-keywords")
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


def test_after_live_search(page, live):
    """KWO-01: the results the live search puts in place get the buttons too."""
    url, _ = live
    page.goto(url)
    page.get_by_role("searchbox").press_sequentially("lid")
    page.wait_for_function("document.querySelectorAll('.model-card').length === 1")
    keywords_button(page, "Lid rack").click()
    expect(panel(page, "Lid rack")).to_be_visible()


def test_without_javascript(browser, live):
    """KWO-06: plain keywords, no button and no hint."""
    url, _ = live
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    try:
        page.goto(url)
        expect(page.locator(".keywords-button")).to_have_count(0)
        expect(card(page, "Lid rack").locator(".chip")).to_have_text(["gift"])
    finally:
        context.close()


def test_typed_text_is_kept_by_a_click_elsewhere(page, live):
    """AC-KEY-04, KEY-04: text left in the field when the panel closes is added."""
    url, library = live
    page.goto(url)
    keywords_button(page, "Battery stand").click()
    panel(page, "Battery stand").get_by_role("combobox", name="Add keywords").fill("pantry")
    page.get_by_role("heading", name="Categories").click()
    expect(card(page, "Battery stand").locator(".keywords-button .chip")).to_have_text(["pantry"])
    assert read_sidecar(library / "Home" / "Battery stand").keywords == ["pantry"]


def test_esc_discards_typed_text(page, live):
    """AC-KEY-04, KEY-04 (Q-423): only the text that was not added yet."""
    url, library = live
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



def test_details_page(page, live):
    """AC-6 (KWO-08): one-click editing on the details page; the category stays outside the button."""
    url, library = live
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


def test_details_page_add_hint(page, live):
    """AC-6 (KWO-08): "Add keywords" only while the pointer is over the page's top block."""
    url, _ = live
    page.goto(f"{url}/models/{STAND}")
    page.mouse.move(5, 5)  # on the top bar, outside the block
    hint = page.locator(".model-keywords .add-hint")
    expect(hint).to_be_hidden()
    page.locator(".details-main h1").hover()
    expect(hint).to_be_visible()
    hint.click()
    expect(panel(page, "Battery stand")).to_be_visible()
