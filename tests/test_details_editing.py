"""Editing the details of a model and of a group (specs/areas/details.md, DET-05, DET-05b, INE-08)."""

import json
import re
import shutil

import pytest
from conftest import client_for, make_group, make_model, put, save_field, sidecar, snapshot

from threedbutler import splitting
from threedbutler.editing import InvalidSourceLinks, change_field, fingerprint
from threedbutler.library import Library
from threedbutler.sidecar import read_sidecar

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
CHANGES = {"description": "Printed in PETG.\nNeeds screws.", "source_urls": "https://example.org/a\n\nhttps://example.org/b\n",
           "creator_name": "Maker Max", "license": "CC BY 4.0"}
HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e71"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e72"
CLOUD = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e73"
PAGE = f"/models/{HOOK}"
ADDRESSES = [f"/models/{HOOK}", f"/groups/{SHELF}"]


@pytest.fixture
def model(library):
    return make_model(library, "Home/Lid rack", id=ID, keywords=["kitchen"], custom_field="kept",
                      original_title="Old", license="CC0")


def save_fields(directory, **fields):
    for field, value in fields.items():
        change_field(directory, fingerprint(directory), field, value)


@pytest.fixture
def rack_client(config_dir, library, model):
    return client_for(config_dir, library)


@pytest.fixture
def web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, keywords=["wall"], license="CC BY 4.0", description="Holds.")
    make_group(library, "Home/Shelf", SHELF)
    make_model(library, "Home/Shelf/Cloud", id=CLOUD)
    return client_for(config_dir, library, follow_redirects=False)


def change(web, address, value):
    stamp = web.get(address).json()["fingerprint"]
    return web.post(address, data={"value": value, "fingerprint": stamp})


def stamp(client, field="creator_name"):
    return client.get(f"{PAGE}/fields/{field}").json()["fingerprint"]


def save(client, field, value):
    return client.post(f"{PAGE}/fields/{field}", data={"value": value, "fingerprint": stamp(client, field)})


@pytest.fixture
def rename_web(config_dir, library):
    make_model(library, "Home/Hook", id=HOOK, files=("Hook.stl", "Hook.pdf"))
    make_model(library, "Home/Taken", files=("Taken.stl",))
    make_model(library, "Home/Shelf/Cloud", id=CLOUD, files=("Cloud.stl",))
    put(make_group(library, "Home/Shelf", SHELF), "Shelf.stl")
    return client_for(config_dir, library, follow_redirects=False)


def ask(rename_web, address, title):
    """What the panel does: the stored title, then the typed one."""
    offered = rename_web.get(f"{address}/fields/title").json()
    return rename_web.post(f"{address}/fields/title", data={"value": title, "fingerprint": offered["fingerprint"]})


def form_of(page):
    return dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">', page))


# --- the fields (DET-05, DET-05b) ---------------------------------------------------------------------------

def test_update_saves_fields(model):
    """DET-05."""
    save_fields(model, **CHANGES)
    data = sidecar(model)
    assert data["description"] == "Printed in PETG.\nNeeds screws."
    assert data["source_urls"] == ["https://example.org/a", "https://example.org/b"]
    assert (data["creator_name"], data["license"]) == ("Maker Max", "CC BY 4.0")
    assert data["original_title"] == "Old"  # not shown, kept untouched (MOD-07)


def test_empty_values_are_cleared(model):
    save_fields(model, description="  ", source_urls="", creator_name="", license="")
    data = sidecar(model)
    assert data["description"] == "" and data["source_urls"] == []
    assert data["creator_name"] is None and data["license"] is None


def test_duplicate_source_links_are_merged(model):
    save_fields(model, source_urls="https://a.org\nhttps://a.org\n")
    assert sidecar(model)["source_urls"] == ["https://a.org"]


