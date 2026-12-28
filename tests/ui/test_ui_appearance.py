"""Light and dark in a real browser (specs/areas/guidance.md, APR-01 to APR-04)."""

import pytest
from browser import every_dialog
from conftest import make_group, make_model, put
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
SHELF = "9a1e0c6e-0000-4000-8000-000000000a01"
# Collects text whose contrast against its effective background is below 4.5:1 (WCAG AA).
CONTRAST_CHECK = """
() => {
  const parse = (c) => { const m = c.match(/[\\d.]+/g).map(Number); return [m[0], m[1], m[2], m.length > 3 ? m[3] : 1]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
                               return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const blend = (top, bottom) => { const a = top[3]; return [0, 1, 2].map((i) => top[i] * a + bottom[i] * (1 - a)).concat(1); };
  const background = (el) => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const c = parse(getComputedStyle(e).backgroundColor);
      if (c[3] > 0) { layers.push(c); if (c[3] >= 1) break; }
    }
    let result = [255, 255, 255, 1];
    if (layers.length && layers[layers.length - 1][3] >= 1) result = layers.pop();
    while (layers.length) result = blend(layers.pop(), result);
    return result;
  };
  const failures = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const el = node.parentElement;
    if (!node.textContent.trim() || !el || el.closest("option, script, style, .visually-hidden")) continue;
    const style = getComputedStyle(el);
    if (style.visibility === "hidden" || style.display === "none" || !el.getClientRects().length) continue;
    const bg = background(el);
    const fg = blend(parse(style.color), bg);
    const [a, b] = [lum(fg), lum(bg)].sort((x, y) => y - x);
    const ratio = (a + 0.05) / (b + 0.05);
    if (ratio < 4.5) failures.push(`${node.textContent.trim().slice(0, 30)} (${ratio.toFixed(2)})`);
  }
  return failures;
}
"""
PAGES = ["/", "/?view=list", f"/models/{ID}", f"/models/{ID}/edit", f"/models/{ID}/group", "/keywords", "/categories", "/settings", "/models/new",
         "/models/import-folder", "/models/unknown", "/?cat=Home"]


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid rack", id=ID, files=("lid.FCStd", "lid.stl", "info.pdf", "setup.command"),
               keywords=["gift"], description="Line 1", source_urls=["https://example.org/x"], license="CC BY 4.0")
    make_model(library, "Garden Clip", files=("clip.stl",))
    broken = library / "Broken"
    broken.mkdir(parents=True)
    (broken / "3dbutler.json").write_text("{broken", encoding="utf-8")  # shows the problems box
    return serve(library), tmp_path / "config", library


def background(page):
    return page.evaluate("getComputedStyle(document.body).backgroundColor")


def is_dark(page):
    r, g, b = (int(v) for v in background(page)[4:-1].split(",")[:3])
    return r + g + b < 3 * 100


def test_follow_system_switches_without_reload(page, live):
    """APR-02 AC-DLG-15."""
    url, _, _ = live
    page.emulate_media(color_scheme="dark")
    page.goto(url)
    assert is_dark(page)
    page.evaluate("window.__marker = 1")
    page.emulate_media(color_scheme="light")
    assert not is_dark(page)
    assert page.evaluate("window.__marker") == 1  # same page, not reloaded


def test_choice_overrides_system(page, live):
    """APR-01, AC-DLG-16: choosing on the settings page applies immediately."""
    url, _, _ = live
    page.emulate_media(color_scheme="light")
    page.goto(url + "/settings")
    page.get_by_label("Dark").check()
    page.get_by_role("button", name="Save").click()
    expect(page).to_have_url(url + "/")
    assert is_dark(page)
    page.goto(url + "/settings")
    page.get_by_label("Light").check()
    page.get_by_role("button", name="Save").click()
    page.emulate_media(color_scheme="dark")
    assert not is_dark(page)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_contrast(page, live, scheme):
    """APR-04 AC-DLG-17: text contrast at least 4.5:1 on the main pages, in both appearances."""
    url, _, _ = live
    page.emulate_media(color_scheme=scheme)
    failures = {}
    for path in PAGES:
        page.goto(url + path)
        found = page.evaluate(CONTRAST_CHECK)
        if found:
            failures[path] = found
    page.goto(url + "/models/import-folder?path=/nonexistent")
    found = page.evaluate(CONTRAST_CHECK)
    if found:
        failures["import refusal"] = found
    page.goto(url + "/settings")
    page.get_by_role("button", name="Choose ...").first.click()
    page.locator("dialog.picker .picker-entry").first.wait_for()
    found = page.evaluate(CONTRAST_CHECK)
    if found:
        failures["picker"] = found
    assert failures == {}


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_contrast_of_every_dialog(page, live, scheme):
    """AC-DLG-17."""
    url, _, library = live
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Cloud")
    put(library, "Home/Shelf/screw.stl", "loose.stl")
    page.emulate_media(color_scheme=scheme)
    page.goto(url)
    page.get_by_role("button", name="Rescan library").click()
    failures, count = {}, 0
    for name, _dialog in every_dialog(page, url, ("/", f"/models/{ID}", f"/groups/{SHELF}", f"/models/{ID}/edit",
                                                 f"/groups/{SHELF}/edit", "/keywords")):
        count += 1
        if found := page.evaluate(CONTRAST_CHECK):
            failures[name] = found
    assert failures == {} and count >= 14
