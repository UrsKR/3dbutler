"""Quitting and pages left open, in a real browser (specs/areas/settings.md, LCH-08, LCH-14)."""

import threading
import time
from pathlib import Path

import pytest
from conftest import free_port
from playwright.sync_api import expect

from threedbutler.cli import AppServer
from threedbutler.launchers import Launchers
from threedbutler.settings import Settings, save_settings
from threedbutler.web.app import create_app

pytestmark = pytest.mark.ui

STOPPED = "3D Butler has stopped. Start it again to continue."
AGAIN = "3D Butler is running again."


class Live:
    """A 3D Butler that can be stopped and started again on the same port."""

    def __init__(self, tmp_path):
        library = tmp_path / "library"
        library.mkdir()
        self.config = tmp_path / "config"
        save_settings(self.config, Settings(library))
        self.tmp_path, self.port, self.thread = tmp_path, free_port(), None
        self.url = f"http://127.0.0.1:{self.port}"

    def start(self):
        app = create_app(self.config, cache_dir=self.tmp_path / "cache",
                         launchers=Launchers(platform="darwin", home=self.tmp_path / "home", python=Path("/env/py")))
        app.state.templates.env.globals["liveness_interval"] = 300  # the check of LCH-14, faster for the test
        self.server = AppServer(app, "127.0.0.1", self.port)
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.thread.start()
        while not self.server.started:
            time.sleep(0.05)

    def stop(self):
        self.server.stop()
        self.thread.join(timeout=10)


@pytest.fixture
def live(tmp_path):
    live = Live(tmp_path)
    live.start()
    yield live
    if live.thread.is_alive():
        live.stop()


def quit_from(page):
    page.get_by_role("button", name="Quit 3D Butler").click()
    page.get_by_role("dialog").get_by_role("button", name="Quit").click()


def test_cancel_keeps_running(page, live):
    page.goto(live.url)
    page.get_by_role("button", name="Quit 3D Butler").click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_contain_text("Quit 3D Butler?")
    dialog.get_by_role("button", name="Cancel").click()
    expect(page.get_by_role("dialog")).to_have_count(0)
    page.wait_for_timeout(800)
    expect(page.get_by_text(STOPPED)).to_have_count(0)  # the checks find it running
    assert live.thread.is_alive()


def test_quit_shows_notice_in_place(page, live):
    """AC-SET-23 (LCH-14): the page stays, covered by the notice; after a restart it offers Reload."""
    page.goto(f"{live.url}/settings")
    quit_from(page)
    notice = page.locator(".liveness-notice")
    expect(notice).to_contain_text(STOPPED)
    expect(notice.get_by_role("button", name="Reload")).to_be_hidden()  # no reload while stopped (user's check)
    assert page.url == f"{live.url}/settings"
    live.thread.join(timeout=10)
    assert not live.thread.is_alive()
    page.wait_for_timeout(1000)
    expect(notice).to_contain_text(STOPPED)  # stays while 3D Butler is stopped
    live.start()
    expect(notice).to_contain_text(AGAIN)
    notice.get_by_role("button", name="Reload").click()
    expect(page.locator(".liveness-notice")).to_have_count(0)
    expect(page.get_by_role("heading", name="Settings")).to_be_visible()


def test_other_tab_notices(context, live):
    """AC-SET-23 (LCH-14): a second page shows the notice when 3D Butler is stopped from the first."""
    first, second = context.new_page(), context.new_page()
    first.goto(live.url)
    second.goto(f"{live.url}/settings")
    quit_from(first)
    expect(second.locator(".liveness-notice")).to_contain_text(STOPPED, timeout=5000)
    expect(second.get_by_role("button", name="Reload")).to_be_hidden()
    second.keyboard.press("Escape")  # the notice cannot be dismissed
    expect(second.locator(".liveness-notice")).to_contain_text(STOPPED)
    live.start()
    expect(second.locator(".liveness-notice")).to_contain_text(AGAIN)


def test_typed_text_survives_a_restart(context, live):
    """AC-SET-23: both pages offer "Reload"."""
    first, second = context.new_page(), context.new_page()
    first.goto(live.url)
    second.goto(f"{live.url}/settings")
    second.get_by_label("Library folder").fill("/typed before")
    quit_from(first)
    for page in (first, second):
        expect(page.locator(".liveness-notice")).to_contain_text(STOPPED, timeout=5000)
    live.thread.join(timeout=10)
    live.start()
    for page in (first, second):
        expect(page.locator(".liveness-notice").get_by_role("button", name="Reload")).to_be_visible()
    expect(second.get_by_label("Library folder")).to_have_value("/typed before")


def test_brief_outage_hides_notice(page, live):
    """LCH-14: the same instance answering again (e.g. after sleep) needs no reload."""
    page.goto(live.url)
    page.route("**/api/health", lambda route: route.abort())
    expect(page.locator(".liveness-notice")).to_contain_text(STOPPED)
    page.unroute("**/api/health")
    expect(page.locator(".liveness-notice")).to_have_count(0)
