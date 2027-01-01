"""The icons (specs/areas/guidance.md)."""

import re
from html import unescape

import pytest
from conftest import client_for, make_group, make_model, put
from project_files import ROOT

WEB = ROOT / "src" / "threedbutler" / "web"
LUCIDE = WEB / "static" / "vendor" / "lucide"
MODEL = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
SHELF = "9a1e0c6e-0000-4000-8000-000000002601"


@pytest.fixture
def http(config_dir, library):
    make_model(library, "Home/Gear Box", id=MODEL, files=("Gear v2.stl", "gear_v3.stl", "lid.stl", "gear.FCStd"),
               creator_name="Own creation", keywords=["gears"])
    make_group(library, "Home/Shelf", id=SHELF)
    make_model(library, "Home/Shelf/Cloud")
    put(library, "Home/Shelf/screw.stl")
    return client_for(config_dir, library)


def icons_by_name(page):
    """What each link, button or picture with a tooltip shows: {name: icons}."""
    found = {}
    for title, content in re.findall(r'title="([^"]*)"[^>]*>((?:<svg.*?</svg>)+)', page, re.DOTALL):
        found[unescape(title)] = re.findall(r'data-icon="([^"]*)"', content)
    return found


def test_the_icons_of_the_top_bar_and_the_overview(http):
    """AC-DLG-32 (ICO-01, ICO-04)."""
    page = http.get("/?cat=Home").text
    assert icons_by_name(page) == {"Open in browser": ["globe"], "Rescan library": ["refresh-cw"], "Settings": ["settings"],
                                   "Quit 3D Butler": ["power"], "Manage categories": ["pencil"], "Manage keywords": ["pencil"]}
    assert re.search(r'<svg data-icon="hammer" class="own-icon"[^>]*><title>Own creation</title>', page)


def test_the_icons_of_a_model(http):
    """AC-DLG-32 (ICO-01, ICO-04)."""
    found = icons_by_name(http.get(f"/models/{MODEL}?preview=lid.stl").text)
    for name, icons in {"Add to a group": ["group"], "Split into models": ["split"], "Delete model": ["trash-2"],
                        "Edit part names": ["pencil"], "Add files": ["file-plus"], "Delete lid.stl": ["trash-2"], "Open Gear v2.stl": ["square-arrow-out-up-right"],
                        "Reset view": ["rotate-ccw"], "Preview lid.stl": ["box"],
                        "Use lid.stl as thumbnail": ["image"], "Show folder in file manager": ["folder-open"]}.items():
        assert found.get(name) == icons, (name, found)
    assert next(icons for name, icons in found.items() if "automatic" in name) == ["image bot"]
    assert ["image check"] in found.values()


def test_the_icons_of_a_group(http):
    """AC-DLG-32 (ICO-01, ICO-04)."""
    found = icons_by_name(http.get(f"/groups/{SHELF}").text)
    assert found["Add model to this group"] == ["package-plus"]
    assert found["Move own model files into member folders"] == ["folder-input"]


def test_every_icon_is_one_of_lucide():
    """AC-DLG-32 (ICO-01): no page, script or style draws one itself."""
    for path in [*(WEB / "templates").glob("*.html"), *(WEB / "static").glob("*.js"), *(WEB / "static").glob("*.css")]:
        assert not re.search(r"<svg|<path|rotate\(-?45deg\)", path.read_text(encoding="utf-8")), path.name


def test_the_icons_are_bundled_with_their_license(http):
    """AC-DLG-33 (ICO-02): plain files without scripts or references; all of them are used."""
    source = "".join(p.read_text(encoding="utf-8") for p in [WEB / "icons.py", ROOT / "tools" / "make_pen_cursor.py", *(WEB / "templates").glob("*.html"),
                                                             WEB / "static" / "app.css"])
    files = sorted(LUCIDE.glob("*.svg"))
    assert len(files) > 20
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "<script" not in text and "href=" not in text
        assert re.search(rf'["\'/]{path.stem}(["\']|\.svg)', source), path.stem
    text = (LUCIDE / "LICENSE").read_text(encoding="utf-8")
    assert "ISC License" in text and "Cole Bemis" in text
    assert "static/vendor/lucide/LICENSE" in (ROOT / "LICENSE.md").read_text(encoding="utf-8")