def test_invalid_source_links_save_nothing(model):
    """DET-05b AC-EDT-05."""
    before = snapshot(model)
    with pytest.raises(InvalidSourceLinks) as error:
        save_fields(model, source_urls="https://ok.org\nftp://example.org/x\nnot a link")
    assert error.value.entries == ["ftp://example.org/x", "not a link"]
    assert "ftp://example.org/x" in str(error.value)
    assert snapshot(model) == before


def test_library_add_replaces_existing_entry(model, library):
    """The index shows the saved values without a full rescan (as ADD-47)."""
    index = Library(library)
    save_fields(model, **CHANGES)
    entry = index.add(model)
    assert len(index.models) == 1
    assert index.get(ID) is entry and entry.record.creator_name == "Maker Max"


def test_a_saved_field_is_shown_and_found(rack_client, model):
    """DET-05: saved, shown on the details page, overview updated."""
    assert save_field(rack_client, f"/models/{ID}", "creator_name", "Maker Max").json() == {"saved": True}
    assert "Maker Max" in rack_client.get(f"/models/{ID}").text
    assert 'id="model-count">1 model<' in rack_client.get("/", params={"q": "maker max"}).text


@pytest.mark.parametrize(("field", "typed", "stored"), [
    ("creator_name", " Maker Max ", "Maker Max"), ("creator_name", "", None), ("license", "CC0 1.0", "CC0 1.0"),
    ("source_urls", "https://example.org/a\n\nhttps://example.org/b", ["https://example.org/a", "https://example.org/b"]),
    ("description", "Two\nlines\n", "Two\nlines")])
def test_one_field_is_saved(web, library, field, typed, stored):
    """AC-DET-15 (DET-05, INE-07): only the edited field and the time of the change differ."""
    directory = library / "Home" / "Hook"
    record = read_sidecar(directory)
    record.creator_name = "Somebody"
    from threedbutler.sidecar import write_sidecar
    write_sidecar(directory, record)
    before = sidecar(directory)
    assert change(web, f"/models/{HOOK}/fields/{field}", typed).status_code == 200
    after = sidecar(directory)
    assert after.pop(field, None) == stored
    before.pop(field, None)
    assert after.pop("updated_at") != before.pop("updated_at")
    assert after == before


def test_a_wrong_source_link(web, library):
    """DET-05b, AC-EDT-05."""
    before = sidecar(library / "Home" / "Hook")
    answer = change(web, f"/models/{HOOK}/fields/source_urls", "https://example.org/x\nftp://example.org/x")
    assert answer.status_code == 400 and "ftp://example.org/x" in answer.json()["error"]
    assert sidecar(library / "Home" / "Hook") == before


def test_a_malformed_source_link_is_refused_by_name(client, library):
    """AC-DET-05."""
    directory = make_model(library, "Hook", id=HOOK)
    response = save(client, "source_urls", "https://example.org/a\nhttp://[x")
    assert response.status_code == 400
    assert response.json()["error"].endswith("Not accepted: http://[x")
    assert read_sidecar(directory).source_urls == []


def test_a_group_has_only_its_description(web, library):
    """DET-05: a group has only its title and its description."""
    assert change(web, f"/groups/{SHELF}/fields/description", "Hooks and a cloud.").status_code == 200
    assert sidecar(library / "Home" / "Shelf", "3dbutler-group.json")["description"] == "Hooks and a cloud."
    assert ">Hooks and a cloud.</div>" in web.get(f"/groups/{SHELF}").text
    assert web.get(f"/groups/{SHELF}/fields/license").status_code == 404


def test_keywords_tell_the_time_of_the_change(client, library):
    """AC-DET-03: the answer has the time as the page shows it."""
    directory = make_model(library, "Hook", id=HOOK)
    answer = client.get(f"{PAGE}/keywords").json()
    changed = client.post(f"{PAGE}/keywords", data={"add": "wall", "fingerprint": answer["fingerprint"]}).json()["changed"]
    assert changed != answer["changed"] and read_sidecar(directory).keywords == ["wall"]
    assert f"<dd data-changed>{changed}</dd>" in client.get(PAGE).text


# --- spaces (MOD-02) ----------------------------------------------------------------------------------------

