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


def every_dialog(page, base, addresses):
    """Opens every dialog and every question that these pages offer, one after the other, and closes it again."""
    seen = set()
    for address in addresses:
        page.goto(base + address)
        for offers, box in (("a[data-dialog]", "page-dialog"), ("form[data-confirm] [type=submit]", "app-dialog")):
            for index in range(page.locator(offers).count()):
                offer = page.locator(offers).nth(index)
                name = offer.evaluate("n => n.getAttribute('href') || n.form.getAttribute('action') + n.textContent")
                if name in seen:
                    continue
                seen.add(name)
                offer.evaluate("n => n.click()")  # also those in closed menus
                dialog = page.locator(f"dialog.{box}[open]")
                expect(dialog).to_have_count(1)
                yield name, dialog
                page.keyboard.press("Escape")
                expect(dialog).to_have_count(0)


def expect_category(page, path):
    """OVR-35: the category that the overview shows, e.g. "Home / Kitchen", in the top bar."""
    expect(page.get_by_role("navigation", name="Location").locator("li > *")).to_have_text(path.split(" / "))
