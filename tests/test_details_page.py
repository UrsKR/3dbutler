"""Details pages and editing (specs/areas/details.md): the corrections of version 1.4.7 (Q-449 to Q-456)."""

import json
import re
import shutil

import pytest
from conftest import STL_BYTES, make_model
from fastapi.testclient import TestClient

from threedbutler import splitting
from threedbutler.settings import Settings, save_settings
from threedbutler.sidecar import read_sidecar
from threedbutler.web.app import create_app

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e81"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e82"
PAGE = f"/models/{HOOK}"
CHANGE = {"creator_name": "Ann", "title": "Pot", "source_urls": "https://example.org/a"}


@pytest.fixture
def web(library, config_dir):
    save_settings(config_dir, Settings(library_root=library))
    return TestClient(create_app(config_dir, cache_dir=config_dir / "cache"), base_url="http://127.0.0.1:8765")


def stamp(web, field="creator_name"):
    return web.get(f"{PAGE}/fields/{field}").json()["fingerprint"]


def save(web, field, value):
    return web.post(f"{PAGE}/fields/{field}", data={"value": value, "fingerprint": stamp(web, field)})


def test_a_malformed_source_link_is_text(web, library):
    """AC-DET-05."""
    links = ["http://[x", "javascript:alert(1)", "https://example.org/a"]
    make_model(library, "Hook", id=HOOK, license="SDFL", source_urls=links)
    response = web.get(PAGE)
    assert response.status_code == 200
    links = response.text.split('<dd data-field="source_urls">')[1].split("</dd>")[0]
    assert "<div>http://[x</div>" in links and "<div>javascript:alert(1)</div>" in links
    assert re.findall('href="([^"]*)"', links) == ["https://example.org/a"]


def test_a_malformed_source_link_is_refused_by_name(web, library):
    """AC-DET-05."""
    directory = make_model(library, "Hook", id=HOOK)
    response = save(web, "source_urls", "https://example.org/a\nhttp://[x")
    assert response.status_code == 400
    assert response.json()["error"].endswith("Not accepted: http://[x")
    assert read_sidecar(directory).source_urls == []


@pytest.mark.parametrize(("link", "button"), [
    ("https://www.printables.com/model/1", "/license-buttons/standard-license/P.svg"),
    ("https://3d.example/x", "/license-buttons/standard-license/3.svg"),
    ("https://ärzte.example/x", "/static/standard-license.svg")])
def test_the_initial_of_the_foundry(web, library, link, button):
    """AC-DET-31: every button that is shown exists."""
    make_model(library, "Hook", id=HOOK, license="SDFL", source_urls=[link])
    assert f'src="{button}"' in web.get(PAGE).text
    assert web.get(button).status_code == 200


def test_keywords_tell_the_time_of_the_change(web, library):
    """AC-DET-03: the answer has the time as the page shows it."""
    directory = make_model(library, "Hook", id=HOOK)
    answer = web.get(f"{PAGE}/keywords").json()
    changed = web.post(f"{PAGE}/keywords", data={"add": "wall", "fingerprint": answer["fingerprint"]}).json()["changed"]
    assert changed != answer["changed"] and read_sidecar(directory).keywords == ["wall"]
    assert f"<dd data-changed>{changed}</dd>" in web.get(PAGE).text


@pytest.mark.parametrize("field", CHANGE)
def test_the_reason_if_the_folder_is_gone(web, library, field):
    """INE-34, before the panel is open and after it."""
    directory = make_model(library, "Hook", id=HOOK)
    fingerprint = stamp(web)
    shutil.move(directory, library.parent / "elsewhere")
    gone = "The folder “Hook” is no longer there. Rescan the library."
    for response in (web.get(f"{PAGE}/fields/{field}"),
                     web.post(f"{PAGE}/fields/{field}", data={"value": CHANGE[field], "fingerprint": fingerprint})):
        assert response.status_code == 500 and response.json()["error"].endswith(gone)


@pytest.mark.parametrize("field", CHANGE)
def test_the_reason_if_the_record_is_damaged(web, library, field):
    directory = make_model(library, "Hook", id=HOOK)
    web.get(PAGE)
    (directory / "3dbutler.json").write_text("{broken", encoding="utf-8")
    response = web.get(f"{PAGE}/fields/{field}")
    assert response.status_code == 500 and "The record cannot be read" in response.json()["error"]


def test_the_reason_if_a_field_cannot_be_written(web, library, monkeypatch):
    directory = make_model(library, "Hook", id=HOOK)

    def refuse(*args):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr("threedbutler.editing.write_record", refuse)
    response = save(web, "creator_name", "Ann")
    assert response.status_code == 500
    assert response.json()["error"] == "The change could not be saved: Permission denied"
    assert read_sidecar(directory).creator_name is None


