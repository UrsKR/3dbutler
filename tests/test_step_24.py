"""Step 24: the icons at the title of a model or group (TRL-07)."""

import re

import pytest
from conftest import client_for, make_group, make_model

SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e50"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e51"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e52"
LOOSE = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e53"


@pytest.fixture
def web(config_dir, library):
    make_group(library, "Home/Slatwall/Shelf", SHELF)
    make_model(library, "Home/Slatwall/Shelf/Cloud", id=CLOUD)
    make_model(library, "Home/Slatwall/Hook", id=HOOK, files=("a.stl", "b.stl"))
    make_model(library, "Loose", id=LOOSE)
    return client_for(config_dir, library, follow_redirects=False)


def test_the_icons_at_the_title(web):
    """TRL-07; DET-11, INE-09, INE-11: no edit icon, deleting last."""
    row = re.search(r'<div class="title-row">(.*?)</div>', web.get(f"/models/{HOOK}").text, re.DOTALL).group(1)
    assert re.findall(r'aria-label="([^"]*)"', row) == ["Add to a group", "Split into models", "Delete model"]
    assert [int(w) for w in re.findall(r'<svg[^>]* width="(\d+)"', row)] == [16, 16, 16]
    member = web.get(f"/models/{CLOUD}").text
    assert 'aria-label="Change group"' in re.search(r'<div class="title-row">(.*?)</div>', member, re.DOTALL).group(1)
