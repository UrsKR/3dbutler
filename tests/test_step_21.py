"""Step 21: keywords from the overview, on HTTP level (SPEC-051 KWO-01, KWO-02, KWO-04, KWO-06).
The behaviour in the browser is tested in tests/ui/test_ui_21.py."""

import json
import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.editing import fingerprint
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

BASE = "http://127.0.0.1:8765"
RACK = "9a1e0c6e-0000-4000-8000-000000002101"
STAND = "9a1e0c6e-0000-4000-8000-000000002102"
GROUP = "9a1e0c6e-0000-4000-8000-000000002103"


@pytest.fixture
def client(config_dir, library):
    rack = make_model(library, "Home/Lid rack", id=RACK, keywords=["gift", "Kitchen"], description="Holds lids.")
    make_model(library, "Home/Battery stand", id=STAND)
    group = library / "Workshop" / "Tools" / "Gear Kit"
    group.mkdir(parents=True)
    (group / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": GROUP, "title": "Gear Kit", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    make_model(library, "Workshop/Tools/Gear Kit/Core", keywords=["gears"])
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url=BASE), rack


def current(http, model_id=RACK):
    response = http.get(f"/models/{model_id}/keywords")
    assert response.status_code == 200
    return response.json()


def test_get_returns_keywords_and_version(client):
    """KWO-02: the panel starts from the stored keywords and the version they belong to (MOD-09)."""
    http, rack = client
    data = current(http)
    assert data["keywords"] == ["gift", "Kitchen"]
    assert data["fingerprint"] == fingerprint(rack)


def test_add_saves_at_once(client):
    """KWO-01, KWO-02 (Q-289); KEY-02, KEY-03: normalized, existing spelling, no duplicates; commas split."""
    http, rack = client
    data = current(http)
    response = http.post(f"/models/{RACK}/keywords",
                         data={"fingerprint": data["fingerprint"], "add": "  storage   box , kitchen, GIFT"})
    assert response.status_code == 200
    assert response.json()["keywords"] == ["gift", "Kitchen", "storage box"]
    record = read_sidecar(rack)
    assert record.keywords == ["gift", "Kitchen", "storage box"]
    assert record.description == "Holds lids."  # KWO-02: nothing else changes
    assert record.updated_at != "2026-01-01T00:00:00+00:00"
    assert response.json()["fingerprint"] == fingerprint(rack)


def test_add_uses_the_library_spelling(client):
    """KEY-04a: a keyword of another model keeps that model's spelling."""
    http, _ = client
    data = current(http, STAND)
    response = http.post(f"/models/{STAND}/keywords", data={"fingerprint": data["fingerprint"], "add": "KITCHEN"})
    assert response.json()["keywords"] == ["Kitchen"]


def test_remove_ignores_case(client):
    """AC-2."""
    http, rack = client
    data = current(http)
    response = http.post(f"/models/{RACK}/keywords", data={"fingerprint": data["fingerprint"], "remove": "GIFT"})
    assert response.status_code == 200
    assert response.json()["keywords"] == ["Kitchen"]
    assert read_sidecar(rack).keywords == ["Kitchen"]


def test_change_elsewhere_is_not_overwritten(client):
    """AC-4 (KWO-02, MOD-09): a stale version changes nothing and returns the current keywords."""
    http, rack = client
    old = current(http)["fingerprint"]
    sidecar = rack / "3dbutler.json"
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    data["keywords"] = ["by hand"]
    sidecar.write_text(json.dumps(data), encoding="utf-8")
    response = http.post(f"/models/{RACK}/keywords", data={"fingerprint": old, "add": "new"})
    assert response.status_code == 409
    body = response.json()
    assert body["keywords"] == ["by hand"] and body["fingerprint"] == fingerprint(rack)
    assert "changed elsewhere" in body["message"]
    assert read_sidecar(rack).keywords == ["by hand"]


def test_unknown_model_and_group(client):
    """KWO-04: groups have no keywords of their own."""
    http, _ = client
    assert http.get("/models/nope/keywords").status_code == 404
    assert http.get(f"/models/{GROUP}/keywords").status_code == 404
    assert http.post(f"/models/{GROUP}/keywords", data={"fingerprint": "x", "add": "a"}).status_code == 404


def test_overview_shows_the_change(client):
    """KWO-02: the overview's data follow the change (no rescan needed)."""
    http, _ = client
    data = current(http)
    http.post(f"/models/{RACK}/keywords", data={"fingerprint": data["fingerprint"], "add": "pantry"})
    page = http.get("/").text
    assert ">pantry<" in page


@pytest.mark.parametrize("view", ["grid", "list"])
def test_overview_marks_editable_keywords(client, view):
    """KWO-01, KWO-04, KWO-06: models carry the address of their keywords; group cards do not; the keywords
    stay plain text in the page as sent (the script makes them a button)."""
    http, _ = client
    page = http.get("/", params={"view": view}).text
    assert f'data-edit-keywords="/models/{RACK}/keywords" data-title="Lid rack"' in page
    assert f'data-edit-keywords="/models/{STAND}/keywords" data-title="Battery stand"' in page
    assert f"/models/{GROUP}/keywords" not in page
    assert "keywords-button" not in page
    assert re.search(r'<script src="/static/keyword-panel\.js(\?[^"]*)?" defer></script>', page)


def test_overview_offers_suggestions(client):
    """KWO-01 with KEY-04: the suggestions are the library's keywords."""
    http, _ = client
    page = http.get("/").text
    datalist = re.search(r'<datalist id="keyword-suggestions">(.*?)</datalist>', page, re.DOTALL).group(1)
    assert re.findall(r'<option value="([^"]*)">', datalist) == ["gears", "gift", "Kitchen"]


def test_details_page_marks_editable_keywords(client):
    """KWO-08: the keywords are marked for the panel; category chips stay outside (CAT-11); the page has the
    script and the suggestions."""
    http, _ = client
    page = http.get(f"/models/{RACK}").text
    block = re.search(r'<div class="card-keywords" data-edit-keywords="/models/' + RACK
                      + r'/keywords" data-title="Lid rack">(.*?)</div>', page, re.DOTALL)
    assert block, "no editable keywords on the details page"
    assert re.findall(r'<li class="chip keyword" title="keyword">([^<]*)</li>', block.group(1)) == ["gift", "Kitchen"]
    assert "chip category" not in block.group(1)
    before = page[:block.start()]
    assert '<li class="chip category" title="category">Home</li>' in before
    assert re.search(r'<script src="/static/keyword-panel\.js(\?[^"]*)?" defer></script>', page)
    assert '<datalist id="keyword-suggestions">' in page


def test_details_page_without_keywords_has_the_container(client):
    """KWO-08: a model without keywords still gets the place for "Add keywords"."""
    http, _ = client
    page = http.get(f"/models/{STAND}").text
    assert f'data-edit-keywords="/models/{STAND}/keywords" data-title="Battery stand"></div>' in page


def test_group_keywords_say_why_they_are_not_editable(client):
    """KWO-09, AC-7: a tooltip on a group's keywords; no panel (KWO-04)."""
    http, _ = client
    for view in ("grid", "list"):
        page = http.get(f"/?view={view}").text
        block = re.search(r'<div class="card-keywords small group-keywords"[^>]*>', page).group(0)
        assert 'title="Keywords of a group come from its members; edit them on the members\' pages."' in block
        assert "data-edit-keywords" not in block