def test_several_spaces_become_one(client, library):
    """AC-DET-16: in creator and title; nothing is renamed if only spaces were added."""
    directory = make_model(library, "Hook", id=HOOK)
    assert save(client, "creator_name", " Maker   Max ").status_code == 200
    assert read_sidecar(directory).creator_name == "Maker Max"
    assert save(client, "title", "  Hook ").json() == {"saved": True}
    assert save(client, "title", " Wall   hook ").json()["preview"].startswith(f"{PAGE}/rename?title=Wall+hook&")
    data = {"title": "Wall   hook", "fingerprint": stamp(client, "title")}
    signature = re.search('name="signature" value="([^"]*)"', client.get(f"{PAGE}/rename", params=data).text)[1]
    assert client.post(f"{PAGE}/rename", data=data | {"signature": signature}, follow_redirects=False).status_code == 303
    assert read_sidecar(library / "Wall hook").title == "Wall hook"


def test_line_breaks_and_spaces_stay_in_the_description(client, library):
    directory = make_model(library, "Hook", id=HOOK)
    save(client, "description", "a   b\n\nc")
    assert read_sidecar(directory).description == "a   b\n\nc"


def test_a_new_group_and_split_models_have_no_double_spaces(client, library):
    """AC-DET-16: wherever a title is entered."""
    directory = make_model(library, "Hook", id=HOOK, files=("a.stl", "b.stl"))
    split = splitting.propose_split(directory)
    split.models[0].title = " Big   hook "
    splitting.split_model(directory, split, splitting.stamp(directory))
    assert read_sidecar(library / "Hook/Big hook").title == "Big hook"
    model = read_sidecar(library / "Hook/Big hook").id
    client.post("/rescan")
    client.post(f"/models/{model}/group", data={"target": "new-group", "group_title": "Wall   hooks"})
    assert json.loads((library / "Hook/Wall hooks/3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Wall hooks"


# --- a new title (INE-08) -----------------------------------------------------------------------------------

def test_the_stored_title_is_offered(rename_web):
    assert [rename_web.get(f"{a}/fields/title").json()["value"] for a in ADDRESSES] == ["Hook", "Shelf"]


def test_a_rename_is_previewed_first(rename_web, library):
    """AC-DET-18: nothing is changed before the preview is confirmed."""
    before = snapshot(library)
    address = ask(rename_web, ADDRESSES[0], " Wall hook ").json()["preview"]
    page = rename_web.get(address).text
    assert "Folder Wall hook" in page and "Wall hook.stl" in page and "Wall hook.pdf" in page
    assert snapshot(library) == before
    answer = rename_web.post(f"{ADDRESSES[0]}/rename", data=form_of(page), headers={"X-Dialog": "1"})
    assert answer.status_code == 204 and answer.headers["x-location"] == ADDRESSES[0]
    folder = library / "Home" / "Wall hook"
    assert sorted(p.name for p in folder.iterdir()) == ["3dbutler.json", "Wall hook.pdf", "Wall hook.stl"]
    assert "<h1>Wall hook</h1>" in rename_web.get(ADDRESSES[0]).text


def test_a_group_and_its_members(rename_web, library):
    """INE-08, LIB-14a: the members keep their names."""
    page = rename_web.get(ask(rename_web, ADDRESSES[1], "Rack").json()["preview"]).text
    rename_web.post(f"{ADDRESSES[1]}/rename", data=form_of(page))
    assert (library / "Home/Rack/Rack.stl").is_file() and (library / "Home/Rack/Cloud/Cloud.stl").is_file()
    assert "<h1>Rack</h1>" in rename_web.get(ADDRESSES[1]).text


def test_no_preview_when_no_name_changes(rename_web, library):
    """A title that differs only in what a folder name cannot hold."""
    page = rename_web.get(ask(rename_web, ADDRESSES[0], "Hook-1").json()["preview"]).text
    rename_web.post(f"{ADDRESSES[0]}/rename", data=form_of(page))
    before = snapshot(library / "Home" / "Hook-1")
    assert ask(rename_web, ADDRESSES[0], "Hook:1").json() == {"saved": True}
    after = snapshot(library / "Home" / "Hook-1")
    before.pop("3dbutler.json"), after.pop("3dbutler.json")
    assert after == before and "<h1>Hook:1</h1>" in rename_web.get(ADDRESSES[0]).text


def test_the_same_title_changes_nothing(rename_web, library):
    before = snapshot(library)
    assert ask(rename_web, ADDRESSES[0], "Hook").json() == {"saved": True} and snapshot(library) == before


@pytest.mark.parametrize("address", ADDRESSES)
@pytest.mark.parametrize("title", ["", "  ", "..."])
def test_a_name_is_needed(rename_web, library, address, title):
    """MOD-02; a name of which nothing is left for the folder."""
    before = snapshot(library)
    answer = ask(rename_web, address, title)
    assert answer.status_code == 400 and answer.json()["error"] and snapshot(library) == before


def test_a_conflict_of_names(rename_web, library):
    """AC-DET-19."""
    before = snapshot(library)
    page = rename_web.get(ask(rename_web, ADDRESSES[0], "Taken").json()["preview"]).text
    assert "already exists" in page and "Rename and save" not in page
    forced = {"title": "Taken", "fingerprint": rename_web.get(f"{ADDRESSES[0]}/fields/title").json()["fingerprint"],
              "signature": "x"}
    assert "already exists" in rename_web.post(f"{ADDRESSES[0]}/rename", data=forced).text
    assert snapshot(library) == before


def test_a_title_changed_elsewhere(rename_web, library):
    """MOD-09: in the panel and in the preview."""
    offered = rename_web.get(f"{ADDRESSES[0]}/fields/title").json()["fingerprint"]
    page = rename_web.get(ask(rename_web, ADDRESSES[0], "Wall hook").json()["preview"]).text
    path = library / "Home/Hook/3dbutler.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"title"', '"license": "CC0", "title"'), encoding="utf-8")
    answer = rename_web.post(f"{ADDRESSES[0]}/fields/title", data={"value": "Wall hook", "fingerprint": offered})
    assert answer.status_code == 409
    answer = rename_web.post(f"{ADDRESSES[0]}/rename", data=form_of(page))
    assert answer.status_code == 409 and "Nothing was" in answer.text and (library / "Home/Hook/Hook.stl").is_file()


def test_other_files_than_previewed(rename_web, library):
    """LIB-14a, INE-08: only what was shown is carried out; otherwise the new preview is shown."""
    page = rename_web.get(ask(rename_web, ADDRESSES[0], "Wall hook").json()["preview"]).text
    (library / "Home/Hook/Hook.3mf").write_bytes(b"x")
    answer = rename_web.post(f"{ADDRESSES[0]}/rename", data=form_of(page))
    assert answer.status_code == 200 and "Wall hook.3mf" in answer.text and (library / "Home/Hook/Hook.stl").is_file()
    assert rename_web.post(f"{ADDRESSES[0]}/rename", data=form_of(answer.text)).status_code == 303
    assert (library / "Home/Wall hook/Wall hook.3mf").is_file()


def test_unknown_entries(rename_web):
    assert rename_web.get("/models/none/rename?title=x").status_code == 404
    assert rename_web.post("/groups/none/rename", data={"title": "x"}).status_code == 404
    assert rename_web.get(f"/other/{HOOK}/rename?title=x").status_code == 404


def test_the_reason_in_the_dialog_for_renaming(client, library):
    """The folder is moved away while the dialog is open."""
    directory = make_model(library, "Hook", id=HOOK)
    data = {"title": "Pot", "fingerprint": stamp(client, "title")}
    shutil.move(directory, library.parent / "elsewhere")
    for response in (client.get(f"{PAGE}/rename", params=data), client.post(f"{PAGE}/rename", data=data)):
        assert "The folder “Hook” is no longer there." in response.text and "Rename and save" not in response.text
