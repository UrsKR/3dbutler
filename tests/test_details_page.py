"""Details pages and editing (specs/areas/details.md): the corrections of version 1.4.7 (Q-449 to Q-456)."""

import json
import re
import shutil

import pytest
from conftest import STL_BYTES, make_group, make_model

from threedbutler import splitting
from threedbutler.sidecar import read_sidecar

HOOK = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e81"
SHELF = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e82"
PAGE = f"/models/{HOOK}"
CHANGE = {"creator_name": "Ann", "title": "Pot", "source_urls": "https://example.org/a"}


def stamp(client, field="creator_name"):
    return client.get(f"{PAGE}/fields/{field}").json()["fingerprint"]


def save(client, field, value):
    return client.post(f"{PAGE}/fields/{field}", data={"value": value, "fingerprint": stamp(client, field)})


def test_a_malformed_source_link_is_text(client, library):
    """AC-DET-05."""
    links = ["http://[x", "javascript:alert(1)", "https://example.org/a"]
    make_model(library, "Hook", id=HOOK, license="SDFL", source_urls=links)
    response = client.get(PAGE)
    assert response.status_code == 200
    links = response.text.split('<dd data-field="source_urls">')[1].split("</dd>")[0]
    assert "<div>http://[x</div>" in links and "<div>javascript:alert(1)</div>" in links
    assert re.findall('href="([^"]*)"', links) == ["https://example.org/a"]


def test_a_malformed_source_link_is_refused_by_name(client, library):
    """AC-DET-05."""
    directory = make_model(library, "Hook", id=HOOK)
    response = save(client, "source_urls", "https://example.org/a\nhttp://[x")
    assert response.status_code == 400
    assert response.json()["error"].endswith("Not accepted: http://[x")
    assert read_sidecar(directory).source_urls == []


@pytest.mark.parametrize(("link", "button"), [
    ("https://www.printables.com/model/1", "/license-buttons/standard-license/P.svg"),
    ("https://3d.example/x", "/license-buttons/standard-license/3.svg"),
    ("https://ärzte.example/x", "/static/standard-license.svg")])
def test_the_initial_of_the_foundry(client, library, link, button):
    """AC-DET-31: every button that is shown exists."""
    make_model(library, "Hook", id=HOOK, license="SDFL", source_urls=[link])
    assert f'src="{button}"' in client.get(PAGE).text
    assert client.get(button).status_code == 200


def test_keywords_tell_the_time_of_the_change(client, library):
    """AC-DET-03: the answer has the time as the page shows it."""
    directory = make_model(library, "Hook", id=HOOK)
    answer = client.get(f"{PAGE}/keywords").json()
    changed = client.post(f"{PAGE}/keywords", data={"add": "wall", "fingerprint": answer["fingerprint"]}).json()["changed"]
    assert changed != answer["changed"] and read_sidecar(directory).keywords == ["wall"]
    assert f"<dd data-changed>{changed}</dd>" in client.get(PAGE).text


@pytest.mark.parametrize("field", CHANGE)
def test_the_reason_if_the_folder_is_gone(client, library, field):
    """INE-34, before the panel is open and after it."""
    directory = make_model(library, "Hook", id=HOOK)
    fingerprint = stamp(client)
    shutil.move(directory, library.parent / "elsewhere")
    gone = "The folder “Hook” is no longer there. Rescan the library."
    for response in (client.get(f"{PAGE}/fields/{field}"),
                     client.post(f"{PAGE}/fields/{field}", data={"value": CHANGE[field], "fingerprint": fingerprint})):
        assert response.status_code == 500 and response.json()["error"].endswith(gone)


@pytest.mark.parametrize("field", CHANGE)
def test_the_reason_if_the_record_is_damaged(client, library, field):
    directory = make_model(library, "Hook", id=HOOK)
    client.get(PAGE)
    (directory / "3dbutler.json").write_text("{broken", encoding="utf-8")
    response = client.get(f"{PAGE}/fields/{field}")
    assert response.status_code == 500 and "The record cannot be read" in response.json()["error"]


