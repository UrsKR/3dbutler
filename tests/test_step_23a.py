"""Step 23a: the settings as a dialog (SPEC-061 DLG-01 to DLG-04, DLG-12)."""

import re

import pytest
from conftest import make_model
from fastapi.testclient import TestClient

from threedbutler.ignoring import ignore_folder
from threedbutler.settings import Settings, load_settings, save_settings
from threedbutler.web.app import create_app

ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e40"
DIALOG = {"X-Dialog": "1"}


@pytest.fixture
def web(config_dir, library):
    make_model(library, "Vase", id=ID)
    save_settings(config_dir, Settings(library))
    return TestClient(create_app(config_dir), base_url="http://127.0.0.1:8765", follow_redirects=False)


def test_saving_returns_to_the_page_below(web, library, config_dir):
    """DLG-04: the dialog learns where to go, without the page being built (and its messages used up)."""
    data = {"library_root": str(library), "appearance": "dark", "next": f"/models/{ID}?group=part"}
    response = web.post("/settings", data=data, headers=DIALOG)
    assert (response.status_code, response.headers["x-location"]) == (204, f"/models/{ID}?group=part")
    assert load_settings(config_dir).appearance == "dark"


def test_without_the_dialog_as_before(web, library):
    """DLG-12."""
    response = web.post("/settings", data={"library_root": str(library), "appearance": "dark"})
    assert (response.status_code, response.headers["location"]) == (303, "/")
    assert "x-location" not in response.headers


def test_another_library_shows_the_overview(web, tmp_path):
    """AC-3."""
    data = {"library_root": str(tmp_path / "other"), "appearance": "light", "next": f"/models/{ID}"}
    assert web.post("/settings", data=data, headers=DIALOG).headers["x-location"] == "/"


def test_only_pages_of_this_server(web, library):
    data = {"library_root": str(library), "appearance": "light", "next": "//example.org/x"}
    assert web.post("/settings", data=data, headers=DIALOG).headers["x-location"] == "/"


def test_a_refusal_shows_everything_again(web, library, tmp_path):
    """DLG-02: also the parts of the page that are not in the form."""
    ignore_folder(library / "Vase")
    web.post("/rescan")
    (tmp_path / "file.txt").write_text("x", encoding="utf-8")
    bad = str(tmp_path / "file.txt")
    response = web.post("/settings", data={"library_root": bad, "appearance": "dark"}, headers=DIALOG)
    assert response.status_code == 400 and bad in response.text and "Ask again about Vase" in response.text
    assert re.search(r'value="dark" checked', response.text) and 'role="alert"' in response.text


def test_actions_in_the_dialog(web, library):
    """DLG-04: "Ask again" leads back to the settings."""
    ignore_folder(library / "Vase")
    web.post("/rescan")
    data = {"action": "ask-again", "kind": "folder", "path": "Vase", "name": "", "next": "/settings"}
    response = web.post("/problems/fix", data=data, headers=DIALOG)
    assert response.status_code == 204 and response.headers["x-location"].startswith("/settings")


def test_the_page(web, tmp_path):
    page = web.get("/settings").text
    section = page.split("<main>")[1]
    assert section.index("Launcher") < section.index("data-cancel") < section.index('class="primary"')  # at the end
    assert re.search(r'href="/settings"[^>]* data-dialog', web.get("/").text)
    first = TestClient(create_app(tmp_path / "first start"), base_url="http://127.0.0.1:8765")  # SET-05, Q-476
    assert "data-cancel" not in first.get("/setup").text.split("<main>")[1]  # nothing to go back to yet


# --- part 2: the other dialogs ---------------------------------------------------------------------------------

def test_forget_a_model(web, library):
    """AC-10, DLG-13: nothing is deleted, and it stays away until it is asked for again."""
    folder = library / "Vase"
    record = (folder / "3dbutler.json").read_bytes()
    page = web.get(f"/models/{ID}/delete").text
    assert "Forget this model" in page and "Remove from 3D Butler only" not in page
    response = web.post(f"/models/{ID}/delete", data={"choice": "forget"}, headers=DIALOG)
    page = web.get(response.headers["x-location"]).text
    assert "Vase is ignored now. Its files and details are still in its folder" in page.replace("&ldquo;", "")
    assert (folder / "3dbutler.json").read_bytes() == record and (folder / "model.stl").is_file()
    assert web.get(f"/models/{ID}").status_code == 404
    web.post("/rescan")
    assert web.get(f"/models/{ID}").status_code == 404
    assert "Ask again about Vase" in web.get("/settings").text
    web.post("/problems/fix", data={"action": "ask-again", "kind": "folder", "path": "Vase", "name": "", "next": "/settings"})
    assert web.get(f"/models/{ID}").status_code == 200 and (folder / "3dbutler.json").read_bytes() == record


def test_forgetting_the_last_member(web, library):
    """The group folder keeps its content."""
    member = make_model(library, "Set/Part", id=ID[:-1] + "1")
    (library / "Set" / "3dbutler-group.json").write_text('{"id": "g", "title": "Set"}', encoding="utf-8")
    web.post("/rescan")
    web.post(f"/models/{ID[:-1]}1/delete", data={"choice": "forget"})
    assert (member / "3dbutler.json").is_file() and (member / "model.stl").is_file()


def test_a_folder_that_cannot_be_ignored(web, library, monkeypatch):
    from threedbutler import deleting

    def fail(directory):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(deleting, "ignore_folder", fail)
    response = web.post(f"/models/{ID}/delete", data={"choice": "forget"})
    assert response.status_code == 500 and "Permission denied. Nothing was changed." in response.text
    assert web.get(f"/models/{ID}").status_code == 200


def test_the_question_before_details_are_lost_has_an_address(web, library):
    """DLG-01, CLN-07: so that it can be shown over the question itself."""
    make_model(library, "Vase/Insert", keywords=["small"])
    web.post("/rescan")
    page = web.get("/sort?at=Vase").text
    links = re.findall(r'data-dialog-first="([^"]+)"', page)
    assert len(links) == 1 and "answer=one" in links[0]  # nothing is lost as a group: Vase has no such details
    dialog = web.get(links[0].replace("&amp;", "&"))
    assert dialog.status_code == 200 and "Make Vase one model?" in dialog.text and "Insert" in dialog.text
    for bad in ("path=Vase&answer=several", "path=None&answer=one", "path=Vase"):
        assert web.get(f"/sort/confirm?{bad}").status_code == 404


@pytest.mark.parametrize("path", ["/settings", f"/models/{ID}/group", f"/models/{ID}/delete", f"/models/{ID}/edit",
                                  "/models/new", "/models/import-folder", "/whats-new"])
def test_pages_with_keys(web, path):
    """DLG-05, DLG-07, DLG-11: something to cancel, before the main button."""
    section = web.get(path).text.split("<main>")[1]
    assert "data-keys" in section and "data-cancel" in section
    if path not in ("/whats-new", f"/models/{ID}/edit"):  # nothing to save for a single part (SPEC-063 INE-09)
        assert section.rindex("data-cancel") < section.rindex("primary")


def test_links_that_open_dialogs(web):
    model = web.get(f"/models/{ID}").text
    assert re.search(rf'href="/models/{ID}/group"[^>]* data-dialog', model)
    assert re.search(rf'href="/models/{ID}/delete"[^>]* data-dialog', model)  # SPEC-063 INE-11
    assert re.search(r'href="/whats-new"[^>]* data-dialog', model)
