"""Keywords: of a model, in place, and the Keywords page (specs/areas/keywords.md)."""

import html
import json
import re

import pytest
from conftest import STL_BYTES, client_for, make_group, make_model, put, sidecar, snapshot

from threedbutler import keywords
from threedbutler.editing import change_keywords, fingerprint
from threedbutler.keywords import apply_spellings, keyword_list, rename_keyword
from threedbutler.library import Library
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
RACK = "9a1e0c6e-0000-4000-8000-000000002101"
STAND = "9a1e0c6e-0000-4000-8000-000000002102"
GROUP = "9a1e0c6e-0000-4000-8000-000000002103"
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e91"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e92"
LABEL = "auto-adopted"


def keywords_of(directory):
    return json.loads((directory / "3dbutler.json").read_text(encoding="utf-8"))["keywords"]


@pytest.fixture
def rack_client(config_dir, library):
    save_settings(config_dir, Settings(library, 8765))
    make_model(library, "Home/Kitchen/Lid rack", id=ID, keywords=["gift"])
    make_model(library, "Home/Desk organizer", keywords=["desk", "gridfnity"])
    make_model(library, "Garden/Hook", keywords=["gridfnity", "gridfinity"])
    return client_for(config_dir)


def change(rack_client, **data):
    """What the keyword panel sends (KWO-02)."""
    stamp = rack_client.get(f"/models/{ID}/keywords").json()["fingerprint"]
    return rack_client.post(f"/models/{ID}/keywords", data={"fingerprint": stamp, **data})


def stored(library, name):
    return json.loads((library / name / "3dbutler.json").read_text(encoding="utf-8"))["keywords"]


def rename(web, old, new):
    return web.post("/keywords/rename", data={"old": old, "new": new})


def messages(response):
    return [html.unescape(m) for m in re.findall(r'role="(?:status|alert)">([^<]+)</p>', response.text)]


def listed(response):
    """The Keywords page: keyword -> number of its models."""
    found = re.findall(r'<span class="chip keyword">([^<]*)</span>.*?<a href="/\?[^"]*">([^<]*)</a>', response.text, re.DOTALL)
    return {html.unescape(name): count for name, count in found}


@pytest.fixture
def rack_and_client(config_dir, library):
    rack = make_model(library, "Home/Lid rack", id=RACK, keywords=["gift", "Kitchen"], description="Holds lids.")
    make_model(library, "Home/Battery stand", id=STAND)
    make_group(library, "Workshop/Tools/Gear Kit", GROUP)
    make_model(library, "Workshop/Tools/Gear Kit/Core", keywords=["gears"])
    return client_for(config_dir, library), rack


def current(http, model_id=RACK):
    response = http.get(f"/models/{model_id}/keywords")
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def lib(library):
    make_model(library, "Home/Study/Cable Clip", keywords=["desk", "cable"],
               created_at="2026-01-03T00:00:00+00:00", updated_at="2026-02-01T00:00:00+00:00")
    make_model(library, "Home/Study/Pen Holder", keywords=["Desk"],
               created_at="2026-01-01T00:00:00+00:00", updated_at="2026-03-01T00:00:00+00:00")
    make_model(library, "Home/Kitchen/Lid rack",
               created_at="2026-01-02T00:00:00+00:00", updated_at="2026-01-02T00:00:00+00:00")
    make_model(library, "Replacements/Kitchen/Hinge")
    make_model(library, "Replacements/Spare Knob", keywords=["Kitchen"])
    make_model(library, "Node Panel", description="Tag reader with an ESP32",
               original_title="Badge Scanner", creator_name="Maker Joe")
    return Library(library)


def side_bar(response):
    nav = response.text.split('class="keyword-filter"')[1].split("</nav>")[0]
    return re.findall(r'class="chip( selected)?"\s+href="([^"]*)">(.*?) <span class="count">(\d+)', nav, re.DOTALL)


