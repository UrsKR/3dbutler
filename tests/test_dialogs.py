"""The settings and other questions as dialogs (specs/areas/guidance.md, DLG-01 to DLG-12)."""

import re

import pytest
from conftest import client_for, make_model

from threedbutler.ignoring import ignore_folder
from threedbutler.settings import load_settings
from threedbutler.web.addresses import local_target

ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e40"
DIALOG = {"X-Dialog": "1"}


@pytest.fixture
def lamp_web(config_dir, library):
    make_model(library, "Vase", id=ID)
    return client_for(config_dir, library, follow_redirects=False)


# --- saving and refusing (DLG-01 to DLG-04) -----------------------------------------------------------------

def test_saving_returns_to_the_page_below(lamp_web, library, config_dir):
    """DLG-04: the dialog learns where to go, without the page being built (and its messages used up)."""
    data = {"library_root": str(library), "appearance": "dark", "next": f"/models/{ID}?group=part"}
    response = lamp_web.post("/settings", data=data, headers=DIALOG)
    assert (response.status_code, response.headers["x-location"]) == (204, f"/models/{ID}?group=part")
    assert load_settings(config_dir).appearance == "dark"


def test_without_the_dialog_as_before(lamp_web, library):
    """DLG-12."""
    response = lamp_web.post("/settings", data={"library_root": str(library), "appearance": "dark"})
    assert (response.status_code, response.headers["location"]) == (303, "/")
    assert "x-location" not in response.headers


def test_another_library_shows_the_overview(lamp_web, tmp_path):
    """AC-DLG-04."""
    data = {"library_root": str(tmp_path / "other"), "appearance": "light", "next": f"/models/{ID}"}
    assert lamp_web.post("/settings", data=data, headers=DIALOG).headers["x-location"] == "/"


def test_only_pages_of_this_server(lamp_web, library):
    data = {"library_root": str(library), "appearance": "light", "next": "//example.org/x"}
    assert lamp_web.post("/settings", data=data, headers=DIALOG).headers["x-location"] == "/"


def test_a_refusal_shows_everything_again(lamp_web, library, tmp_path):
    """DLG-02: also the parts of the page that are not in the form."""
    ignore_folder(library / "Vase")
    lamp_web.post("/rescan")
    (tmp_path / "file.txt").write_text("x", encoding="utf-8")
    bad = str(tmp_path / "file.txt")
    response = lamp_web.post("/settings", data={"library_root": bad, "appearance": "dark"}, headers=DIALOG)
    assert response.status_code == 400 and bad in response.text and "Ask again about Vase" in response.text
    assert re.search(r'value="dark" checked', response.text) and 'role="alert"' in response.text


def test_actions_in_the_dialog(lamp_web, library):
    """DLG-04: "Ask again" leads back to the settings."""
    ignore_folder(library / "Vase")
    lamp_web.post("/rescan")
    data = {"action": "ask-again", "kind": "folder", "path": "Vase", "name": "", "next": "/settings"}
    response = lamp_web.post("/problems/fix", data=data, headers=DIALOG)
    assert response.status_code == 204 and response.headers["x-location"].startswith("/settings")


def test_the_page(lamp_web, tmp_path):
    page = lamp_web.get("/settings").text
    section = page.split("<main>")[1]
    assert section.index("Launcher") < section.index("data-cancel") < section.index('class="primary"')  # at the end
    assert re.search(r'href="/settings"[^>]* data-dialog', lamp_web.get("/").text)
    first = client_for(tmp_path / "first start")  # SET-05, Q-476
    assert "data-cancel" not in first.get("/setup").text.split("<main")[1]  # nothing to go back to yet


def test_the_question_before_details_are_lost_has_an_address(lamp_web, library):
    """DLG-01, CLN-07: so that it can be shown over the question itself."""
    make_model(library, "Vase/Insert", keywords=["small"])
    lamp_web.post("/rescan")
    page = lamp_web.get("/sort?at=Vase").text
    links = re.findall(r'data-dialog-first="([^"]+)"', page)
    assert len(links) == 1 and "answer=one" in links[0]  # nothing is lost as a group: Vase has no such details
    dialog = lamp_web.get(links[0].replace("&amp;", "&"))
    assert dialog.status_code == 200 and "Make Vase one model?" in dialog.text and "Insert" in dialog.text
    for bad in ("path=Vase&answer=several", "path=None&answer=one", "path=Vase"):
        assert lamp_web.get(f"/sort/confirm?{bad}").status_code == 404


@pytest.mark.parametrize("path", ["/settings", f"/models/{ID}/group", f"/models/{ID}/delete", f"/models/{ID}/edit",
                                  "/models/new", "/models/import-folder", "/whats-new"])
def test_pages_with_keys(lamp_web, path):
    """DLG-05, DLG-07, DLG-11: something to cancel, before the main button."""
    section = lamp_web.get(path).text.split("<main>")[1]
    assert "data-keys" in section and "data-cancel" in section
    if path not in ("/whats-new", f"/models/{ID}/edit"):  # nothing to save for a single part (INE-09)
        assert section.rindex("data-cancel") < section.rindex("primary")


def test_links_that_open_dialogs(lamp_web):
    model = lamp_web.get(f"/models/{ID}").text
    assert re.search(rf'href="/models/{ID}/group"[^>]* data-dialog', model)
    assert re.search(rf'href="/models/{ID}/delete"[^>]* data-dialog', model)  # INE-11
    assert re.search(r'href="/whats-new"[^>]* data-dialog', model)


@pytest.mark.parametrize("target", ["//example.org/x", "/\\example.org/x", "/\t/example.org/x", "/\n/example.org/x",
                                    "/\r\n/example.org/x", "/\x00/example.org/x", "https://example.org/x", ""])
def test_only_addresses_of_3d_butler_are_returned_to(target):
    """DLG-03: browsers leave out tabs and line breaks, and read a backslash as a slash."""
    assert local_target(target) == "/"


def test_addresses_of_3d_butler_are_returned_to():
    """DLG-03."""
    for target in ("/", "/settings", "/?cat=Home%2FK%C3%BCche&q=a+b", "/models/1?preview=Base%2Fa.stl"):
        assert local_target(target) == target
