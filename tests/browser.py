"""Helpers for the tests in the browser (tests/ui)."""

import os
from pathlib import Path

from playwright.sync_api import expect


def shot(page, name):
    """Screenshots for a look by hand, only when asked for; the name starts with that of the test file."""
    if folder := os.environ.get("SHOTS"):
        file = Path(os.environ["PYTEST_CURRENT_TEST"].split("::")[0]).stem.removeprefix("test_ui_")
        page.screenshot(path=Path(folder) / f"{file}-{name}.png")


def card(page, title):
    return page.locator("article.model-card", has=page.locator(".title", has_text=title))


def open_viewer(page, url):
    page.goto(url)
    viewer = page.locator(".viewer")
    expect(viewer).to_have_attribute("data-state", "ready", timeout=15000)
    return viewer
