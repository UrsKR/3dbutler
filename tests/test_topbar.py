"""The top bar (specs/areas/overview.md, OVR-11, OVR-15 to OVR-18)."""

import re

import pytest
from conftest import client_for, make_model

from threedbutler.settings import Settings, save_settings

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
PAGES = ("/", f"/models/{ID}", f"/models/{ID}/edit", "/keywords", "/categories", "/settings", "/models/new")


@pytest.fixture
def rack_client(config_dir, library):
    make_model(library, "Home/Lid rack", id=ID)
    return client_for(config_dir, library)


def topbar(page):
    start = page.index('<header class="topbar"')
    return page[start:page.index("</header>", start)]


@pytest.fixture
def configured(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"])
    make_model(library, "Home/Kitchen/Lid rack")
    make_model(library, "Node Panel")
    return client_for(config_dir)


# --- the icons (OVR-15, OVR-16) -----------------------------------------------------------------------------

@pytest.mark.parametrize("path", PAGES)
def test_icons_on_every_page(rack_client, path):
    """OVR-11, OVR-15, LCH-08: icons with accessible names and tooltips, no visible text."""
    bar = topbar(rack_client.get(path).text)
    assert 'href="/settings" aria-label="Settings" title="Settings"' in bar
    assert 'aria-label="Rescan library" title="Rescan library"' in bar
    assert 'aria-label="Quit 3D Butler" title="Quit 3D Butler"' in bar
    assert 'hidden aria-label="Open in browser" title="Open in browser"' in bar  # WIN-06: only in the window
    shown = re.sub(r"<template.*?</template>", "", bar, flags=re.DOTALL)  # OVR-28: those for the trail are not shown here
    assert shown.count("<svg") == 4
    assert ">Settings<" not in bar and ">Rescan library<" not in bar and ">Quit 3D Butler<" not in bar


@pytest.mark.parametrize("path", PAGES)
def test_icons_ordered_by_how_much_they_interrupt(rack_client, path):
    """AC-OVR-14, OVR-15: Open in browser, Rescan library, Settings, Quit 3D Butler, from left to right."""
    bar = topbar(rack_client.get(path).text)
    labels = re.findall(r'aria-label="(Open in browser|Rescan library|Settings|Quit 3D Butler)"', bar)
    assert labels == ["Open in browser", "Rescan library", "Settings", "Quit 3D Butler"]


@pytest.mark.parametrize("path", PAGES)
def test_overview_link_in_top_bar(rack_client, path):
    """OVR-16: next to the app name, no arrow; no separate link on the page."""
    page = rack_client.get(path).text
    bar = topbar(page)
    assert bar.index('class="brand"') < bar.index('>Overview</a>')
    assert ("aria-current=\"page\">Overview</a>" in bar) == (path == "/")
    assert "&larr;" not in page and "\u2190" not in page
    assert page.count(">Overview</a>") == 1


# --- "Add" (OVR-17) -----------------------------------------------------------------------------------------

def test_import_menu_on_the_overview(client):
    """OVR-17: one "Add" button with two entries."""
    page = client.get("/").text
    assert '<summary class="button primary">Add</summary>' in page
    menu = page[page.index('<summary class="button primary">Add</summary>'):]
    menu = menu[:menu.index("</details>")]
    assert 'href="/models/new"' in menu and ">Add model<" in menu
    assert 'href="/models/import-folder"' in menu and ">Add folder / archive<" in menu
    assert "Bulk import" not in page


def test_add_is_only_on_the_overview(rack_client):
    """AC-OVR-14."""
    assert ">Add</summary>" in rack_client.get("/").text
    assert ">Add</summary>" not in rack_client.get(f"/models/{ID}").text


# --- "Rescan library" (OVR-11) ------------------------------------------------------------------------------

def test_overview_has_no_second_rescan_button(rack_client):
    """OVR-11: the text button on the overview is replaced by the icon."""
    assert rack_client.get("/").text.count("Rescan library") == 2  # aria-label and title of the icon


def test_rescan(configured, library):
    """OVR-11."""
    configured.get("/")  # index is built on first use
    make_model(library, "Home/Added Later")
    assert "Added Later" not in configured.get("/").text
    configured.post("/rescan")
    assert "Added Later" in configured.get("/").text


@pytest.mark.parametrize(("path", "expected"), [
    (f"/models/{ID}", f"/models/{ID}"),
    ("/?cat=Home&q=lid", "/?cat=Home&q=lid"),
])
def test_rescan_returns_to_the_page(rack_client, path, expected):
    """AC-OVR-11."""
    bar = topbar(rack_client.get(path).text)
    found = re.search(r'name="next" value="([^"]*)"', bar)
    assert found and found.group(1).replace("&amp;", "&") == expected
    response = rack_client.post("/rescan", data={"next": expected}, follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == expected


@pytest.mark.parametrize("target", ["", "//evil.example/x", "http://evil.example/", "/\\evil.example", "settings"])
def test_rescan_only_returns_to_local_pages(rack_client, target):
    response = rack_client.post("/rescan", data={"next": target}, follow_redirects=False)
    assert response.headers["location"] == "/"


def test_rescan_shows_current_files(rack_client, library):
    """AC-OVR-11: the rescan picks up a file added in the file manager."""
    assert "extra.stl" not in rack_client.get(f"/models/{ID}").text  # the library is read on first use
    (library / "Home" / "Lid rack" / "extra.stl").write_bytes(b"x")
    assert "extra.stl" not in rack_client.get(f"/models/{ID}").text
    rack_client.post("/rescan", data={"next": f"/models/{ID}"})
    assert "extra.stl" in rack_client.get(f"/models/{ID}").text
