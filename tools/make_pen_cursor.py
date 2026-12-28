"""Draw the pen cursors as PNG files for normal and dense screens: uv run python tools/make_pen_cursor.py

They are the pencil of Lucide, crossed out where nothing can be edited (INE-14, KWO-09). Dark with a light outline, so that
they are visible in both appearances. The tip is at 2, 22 (the hot spot in app.css).
"""

import re
from pathlib import Path

from playwright.sync_api import sync_playwright

STATIC = Path(__file__).resolve().parent.parent / "src" / "threedbutler" / "web" / "static"


def drawing(icon):
    def paths(name):
        return re.findall(r"<path [^>]*/>", (STATIC / "vendor" / "lucide" / f"{name}.svg").read_text(encoding="utf-8"))
    lines, body = "".join(paths(icon)), paths("pencil")[0]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" style="display:block"
stroke-linecap="round" stroke-linejoin="round" fill="none">
<g fill="#fff">{body}</g><g stroke="#fff" stroke-width="4">{lines}</g><g stroke="#1f2328" stroke-width="1.6">{lines}</g></svg>"""


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for icon, name in (("pencil", "pen"), ("pencil-off", "pen-off")):
            for scale, dense in ((1, ""), (2, "-2x")):
                page = browser.new_page(viewport={"width": 24, "height": 24}, device_scale_factor=scale)
                page.set_content(f"<style>body{{margin:0;background:transparent}}</style>{drawing(icon)}")
                page.screenshot(path=STATIC / f"{name}{dense}.png", omit_background=True)
        browser.close()