@pytest.fixture
def hook_web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("left.stl", "right.stl"), keywords=["wall"], description="Two hooks")
    for name in ("Cloud", "Rain"):
        make_model(library, f"Home/Shelf/{name}", keywords=["wall"])
    folder = put(make_group(library, "Home/Shelf", SHELF, description="Both"), "screw.stl")
    (folder / "notes.txt").write_text("x", encoding="utf-8")
    return client_for(config_dir, library, follow_redirects=False)


def remove(web, name):
    return web.post("/keywords/remove", data={"name": name})


# --- keywords of a model (KEY-01 to KEY-04a) ----------------------------------------------------------------

def test_apply_spellings_normalizes_and_uses_known_spelling():
    """KEY-02, KEY-03, KEY-04a AC-KEY-02."""
    assert apply_spellings(["DESK", " cable  clip ", "desk", ""], ["desk", "Gift"]) == ["desk", "cable clip"]
    assert apply_spellings(["gift"], ["Gift"]) == ["Gift"]


def test_any_number_of_keywords(library):
    """KEY-01."""
    model = make_model(library, "A", keywords=["old"])
    change_keywords(model, fingerprint(model), add=[f"k{i}" for i in range(30)])
    assert len(keywords_of(model)) == 31


def test_details_page_offers_suggestions(rack_client):
    """KEY-04 AC-KEY-03: all keywords in use are offered for autocomplete."""
    page = rack_client.get(f"/models/{ID}").text
    datalist = page[page.index('<datalist id="keyword-suggestions">'):]
    datalist = datalist[:datalist.index("</datalist>")]
    for keyword in ("desk", "gift", "gridfinity", "gridfnity"):
        assert f'<option value="{keyword}">' in datalist


def test_save_keywords(rack_client, library):
    """KEY-04: comma-separated; KEY-04a spelling."""
    assert change(rack_client, add="DESK, lamp, Gift").status_code == 200
    assert keywords_of(library / "Home" / "Kitchen" / "Lid rack") == ["gift", "desk", "lamp"]


def test_remove_all_keywords(rack_client, library):
    change(rack_client, remove="gift")
    assert keywords_of(library / "Home" / "Kitchen" / "Lid rack") == []


def test_details_page_shows_keywords_only_as_chips(rack_client):
    """TRL-05."""
    page = rack_client.get(f"/models/{ID}").text
    assert 'class="chip keyword"' in page and "category\"" not in "".join(re.findall(r'class="chip [^"]*"', page))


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


# --- in place (KWO-01, KWO-02, KWO-09) ----------------------------------------------------------------------

def test_get_returns_keywords_and_version(rack_and_client):
    """KWO-02: the panel starts from the stored keywords and the version they belong to (MOD-09)."""
    http, rack = rack_and_client
    data = current(http)
    assert data["keywords"] == ["gift", "Kitchen"]
    assert data["fingerprint"] == fingerprint(rack)


def test_add_saves_at_once(rack_and_client):
    """KWO-01, KWO-02 (Q-289); KEY-02, KEY-03: normalized, existing spelling, no duplicates; commas split."""
    http, rack = rack_and_client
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


def test_add_uses_the_library_spelling(rack_and_client):
    """KEY-04a: a keyword of another model keeps that model's spelling."""
    http, _ = rack_and_client
    data = current(http, STAND)
    response = http.post(f"/models/{STAND}/keywords", data={"fingerprint": data["fingerprint"], "add": "KITCHEN"})
    assert response.json()["keywords"] == ["Kitchen"]


def test_a_keyword_the_model_has_is_not_added_again(web, library):
    """AC-KEY-01: spaces around it and its case do not matter."""
    hook = make_model(library, "Hook", id=HOOK, keywords=["Desk"])
    answer = web.post(f"/models/{HOOK}/keywords", data={"fingerprint": fingerprint(hook), "add": "desk "})
    assert answer.status_code == 200 and answer.json()["keywords"] == ["Desk"]
    assert read_sidecar(hook).keywords == ["Desk"]


def test_remove_ignores_case(rack_and_client):
    """AC-KEY-05."""
    http, rack = rack_and_client
    data = current(http)
    response = http.post(f"/models/{RACK}/keywords", data={"fingerprint": data["fingerprint"], "remove": "GIFT"})
    assert response.status_code == 200
    assert response.json()["keywords"] == ["Kitchen"]
    assert read_sidecar(rack).keywords == ["Kitchen"]


