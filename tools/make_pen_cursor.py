"""Draw the pen cursor (SPEC-063 INE-14) as PNG files for normal and dense screens: uv run python tools/make_pen_cursor.py

Dark with a light outline, so that it is visible in both appearances. The tip is at 3, 21 (the hot spot in app.css).
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

STATIC = Path(__file__).resolve().parent.parent / "src" / "threedbutler" / "web" / "static"
BODY = "M3 21 4.4 15.6 15.8 4.2a1.9 1.9 0 0 1 2.7 0l1.3 1.3a1.9 1.9 0 0 1 0 2.7L8.4 19.6z"
SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" style="display:block">
<path d="{BODY}" fill="#fff" stroke="#fff" stroke-width="4" stroke-linejoin="round"/>
<path d="{BODY}" fill="#fff" stroke="#1f2328" stroke-width="1.6" stroke-linejoin="round"/>
<path d="M13.6 6.4l4 4" stroke="#1f2328" stroke-width="1.6"/><path d="M3 21l.8-3 2.2 2.2z" fill="#1f2328"/></svg>"""

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for scale, name in ((1, "pen.png"), (2, "pen-2x.png")):
            page = browser.new_page(viewport={"width": 24, "height": 24}, device_scale_factor=scale)
            page.set_content(f"<style>body{{margin:0;background:transparent}}</style>{SVG}")
            page.screenshot(path=STATIC / name, omit_background=True)
        browser.close()
