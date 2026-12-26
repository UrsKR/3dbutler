"""Keywords (specs/areas/keywords.md): the corrections of version 1.4.2 (Q-416 to Q-423)."""

import html
import json
import re

import pytest
from conftest import STL_BYTES, make_model, snapshot
from fastapi.testclient import TestClient

from threedbutler import keywords
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library_root=library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url="http://127.0.0.1:8765",
                      follow_redirects=False)


def stored(library, name):
    return json.loads((library / name / "3dbutler.json").read_text(encoding="utf-8"))["keywords"]


def rename(web, old, new):
    return web.post("/keywords/rename", data={"old": old, "new": new})


def remove(web, name):
    return web.post("/keywords/remove", data={"name": name})


def messages(response):
    return [html.unescape(m) for m in re.findall(r'role="(?:status|alert)">([^<]+)</p>', response.text)]


def listed(response):
    """The Keywords page: keyword -> number of its models."""
    found = re.findall(r'<span class="chip keyword">([^<]*)</span>.*?<a href="/\?[^"]*">([^<]*)</a>', response.text, re.DOTALL)
    return {html.unescape(name): count for name, count in found}


def side_bar(response):
    nav = response.text.split('class="keyword-filter"')[1].split("</nav>")[0]
    return re.findall(r'class="chip( selected)?"\s+href="([^"]*)">(.*?) <span class="count">(\d+)', nav, re.DOTALL)


# --- a record that cannot be changed (Q-416) --------------------------------------------------------------------

@pytest.mark.parametrize(("act", "done", "after"), [
    (lambda web: rename(web, "gift", "present"), "Renamed “gift” to “present” in 2 models.", ["present"]),
    (lambda web: remove(web, "gift"), "Removed “gift” from 2 models.", []),
])
def test_the_others_are_changed_if_one_record_cannot_be_written(web, library, monkeypatch, act, done, after):
    """AC-KEY-15, KEY-11."""
    for name in ("A", "B", "C"):
        make_model(library, name, keywords=["gift"])
    write = keywords.write_sidecar

    def refuse(directory, record):
        if directory.name == "B":
            raise PermissionError(13, "Permission denied")
        write(directory, record)

    monkeypatch.setattr(keywords, "write_sidecar", refuse)
    answer = act(web)
    assert messages(answer) == [done, "Not changed: “B” (Permission denied)."]
    assert [stored(library, name) for name in ("A", "B", "C")] == [after, ["gift"], after]
    assert listed(answer)["gift"] == "1 model"


@pytest.mark.parametrize("act", [lambda web: rename(web, "gift", "present"), lambda web: remove(web, "gift")])
def test_a_record_damaged_meanwhile_is_named(web, library, act):
    """KEY-11, MOD-11: the damaged record stays as it is."""
    for name in ("A", "B"):
        make_model(library, name, keywords=["gift"])
    web.get("/")
    (library / "A" / "3dbutler.json").write_text("{oops", encoding="utf-8")
    answer = act(web)
    assert messages(answer)[1] == "Not changed: “A” (its record cannot be read)."
    assert "gift" not in stored(library, "B")
    assert (library / "A" / "3dbutler.json").read_text(encoding="utf-8") == "{oops"


@pytest.mark.parametrize("act", [lambda web: rename(web, "gone", "new"), lambda web: remove(web, "gone")])
def test_a_keyword_that_no_model_has(web, library, act):
    """KEY-11: e.g. from a page that is out of date."""
    make_model(library, "A", keywords=["gift"])
    assert messages(act(web)) == ["No model has the keyword “gone”."]


# --- names (Q-417, Q-418, Q-419, Q-422) ----------------------------------------------------------------------------

def test_merging_keeps_the_spelling_of_the_other_keyword(web, library):
    """AC-KEY-13, KEY-07."""
    make_model(library, "A", keywords=["gridfnity"])
    make_model(library, "B", keywords=["gridfinity"])
    assert messages(rename(web, "gridfnity", "GridFinity")) == ["Renamed “gridfnity” to “gridfinity” in 1 model."]
    assert stored(library, "A") == stored(library, "B") == ["gridfinity"]


def test_a_name_with_a_comma_is_refused(web, library):
    """AC-KEY-16, KEY-02, KEY-06."""
    make_model(library, "A", keywords=["gift"])
    before = snapshot(library)
    answer = rename(web, "gift", "gift, wall")
    assert answer.status_code == 400 and messages(answer) == ["A keyword cannot contain a comma."]
    assert snapshot(library) == before


def test_a_new_model_uses_the_spelling_of_the_library(web, library):
    """AC-KEY-17, KEY-04a."""
    make_model(library, "A", keywords=["desk"])
    answer = web.post("/models", data={"title": "New", "keywords": "DESK, wall,Wall"}, files={"files": ("n.stl", STL_BYTES)})
    assert answer.status_code == 303
    assert stored(library, "New") == ["desk", "wall"]


def test_keywords_typed_by_hand_are_cleaned_when_read(web, library):
    """AC-KEY-18, KEY-02, KEY-03: reading changes no file."""
    model = make_model(library, "A", keywords=["Desk", "desk", " a  b ", "gift, wall", ""])
    before = snapshot(library)
    assert read_sidecar(model).keywords == ["Desk", "a b", "gift", "wall"]
    assert listed(web.get("/keywords")) == {"a b": "1 model", "Desk": "1 model", "gift": "1 model", "wall": "1 model"}
    assert snapshot(library) == before
    assert messages(rename(web, "a b", "c")) == ["Renamed “a b” to “c” in 1 model."]
    assert stored(library, "A") == ["Desk", "c", "gift", "wall"]


# --- the side bar of the overview (Q-420, Q-421) --------------------------------------------------------------------

def test_the_side_bar_counts_a_group_once(web, library):
    """AC-KEY-11, KEY-05, GRP-04."""
    make_model(library, "Home/Z", keywords=["wall"])
    for member in ("M1", "M2"):
        make_model(library, f"Home/Kit/{member}", keywords=["wall"])
    (library / "Home" / "Kit" / "3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": "9a1e0c6e-0000-4000-8000-000000000c01", "title": "Kit",
        "created_at": "2026-01-01T00:00:00+00:00", "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    assert [(name, count) for _, _, name, count in side_bar(web.get("/"))] == [("wall", "2")]
    assert listed(web.get("/keywords")) == {"wall": "3 models"}


@pytest.mark.parametrize("asked", ["Straße", "STRASSE"])
def test_a_chosen_keyword_can_be_chosen_off(web, library, asked):
    """AC-OVR-16, OVR-21: marked, and its link removes it, in any spelling; the other one stays."""
    make_model(library, "A", keywords=["Straße", "wall"])
    chips = side_bar(web.get("/", params={"kw": [asked, "wall"]}))
    assert [(bool(marked), name) for marked, _, name, _ in chips] == [(True, "Straße"), (True, "wall")]
    assert chips[0][1] == "/?kw=wall"
