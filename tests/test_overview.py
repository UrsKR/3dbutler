"""Overview (specs/areas/overview.md): the corrections of version 1.4.6 (Q-443 to Q-448)."""

import html
import re
import time

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library_root=library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url="http://127.0.0.1:8765")


def side_bar(page):
    """The entries of the side bar below the categories: text -> address."""
    part = page.split('aria-label="Categories"')[1].split("</nav>", 1)[1].split("</aside>")[0]
    return {re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text)).strip(): html.unescape(address)
            for address, text in re.findall(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', part, re.DOTALL)}


def test_only_a_search_gets_the_bare_results(web, library):
    """AC-OVR-15: the browser neither keeps them as the page nor asks for them when going back."""
    make_model(library, "Hook")
    part = web.get("/?q=hook", headers={"HX-Request": "true"})
    assert "<html" not in part.text and part.headers["cache-control"] == "no-store"
    back = web.get("/?q=hook", headers={"HX-Request": "true", "HX-History-Restore-Request": "true"})
    assert "<html" in back.text
    assert "HX-Request" in web.get("/?q=hook").headers["vary"]


@pytest.mark.parametrize(("query", "entry"), [("kw=gift", "gift 0"), ("ft=obj", "OBJ 0"), ("own=1", "Own creations 0")])
def test_what_is_selected_stays_in_the_side_bar(web, library, query, entry):
    """AC-OVR-17."""
    make_model(library, "Home/Hook", keywords=["wall"])
    page = web.get(f"/?{query}&cat=Home").text
    assert side_bar(page)[entry] == "/?cat=Home"  # a click takes it back
    assert entry not in side_bar(web.get("/").text)
    assert '<option value="gift">' not in page  # but it is not suggested for other models


def test_a_selected_keyword_is_listed_once(web, library):
    make_model(library, "Hook", keywords=["Gift"])
    entries = [name for name in side_bar(web.get("/?kw=GIFT&kw=gift").text) if name.casefold().startswith("gift")]
    assert entries == ["Gift 1"]


def test_the_new_models_stay_selected(web, library):
    """AC-OVR-18."""
    make_model(library, "Home/Hook", keywords=["wall"])
    (library / "Home/New").mkdir()
    (library / "Home/New/new.stl").write_bytes(b"solid x\nendsolid x\n")
    web.post("/rescan")
    page = web.get("/?adopted=last").text
    assert '<input type="hidden" name="adopted" value="last">' in page  # for search and sorting
    for address in [*side_bar(page).values(), *re.findall(r'href="(/\?[^"]*view=[^"]*)"', page)]:
        assert address == "/keywords" or "adopted=last" in address
    assert ">Hook<" not in web.get("/?adopted=last&sort=added&view=list&cat=Home").text


@pytest.mark.skipif(not hasattr(time, "tzset"), reason="the time zone cannot be changed on Windows")
def test_the_list_has_the_local_day(web, library, monkeypatch):
    """AC-OVR-19."""
    make_model(library, "Hook", updated_at="2026-01-01T23:30:00+00:00")
    make_model(library, "Pot", updated_at="some day")
    monkeypatch.setenv("TZ", "Europe/Berlin")
    time.tzset()
    try:
        page = web.get("/?view=list").text
    finally:
        monkeypatch.undo()
        time.tzset()
    assert re.findall(r'class="date">([^<]*)<', page) == ["2026-01-02", "some day"]


def test_an_empty_library(web, library):
    """AC-OVR-20."""
    page = html.unescape(web.get("/").text)
    assert "There are no models yet." in page and "“Add”" in page
    assert "No models match" not in page and "0 models" not in page
    assert "<h2>Keywords</h2>" not in page and "<h2>File types</h2>" not in page
    make_model(library, "Hook")
    web.post("/rescan")
    page = web.get("/?q=zzz").text
    assert "No models match." in page and "There are no models yet." not in page
    assert "<h2>Keywords</h2>" not in page and "<h2>File types</h2>" in page