def test_change_elsewhere_is_not_overwritten(rack_and_client):
    """AC-KEY-07 (KWO-02, MOD-09): a stale version changes nothing and returns the current keywords."""
    http, rack = rack_and_client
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


def test_unknown_model_and_group(rack_and_client):
    """KWO-09: groups have no keywords of their own."""
    http, _ = rack_and_client
    assert http.get("/models/nope/keywords").status_code == 404
    assert http.get(f"/models/{GROUP}/keywords").status_code == 404
    assert http.post(f"/models/{GROUP}/keywords", data={"fingerprint": "x", "add": "a"}).status_code == 404


def test_overview_shows_the_change(rack_and_client):
    """KWO-02: the overview's data follow the change (no rescan needed)."""
    http, _ = rack_and_client
    data = current(http)
    http.post(f"/models/{RACK}/keywords", data={"fingerprint": data["fingerprint"], "add": "pantry"})
    page = http.get("/").text
    assert ">pantry<" in page


@pytest.mark.parametrize("view", ["grid", "list"])
def test_overview_marks_editable_keywords(rack_and_client, view):
    """KWO-01, KWO-09, INE-13: models carry the address of their keywords; group cards do not; the keywords
    stay plain text in the page as sent (the script makes them a button)."""
    http, _ = rack_and_client
    page = http.get("/", params={"view": view}).text
    assert f'data-edit-keywords="/models/{RACK}/keywords" data-title="Lid rack"' in page
    assert f'data-edit-keywords="/models/{STAND}/keywords" data-title="Battery stand"' in page
    assert f"/models/{GROUP}/keywords" not in page
    assert "keywords-button" not in page
    assert re.search(r'<script src="/static/keyword-panel\.js(\?[^"]*)?" defer></script>', page)


def test_overview_offers_suggestions(rack_and_client):
    """KWO-01 with KEY-04: the suggestions are the library's keywords."""
    http, _ = rack_and_client
    page = http.get("/").text
    datalist = re.search(r'<datalist id="keyword-suggestions">(.*?)</datalist>', page, re.DOTALL).group(1)
    assert re.findall(r'<option value="([^"]*)">', datalist) == ["gears", "gift", "Kitchen"]


def test_details_page_marks_editable_keywords(rack_and_client):
    """INE-12: the keywords are marked for the panel; the category stays outside (TRL-05); the page has the
    script and the suggestions."""
    http, _ = rack_and_client
    page = http.get(f"/models/{RACK}").text
    block = re.search(r'<div class="card-keywords" data-edit-keywords="/models/' + RACK
                      + r'/keywords" data-title="Lid rack">(.*?)</div>', page, re.DOTALL)
    assert block, "no editable keywords on the details page"
    assert re.findall(r'<li class="chip keyword" title="keyword">([^<]*)</li>', block.group(1)) == ["gift", "Kitchen"]
    before = page[:block.start()]
    assert ">Home</div>" in before
    assert re.search(r'<script src="/static/keyword-panel\.js(\?[^"]*)?" defer></script>', page)
    assert '<datalist id="keyword-suggestions">' in page


def test_details_page_without_keywords_has_the_container(rack_and_client):
    """INE-12: a model without keywords still gets the place for "Add keywords"."""
    http, _ = rack_and_client
    page = http.get(f"/models/{STAND}").text
    assert f'data-edit-keywords="/models/{STAND}/keywords" data-title="Battery stand"></div>' in page


def test_group_keywords_say_why_they_are_not_editable(rack_and_client):
    """KWO-09, AC-KEY-10: a tooltip on a group's keywords; no panel."""
    http, _ = rack_and_client
    for view in ("grid", "list"):
        page = http.get(f"/?view={view}").text
        block = re.search(r'<div class="card-keywords small group-keywords"[^>]*>', page).group(0)
        assert 'title="Keywords of a group come from its members; edit them on the members\' pages."' in block
        assert "data-edit-keywords" not in block