def test_the_reason_if_keywords_cannot_be_saved_or_read(web, library, monkeypatch):
    directory = make_model(library, "Hook", id=HOOK)
    fingerprint = web.get(f"{PAGE}/keywords").json()["fingerprint"]

    def refuse(*args):
        raise PermissionError(13, "Permission denied")
    with monkeypatch.context() as patch:
        patch.setattr("threedbutler.editing.write_sidecar", refuse)
        response = web.post(f"{PAGE}/keywords", data={"add": "wall", "fingerprint": fingerprint})
    assert (response.status_code, response.json()["error"]) == (500, "The change could not be saved: Permission denied")
    shutil.move(directory, library.parent / "elsewhere")
    for response in (web.get(f"{PAGE}/keywords"),
                     web.post(f"{PAGE}/keywords", data={"add": "wall", "fingerprint": fingerprint})):
        assert response.status_code == 500 and "is no longer there" in response.json()["error"]


def test_the_reason_in_the_dialog_for_renaming(web, library):
    """The folder is moved away while the dialog is open."""
    directory = make_model(library, "Hook", id=HOOK)
    data = {"title": "Pot", "fingerprint": stamp(web, "title")}
    shutil.move(directory, library.parent / "elsewhere")
    for response in (web.get(f"{PAGE}/rename", params=data), web.post(f"{PAGE}/rename", data=data)):
        assert "The folder “Hook” is no longer there." in response.text and "Rename and save" not in response.text


def parts(library):
    return make_model(library, "Hook", id=HOOK, files=("a.stl", "b.stl", "c.FCStd"),
                      file_info={"a.stl": {"part_name": "body"}, "b.stl": {"part_name": "lid"}})


def test_choosing_a_thumbnail_keeps_the_grouping(web, library):
    """AC-DET-14: with the form of the page, also back to the automatic choice."""
    parts(library)
    for address, label in ((f"{PAGE}?group=part&preview=b.stl", "Use b.stl as thumbnail"),
                           (f"{PAGE}?group=part&preview=b.stl", "Choose the thumbnail automatically")):
        page = web.get(address).text
        form = next(f for f in re.findall(r"<form.*?</form>", page, re.DOTALL) if f'aria-label="{label}' in f)
        data = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">', form))
        response = web.post(f"{PAGE}/thumbnail-file", data=data, follow_redirects=False)
        assert response.headers["location"] == f"{PAGE}?preview=b.stl&group=part"
    assert "group=" not in web.post(f"{PAGE}/thumbnail-file", data={"name": "b.stl"}, follow_redirects=False).headers["location"]


def test_changing_the_grouping_keeps_the_file_in_the_view(web, library):
    """AC-DET-14."""
    parts(library)
    choice = web.get(f"{PAGE}?group=part&preview=b.stl").text.split('class="group-choice"')[1].split("</nav>")[0]
    assert re.findall('href="([^"]*)"', choice) == ["?group=type&amp;preview=b.stl", "?group=part&amp;preview=b.stl"]


@pytest.mark.parametrize("name", ["model", "group"])
def test_an_automatic_thumbnail_is_called_so(web, library, name):
    """AC-DET-02."""
    make_model(library, "Shelf/Hook", id=HOOK)
    (library / "Shelf/frame.stl").write_bytes(STL_BYTES)
    (library / "Shelf/3dbutler-group.json").write_text(json.dumps({
        "schema_version": 1, "id": SHELF, "title": "Shelf", "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00"}), encoding="utf-8")
    page = web.get(PAGE if name == "model" else f"/groups/{SHELF}").text
    assert '<dt>Thumbnail file</dt><dd><span class="unset">automatic</span></dd>' in page


def test_several_spaces_become_one(web, library):
    """AC-DET-16: in creator and title; nothing is renamed if only spaces were added."""
    directory = make_model(library, "Hook", id=HOOK)
    assert save(web, "creator_name", " Maker   Max ").status_code == 200
    assert read_sidecar(directory).creator_name == "Maker Max"
    assert save(web, "title", "  Hook ").json() == {"saved": True}
    assert save(web, "title", " Wall   hook ").json()["preview"].startswith(f"{PAGE}/rename?title=Wall+hook&")
    data = {"title": "Wall   hook", "fingerprint": stamp(web, "title")}
    signature = re.search('name="signature" value="([^"]*)"', web.get(f"{PAGE}/rename", params=data).text)[1]
    assert web.post(f"{PAGE}/rename", data=data | {"signature": signature}, follow_redirects=False).status_code == 303
    assert read_sidecar(library / "Wall hook").title == "Wall hook"


def test_line_breaks_and_spaces_stay_in_the_description(web, library):
    directory = make_model(library, "Hook", id=HOOK)
    save(web, "description", "a   b\n\nc")
    assert read_sidecar(directory).description == "a   b\n\nc"


def test_a_new_group_and_split_models_have_no_double_spaces(web, library):
    """AC-DET-16: wherever a title is entered."""
    directory = make_model(library, "Hook", id=HOOK, files=("a.stl", "b.stl"))
    split = splitting.propose_split(directory)
    split.models[0].title = " Big   hook "
    splitting.split_model(directory, split, splitting.stamp(directory))
    assert read_sidecar(library / "Hook/Big hook").title == "Big hook"
    model = read_sidecar(library / "Hook/Big hook").id
    web.post("/rescan")
    web.post(f"/models/{model}/group", data={"target": "new-group", "group_title": "Wall   hooks"})
    assert json.loads((library / "Hook/Wall hooks/3dbutler-group.json").read_text(encoding="utf-8"))["title"] == "Wall hooks"