def test_the_reason_if_a_field_cannot_be_written(client, library, monkeypatch):
    directory = make_model(library, "Hook", id=HOOK)

    def refuse(*args):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr("threedbutler.editing.write_record", refuse)
    response = save(client, "creator_name", "Ann")
    assert response.status_code == 500
    assert response.json()["error"] == "The change could not be saved: Permission denied"
    assert read_sidecar(directory).creator_name is None


def test_the_reason_if_keywords_cannot_be_saved_or_read(client, library, monkeypatch):
    directory = make_model(library, "Hook", id=HOOK)
    fingerprint = client.get(f"{PAGE}/keywords").json()["fingerprint"]

    def refuse(*args):
        raise PermissionError(13, "Permission denied")
    with monkeypatch.context() as patch:
        patch.setattr("threedbutler.editing.write_sidecar", refuse)
        response = client.post(f"{PAGE}/keywords", data={"add": "wall", "fingerprint": fingerprint})
    assert (response.status_code, response.json()["error"]) == (500, "The change could not be saved: Permission denied")
    shutil.move(directory, library.parent / "elsewhere")
    for response in (client.get(f"{PAGE}/keywords"),
                     client.post(f"{PAGE}/keywords", data={"add": "wall", "fingerprint": fingerprint})):
        assert response.status_code == 500 and "is no longer there" in response.json()["error"]


def test_the_reason_in_the_dialog_for_renaming(client, library):
    """The folder is moved away while the dialog is open."""
    directory = make_model(library, "Hook", id=HOOK)
    data = {"title": "Pot", "fingerprint": stamp(client, "title")}
    shutil.move(directory, library.parent / "elsewhere")
    for response in (client.get(f"{PAGE}/rename", params=data), client.post(f"{PAGE}/rename", data=data)):
        assert "The folder “Hook” is no longer there." in response.text and "Rename and save" not in response.text


def parts(library):
    return make_model(library, "Hook", id=HOOK, files=("a.stl", "b.stl", "c.FCStd"),
                      file_info={"a.stl": {"part_name": "body"}, "b.stl": {"part_name": "lid"}})


def test_choosing_a_thumbnail_keeps_the_grouping(client, library):
    """AC-DET-14: with the form of the page, also back to the automatic choice."""
    parts(library)
    for address, label in ((f"{PAGE}?group=part&preview=b.stl", "Use b.stl as thumbnail"),
                           (f"{PAGE}?group=part&preview=b.stl", "Choose the thumbnail automatically")):
        page = client.get(address).text
        form = next(f for f in re.findall(r"<form.*?</form>", page, re.DOTALL) if f'aria-label="{label}' in f)
        data = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">', form))
        response = client.post(f"{PAGE}/thumbnail-file", data=data, follow_redirects=False)
        assert response.headers["location"] == f"{PAGE}?preview=b.stl&group=part"
    assert "group=" not in client.post(f"{PAGE}/thumbnail-file", data={"name": "b.stl"}, follow_redirects=False).headers["location"]


def test_changing_the_grouping_keeps_the_file_in_the_view(client, library):
    """AC-DET-14."""
    parts(library)
    choice = client.get(f"{PAGE}?group=part&preview=b.stl").text.split('class="group-choice"')[1].split("</nav>")[0]
    assert re.findall('href="([^"]*)"', choice) == ["?group=type&amp;preview=b.stl", "?group=part&amp;preview=b.stl"]


@pytest.mark.parametrize("name", ["model", "group"])
def test_an_automatic_thumbnail_is_called_so(client, library, name):
    """AC-DET-02."""
    make_model(library, "Shelf/Hook", id=HOOK)
    (library / "Shelf/frame.stl").write_bytes(STL_BYTES)
    make_group(library, "Shelf", SHELF)
    page = client.get(PAGE if name == "model" else f"/groups/{SHELF}").text
    assert '<dt>Thumbnail file</dt><dd><span class="unset">automatic</span></dd>' in page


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
