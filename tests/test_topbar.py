"""Top bar (SPEC-005 OVR-11, OVR-15) and versioned static files (SPEC-000 NFR-12); look and feel 2026-12-15."""

import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
PAGES = ("/", f"/models/{ID}", f"/models/{ID}/edit", "/keywords", "/settings", "/models/new")


@pytest.fixture
def client(config_dir, library):
    make_model(library, "Home/Lid rack", id=ID)
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url=BASE)


def topbar(page):
    start = page.index('<header class="topbar"')
    return page[start:page.index("</header>", start)]


@pytest.mark.parametrize("path", PAGES)
def test_icons_on_every_page(client, path):
    """OVR-11, OVR-15, SPEC-016 LCH-08: icons with accessible names and tooltips, no visible text."""
    bar = topbar(client.get(path).text)
    assert 'href="/settings" aria-label="Settings" title="Settings"' in bar
    assert 'aria-label="Rescan library" title="Rescan library"' in bar
    assert 'aria-label="Quit 3D Butler" title="Quit 3D Butler"' in bar
    assert 'hidden aria-label="Open in browser" title="Open in browser"' in bar  # SPEC-039 WIN-06: only in the window
    assert bar.count("<svg") == 4
    assert ">Settings<" not in bar and ">Rescan library<" not in bar and ">Quit 3D Butler<" not in bar


@pytest.mark.parametrize("path", PAGES)
def test_overview_link_in_top_bar(client, path):
    """OVR-16: next to the app name, no arrow; no separate link on the page."""
    page = client.get(path).text
    bar = topbar(page)
    assert bar.index('class="brand"') < bar.index('>Overview</a>')
    assert ("aria-current=\"page\">Overview</a>" in bar) == (path == "/")
    assert "&larr;" not in page and "\u2190" not in page
    assert page.count(">Overview</a>") == 1


def test_overview_has_no_second_rescan_button(client):
    """OVR-11: the text button on the overview is replaced by the icon."""
    assert client.get("/").text.count("Rescan library") == 2  # aria-label and title of the icon


@pytest.mark.parametrize(("path", "expected"), [
    (f"/models/{ID}", f"/models/{ID}"),
    ("/?cat=Home&q=lid", "/?cat=Home&q=lid"),
])
def test_rescan_returns_to_the_page(client, path, expected):
    """AC-OVR-11."""
    bar = topbar(client.get(path).text)
    found = re.search(r'name="next" value="([^"]*)"', bar)
    assert found and found.group(1).replace("&amp;", "&") == expected
    response = client.post("/rescan", data={"next": expected}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == expected


@pytest.mark.parametrize("target", ["", "//evil.example/x", "http://evil.example/", "/\\evil.example", "settings"])
def test_rescan_only_returns_to_local_pages(client, target):
    response = client.post("/rescan", data={"next": target}, follow_redirects=False)
    assert response.headers["location"] == "/"


def test_rescan_shows_current_files(client, library):
    """AC-OVR-11: the rescan picks up a file added in the file manager."""
    assert "extra.stl" not in client.get(f"/models/{ID}").text  # the library is read on first use
    (library / "Home" / "Lid rack" / "extra.stl").write_bytes(b"x")
    assert "extra.stl" not in client.get(f"/models/{ID}").text
    client.post("/rescan", data={"next": f"/models/{ID}"})
    assert "extra.stl" in client.get(f"/models/{ID}").text


def test_static_files_are_versioned(client, library):
    """NFR-12: the address changes with the content."""
    page = client.get("/").text
    css = re.search(r'href="(/static/app\.css\?v=[0-9a-f]+)"', page)
    assert css and re.search(r'src="/static/vendor/htmx\.min\.js\?v=[0-9a-f]+"', page)
    assert re.search(r'src="/static/overview\.js\?v=[0-9a-f]+"', page)
    assert client.get(css.group(1)).status_code == 200


@pytest.mark.parametrize("path", PAGES)
def test_icons_ordered_by_how_much_they_interrupt(client, path):
    """OVR-15 (user, 2026-12-20): Open in browser, Rescan library, Settings, Quit 3D Butler, from left to right."""
    bar = topbar(client.get(path).text)
    labels = re.findall(r'aria-label="(Open in browser|Rescan library|Settings|Quit 3D Butler)"', bar)
    assert labels == ["Open in browser", "Rescan library", "Settings", "Quit 3D Butler"]