# --- the Keywords page and the filter (KEY-05, TRL-12) ------------------------------------------------------

def test_keyword_list(library):
    """KEY-05; TRL-12, AC-CAT-07: no categories."""
    make_model(library, "Home/Kitchen/A", keywords=["gift"])
    make_model(library, "Home/B", keywords=["Gift", "desk"])
    make_model(library, "Garden/Kitchen/C")
    entries = [(e.name, e.count) for e in keyword_list(Library(library))]
    assert entries == [("desk", 1), ("gift", 2)]


def test_keywords_page(rack_client):
    page = rack_client.get("/keywords")
    assert page.status_code == 200
    assert "Home" not in page.text and "/?cat=" not in page.text  # TRL-12
    assert 'href="/?kw=gift"' in page.text
    assert page.text.count('name="old"') == 4  # rename forms for desk, gift, gridfinity, gridfnity only


def test_overview_links_to_keywords_page(rack_client):
    assert 'href="/keywords"' in rack_client.get("/").text


def test_overview_keyword_filter_has_no_categories(rack_client):
    """TRL-12: the overview's keyword filter lists ordinary keywords only."""
    nav = rack_client.get("/").text
    nav = nav[nav.index('class="keyword-filter"'):]
    nav = nav[:nav.index("</nav>")]
    assert "kw=Home" not in nav and "kw=gift" in nav


def test_keyword_counts_keep_first_spelling(lib):
    """OVR-05 (filter list); KEY-02 spelling rule."""
    assert lib.keyword_counts() == [("cable", 1), ("desk", 2), ("Kitchen", 1)]


def test_the_side_bar_counts_a_group_once(web, library):
    """AC-KEY-11, KEY-05, GRP-04."""
    make_model(library, "Home/Z", keywords=["wall"])
    for member in ("M1", "M2"):
        make_model(library, f"Home/Kit/{member}", keywords=["wall"])
    make_group(library, "Home/Kit", "9a1e0c6e-0000-4000-8000-000000000c01")
    assert [(name, count) for _, _, name, count in side_bar(web.get("/"))] == [("wall", "2")]
    assert listed(web.get("/keywords")) == {"wall": "3 models"}
    assert 'href="/?kw=wall">3 models</a>' in web.get("/keywords").text
    page = web.get("/?kw=wall")
    assert re.findall(r'class="title"[^>]*>([^<]*)<', page.text) == ["Kit", "Z"]
    assert [(name, count) for _, _, name, count in side_bar(page)] == [("wall", "2")]


@pytest.mark.parametrize("asked", ["Straße", "STRASSE"])
def test_a_chosen_keyword_can_be_chosen_off(web, library, asked):
    """AC-OVR-16, OVR-21: marked, and its link removes it, in any spelling; the other one stays."""
    make_model(library, "A", keywords=["Straße", "wall"])
    chips = side_bar(web.get("/", params={"kw": [asked, "wall"]}))
    assert [(bool(marked), name) for marked, _, name, _ in chips] == [(True, "Straße"), (True, "wall")]
    assert chips[0][1] == "/?kw=wall"


def test_keywords_page_renames_in_place(hook_web, library):
    """INE-25: click to rename, the number leads to the overview."""
    page = hook_web.get("/keywords").text
    assert '<a href="/?kw=wall">3 models</a>' in page and "<th>Rename</th>" not in page
    form = re.search(r'<form method="post" action="/keywords/rename".*?</form>', page, re.DOTALL).group(0)
    assert " hidden" in form.split(">")[0] and 'value="wall"' in form and "merges" in form
    assert hook_web.post("/keywords/rename", data={"old": "wall", "new": "metal"}).status_code == 200
    assert json.loads((library / "Home/Hook/3dbutler.json").read_text(encoding="utf-8"))["keywords"] == ["metal"]


# --- renaming and merging (KEY-06, KEY-07) ------------------------------------------------------------------

