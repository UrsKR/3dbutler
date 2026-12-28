"""The icons in the browser (specs/areas/guidance.md)."""

import re

import pytest
from browser import shot
from conftest import make_group, make_model, put
from playwright.sync_api import expect
from project_files import ROOT

pytestmark = pytest.mark.ui

STATIC = ROOT / "src" / "threedbutler" / "web" / "static"
MODEL = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
SHELF = "9a1e0c6e-0000-4000-8000-000000002602"
SCHEMES = ("light", "dark")

# Every line of an icon against the first background behind it: [icon, contrast] of those below 3:1.
WEAK_ICONS = """() => {
  const rgb = (text) => (text.match(/[\\d.]+/g) || []).map(Number);
  const light = (c) => { const [r, g, b] = c.slice(0, 3).map((v) => { v /= 255;
    return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
  const behind = (node) => { for (let n = node; n; n = n.parentElement) {
    const c = rgb(getComputedStyle(n).backgroundColor); if (c.length === 3 || c[3] === 1) return c; } return [255, 255, 255]; };
  const weak = [];
  let count = 0;
  for (const svg of document.querySelectorAll("svg[data-icon]")) {
    if (!svg.getClientRects().length) continue;
    count += 1;
    for (const line of svg.querySelectorAll("path, circle, rect")) {
      if (line.closest(".knockout")) continue;
      const pair = [light(rgb(getComputedStyle(line).stroke)), light(behind(svg))].sort((a, b) => b - a);
      const contrast = (pair[0] + .05) / (pair[1] + .05);
      if (!(contrast >= 3)) weak.push([svg.dataset.icon, contrast]);
    }
  }
  return { weak, count };
}"""


@pytest.fixture
def live(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Gear Box", id=MODEL, files=("Gear v2.stl", "gear_v3.stl", "lid.stl"), creator_name="Own creation",
               keywords=["gears"])
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Cloud")
    put(library, "Home/Shelf/screw.stl")
    return serve(library)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_every_icon_stands_out(page, live, scheme):
    """AC-DLG-34 (ICO-03): at least 3:1."""
    page.emulate_media(color_scheme=scheme)
    for name, path, least in (("overview", "/?cat=Home", 5), ("list", "/?view=list", 5), ("model", f"/models/{MODEL}", 15),
                              ("group", f"/groups/{SHELF}", 8), ("edit", f"/models/{MODEL}/edit", 5), ("keywords", "/keywords", 4), ("categories", "/categories", 4)):
        page.goto(live + path)
        found = page.evaluate(WEAK_ICONS)
        assert found["weak"] == [] and found["count"] >= least, name
        shot(page, f"{name}-{scheme}")


def test_icons_follow_the_appearance_at_once(page, live):
    """AC-DLG-34 (ICO-03)."""
    page.emulate_media(color_scheme="light")
    page.goto(live)
    page.evaluate("window.samepage = true")
    colors = """() => [getComputedStyle(document.querySelector('[data-icon="settings"] path')).stroke,
                       getComputedStyle(document.querySelector("img.placeholder")).content]"""
    before = page.evaluate(colors)
    page.emulate_media(color_scheme="dark")
    after = page.evaluate(colors)
    assert before[0] != after[0] and before[1] != after[1] and "placeholder-dark.svg" in after[1]
    assert page.evaluate("window.samepage")


@pytest.mark.parametrize("scheme, picture", [("light", "placeholder.svg"), ("dark", "placeholder-dark.svg")])
def test_the_picture_of_a_model_without_a_thumbnail_stands_out(scheme, picture):
    """ICO-03, Q-508."""
    css = (STATIC / "app.css").read_text(encoding="utf-8")
    block = css[css.index(":root {") if scheme == "light" else css.index(':root[data-theme="dark"]'):]
    colors = [re.search(r"--thumb-bg: (#\w{6})", block).group(1),
              re.search(r'stroke="(#\w{6})"', (STATIC / picture).read_text(encoding="utf-8")).group(1)]

    def light(color):
        parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = (p / 12.92 if p <= .03928 else ((p + .055) / 1.055) ** 2.4 for p in parts)
        return .2126 * r + .7152 * g + .0722 * b
    low, high = sorted(light(c) for c in colors)
    assert (high + .05) / (low + .05) >= 3


def test_the_icons_of_the_folder_browser_and_the_panels(page, live):
    """AC-DLG-32 (ICO-01, ICO-04): those that scripts add."""
    page.goto(f"{live}/models/{MODEL}")
    expect(page.get_by_role("button", name="Rename Gear Box").locator("svg")).to_have_attribute("data-icon", "pencil")
    page.get_by_role("button", name="Edit keywords of Gear Box").click()
    expect(page.get_by_role("button", name="Remove gears").locator("svg")).to_have_attribute("data-icon", "x")
    page.keyboard.press("Escape")
    page.goto(f"{live}/settings")
    page.get_by_role("button", name="Choose ...").click()
    picker = page.locator("dialog.picker")
    expect(picker.get_by_role("button", name="Up", exact=True).locator("svg")).to_have_attribute("data-icon", "folder-up")
    picker.get_by_role("button", name="Up", exact=True).click()
    expect(picker.locator(".picker-entry").first.locator("svg")).to_have_attribute("data-icon", "folder")
    shot(page, "picker")
