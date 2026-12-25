"""Step 20a in a real browser: correcting the proposal and splitting (SPEC-060 AC-2, AC-3, AC-5, AC-8, AC-9)."""

import re
import socket
import threading
import time

import pytest
import uvicorn
from conftest import make_model
from playwright.sync_api import expect

from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui
ID = "6e0c7a1e-13ab-4c0d-9e2f-3a1b0c9d8e21"
FILES = ("goblin.stl", "goblin_supported.stl", "orc_body.stl", "orc_arm.stl", "knight.stl", "wizard.stl",
         "license.txt", "notes.txt")


@pytest.fixture
def live(tmp_path):
    library = tmp_path / "library"
    make_model(library, "Minis/Bundle", id=ID, files=FILES, creator_name="Mini Maker")
    config = tmp_path / "config"
    save_settings(config, Settings(library))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(config, cache_dir=tmp_path / "cache"), host="127.0.0.1",
                                           port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", library / "Minis" / "Bundle"
    server.should_exit = True
    thread.join(timeout=5)


def box(page, title):
    return page.locator(".split-model").filter(has=page.locator(f'input[name=title][value="{title}"]'))


def test_correct_the_proposal_and_split(page, live):
    base, folder = live
    page.goto(f"{base}/models/{ID}")
    page.get_by_role("link", name="Split into models").click()
    expect(page.locator(".split-model")).to_have_count(5)
    combine = page.get_by_role("button", name="Combine selected")
    expect(combine).to_be_disabled()
    page.get_by_label("Select orc_arm to combine").check()
    page.get_by_label("Select orc_body to combine").check()
    combine.click()
    expect(page.locator(".split-model")).to_have_count(4)
    page.keyboard.type("Orc")  # the name of the combined model is selected
    page.get_by_label("Where goblin_supported.stl goes").select_option("New model")
    expect(page.locator(".split-model")).to_have_count(5)
    page.get_by_label("Where goblin_supported.stl goes").select_option("goblin")
    expect(page.locator(".split-model")).to_have_count(4)  # the empty model is gone
    page.get_by_label("Where wizard.stl goes").select_option("Ignore and don't ask again")
    expect(page.locator(".split-model")).to_have_count(3)
    expect(page.locator(".split-rest .split-name")).to_have_text(["license.txt", "notes.txt", "wizard.stl"])
    page.get_by_label("For all files in no model").select_option("Copy to every model")
    page.get_by_label("Where notes.txt goes").select_option("Delete for good")
    assert sorted(p.name for p in folder.iterdir()) == sorted([*FILES, "3dbutler.json"])  # nothing changed yet
    page.get_by_role("button", name="Split", exact=True).click()
    page.wait_for_url(re.compile(r"\?cat="))
    expect(page.get_by_role("link", name="Orc")).to_be_visible()
    assert sorted(p.name for p in (folder / "Orc").iterdir()) == [
        "3dbutler.json", "license.txt", "orc_arm.stl", "orc_body.stl"]
    assert sorted(p.name for p in folder.iterdir()) == [
        "3dbutler-ignore.json", "Orc", "goblin", "knight", "wizard.stl"]


def test_as_a_group(page, live):
    base, folder = live
    page.goto(f"{base}/models/{ID}/split?by=word")
    expect(page.locator(".split-model")).to_have_count(4)
    page.get_by_label("Treat it as a group with these models as members").check()
    expect(page.get_by_label("Where notes.txt goes")).to_have_value("own")
    expect(page.get_by_label("For all files in no model")).to_be_hidden()
    page.get_by_role("link", name="By name").click()  # keeps the choice
    expect(page.get_by_label("Treat it as a group with these models as members")).to_be_checked()
    page.get_by_role("button", name="Split", exact=True).click()
    page.wait_for_url(re.compile("/groups/"))
    expect(page.get_by_role("heading", name="Bundle")).to_be_visible()
    assert (folder / "notes.txt").is_file() and (folder / "goblin" / "goblin.stl").is_file()


def test_cancel_and_ask_again(page, live):
    base, folder = live
    page.goto(f"{base}/models/{ID}/split")
    page.get_by_role("link", name="Cancel").click()
    page.wait_for_url(f"{base}/models/{ID}")
    assert (folder / "goblin.stl").is_file()
    page.goto(f"{base}/models/{ID}/split")
    page.get_by_label("For all files in no model").select_option("Ignore and don't ask again")
    page.get_by_role("button", name="Split", exact=True).click()
    page.wait_for_url(re.compile(r"\?cat="))
    expect(page.get_by_text("2 files are ignored now. You can change this in the settings.")).to_be_visible()
    page.goto(f"{base}/settings")
    page.get_by_role("button", name="Ask again about notes.txt").click()
    expect(page.get_by_role("button", name="Ask again about")).to_have_count(1)  # license.txt stays ignored
    page.goto(base)
    page.locator("details.problems summary").click()
    expect(page.get_by_text("Files outside any model folder")).to_be_visible()