def test_rename_keyword(library):
    """KEY-06 AC-KEY-12."""
    dirs = [make_model(library, f"M{i}", keywords=["gridfnity", "other"]) for i in range(5)]
    untouched = make_model(library, "X", keywords=["other"])
    before = snapshot(untouched)
    changed = rename_keyword(Library(library), "GRIDFNITY", "gridfinity")
    assert sorted(changed) == sorted(dirs)
    assert all(keywords_of(d) == ["gridfinity", "other"] for d in dirs)
    assert snapshot(untouched) == before


def test_rename_spelling_only(library):
    model = make_model(library, "A", keywords=["desk"])
    assert rename_keyword(Library(library), "desk", "Desk") == [model]
    assert keywords_of(model) == ["Desk"]


def test_merge_keywords(library):
    """KEY-07 AC-KEY-13."""
    a = make_model(library, "A", keywords=["gridfnity", "x", "gridfinity"])
    b = make_model(library, "B", keywords=["gridfnity"])
    assert len(rename_keyword(Library(library), "gridfnity", "gridfinity")) == 2
    assert keywords_of(a) == ["gridfinity", "x"]
    assert keywords_of(b) == ["gridfinity"]


def test_rename_updates_timestamp_and_keeps_fields(library):
    model = make_model(library, "A", keywords=["a"], custom_field="kept")
    rename_keyword(Library(library), "a", "b")
    data = json.loads((model / "3dbutler.json").read_text(encoding="utf-8"))
    assert data["custom_field"] == "kept" and data["updated_at"] != "2026-01-01T00:00:00+00:00"


def test_rename_to_empty_is_refused(library):
    make_model(library, "A", keywords=["a"])
    with pytest.raises(ValueError):
        rename_keyword(Library(library), "a", "  ")


def test_rename_via_page(rack_client, library):
    """KEY-06, KEY-07 AC-KEY-13 through the web page; the result is reported."""
    response = rack_client.post("/keywords/rename", data={"old": "gridfnity", "new": "gridfinity"})
    assert response.status_code == 200
    assert "2 models" in response.text
    assert keywords_of(library / "Garden" / "Hook") == ["gridfinity"]
    assert 'href="/?kw=gridfnity"' not in response.text
    assert 'id="model-count">2 models<' in rack_client.get("/", params={"kw": "gridfinity"}).text


def test_rename_via_page_refuses_empty(rack_client):
    response = rack_client.post("/keywords/rename", data={"old": "gift", "new": " "})
    assert response.status_code == 400


def test_rename_refuses_foreign_origin(rack_client, library):
    before = snapshot(library)
    response = rack_client.post("/keywords/rename", data={"old": "gift", "new": "x"}, headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert snapshot(library) == before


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


# --- removing (KEY-10) --------------------------------------------------------------------------------------

def test_remove_keyword_from_all_models(client, library):
    """AC-KEY-14."""
    models = [make_model(library, f"Home/M{i}", keywords=[LABEL, "desk"]) for i in range(3)]
    page = client.get("/keywords").text
    assert 'data-confirm="Remove “auto-adopted” from 3 models?' in page
    response = client.post("/keywords/remove", data={"name": LABEL})
    assert response.status_code == 200
    assert "Removed “auto-adopted” from 3 models." in response.text
    assert all(sidecar(m)["keywords"] == ["desk"] for m in models)
    assert ">auto-adopted<" not in client.get("/keywords").text


def test_remove_keyword_not_offered_for_categories(client, library):
    """KEY-10, TRL-12."""
    make_model(library, "Home/Shelf", keywords=["desk"])
    page = client.get("/keywords").text
    assert page.count('action="/keywords/remove"') == 1
    response = client.post("/keywords/remove", data={"name": "Home"})
    assert response.status_code == 400
    assert (library / "Home" / "Shelf").is_dir()


def test_remove_keyword_ignores_case(client, library):
    model = make_model(library, "Home/Shelf", keywords=["Auto-Adopted"])
    client.post("/keywords/remove", data={"name": LABEL})
    assert sidecar(model)["keywords"] == []


# --- what is reported (KEY-11) ------------------------------------------------------------------------------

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
