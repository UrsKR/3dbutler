"""Step 24: the category as a trail in the top bar, and category chips that open the panel (SPEC-062)."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e50"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e51"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e52"
LOOSE = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e53"


@pytest.fixture
def web(config_dir, library):
    folder = library / "Home" / "Slatwall" / "Shelf"
    folder.mkdir(parents=True)
    data = {"schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00"}
    (folder / "3dbutler-group.json").write_text(json.dumps(data), encoding="utf-8")
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD)
    make_model(library, "Home/Slatwall/Hook", id=HOOK, files=("a.stl", "b.stl"))
    make_model(library, "Loose", id=LOOSE)
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


def trail(page):
    nav = re.search(r'<nav class="trail" aria-label="Location">(.*?)</nav>', page, re.DOTALL)
    return re.findall(r'<a href="([^"]*)" title="([^"]*)">([^<]*)</a>', nav.group(1)) if nav else None


LEVELS = [("/?cat=Home", "Home", "Home"), ("/?cat=Home%2FSlatwall", "Slatwall", "Slatwall")]


def test_the_trail(web):
    """TRL-01, TRL-02, AC-1, AC-2, AC-5."""
    assert trail(web.get(f"/models/{HOOK}").text) == LEVELS
    assert trail(web.get(f"/groups/{SHELF}").text) == LEVELS
    assert trail(web.get(f"/models/{CLOUD}").text) == [*LEVELS, (f"/groups/{SHELF}", "Shelf", "Shelf")]
    assert trail(web.get(f"/models/{LOOSE}").text) == [("/?direct=1", "Uncategorized", "Uncategorized")]


@pytest.mark.parametrize("path", ["/", f"/models/{HOOK}/edit", f"/models/{HOOK}/split", f"/groups/{SHELF}/edit", "/keywords"])
def test_no_trail_elsewhere(web, path):
    """Q-374."""
    page = web.get(path)
    assert page.status_code == 200 and trail(page.text) is None


@pytest.mark.parametrize(("address", "title"), [(f"/models/{HOOK}", "Hook"), (f"/groups/{SHELF}", "Shelf")])
def test_the_chips_carry_the_category(web, address, title):
    """TRL-05, TRL-07, AC-7."""
    page = web.get(address).text
    block = re.search(r'<div class="category-chips"([^>]*)>(.*?)</div>', page, re.DOTALL)
    assert f'data-edit-category="{address}/category"' in block.group(1) and f'data-title="{title}"' in block.group(1)
    assert 'data-path="Home / Slatwall"' in block.group(1)
    assert re.findall(r'<li class="chip (\w+)"[^>]*>([^<]*)', block.group(2)) == [
        ("category", "Home"), ("subcategory", "Slatwall")]
    assert "category-pen" not in page and '<section class="location"' not in page and "Member of" not in page


def test_the_icons_at_the_title(web):
    """TRL-07: editing first and largest."""
    row = re.search(r'<div class="title-row">(.*?)</div>', web.get(f"/models/{HOOK}").text, re.DOTALL).group(1)
    assert re.findall(r'aria-label="([^"]*)"', row) == ["Edit", "Add to a group", "Split into models"]
    assert [int(w) for w in re.findall(r'<svg[^>]* width="(\d+)"', row)] == [20, 16, 16]
    member = web.get(f"/models/{CLOUD}").text
    assert 'aria-label="Change group"' in re.search(r'<div class="title-row">(.*?)</div>', member, re.DOTALL).group(1)
