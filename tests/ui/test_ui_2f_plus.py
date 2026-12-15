"""Step 2f+ and 2f++ in a real browser: appearance (SPEC-032) and the single file list (DET-04)."""

import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"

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


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Home/Kitchen/Lid holder", id=ID, files=("lid.FCStd", "lid.stl", "info.pdf", "setup.command"),
               keywords=["gift"], description="Line 1", source_urls=["https://example.org/x"], license="CC BY 4.0")
    make_model(library, "Garden Clip", files=("clip.stl",))
    broken = library / "Broken"
    broken.mkdir(parents=True)
    (broken / "3dbutler.json").write_text("{broken", encoding="utf-8")  # shows the problems box
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", config, library
    server.should_exit = True
    thread.join(timeout=5)


def background(page):
    return page.evaluate("getComputedStyle(document.body).backgroundColor")


def is_dark(page):
    r, g, b = (int(v) for v in background(page)[4:-1].split(",")[:3])
    return r + g + b < 3 * 100


def test_follow_system_switches_without_reload(page, live):
    """APP-03 AC-3."""
    url, _, _ = live
    page.emulate_media(color_scheme="dark")
    page.goto(url)
    assert is_dark(page)
    page.evaluate("window.__marker = 1")
    page.emulate_media(color_scheme="light")
    assert not is_dark(page)
    assert page.evaluate("window.__marker") == 1  # same page, not reloaded


def test_choice_overrides_system(page, live):
    """APP-01, AC-1: choosing on the settings page applies immediately."""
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


PAGES = ["/", "/?view=list", f"/models/{ID}", f"/models/{ID}/edit", f"/models/{ID}/move", "/keywords", "/settings", "/models/new",
         "/models/import-folder", "/models/unknown", "/?cat=Home", "/categories/rename?cat=Home&sub=Kitchen"]


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_contrast(page, live, scheme):
    """APP-05 AC-4: text contrast at least 4.5:1 on the main pages, in both appearances."""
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


def test_single_file_list(page, live):
    """DET-04, DET-11 AC-9 (2f++)."""
    url, _, _ = live
    page.goto(f"{url}/models/{ID}")
    expect(page.locator("table.files")).to_have_count(1)
    expect(page.locator(".group-row")).to_have_text(["CAD files · 1", "Printable files · 1", "Other files · 2"])
    header = page.locator(".files-header")
    expect(header.get_by_role("button", name="Add files")).to_be_visible()
    expect(header.get_by_role("button", name="Show folder in file manager")).to_be_visible()
