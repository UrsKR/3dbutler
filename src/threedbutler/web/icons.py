"""The icons of the pages (specs/areas/guidance.md): those of Lucide, put into the page itself, so that they have
the color of the text around them (ICO-03)."""

import re
from functools import cache
from pathlib import Path

from markupsafe import Markup

FOLDER = Path(__file__).resolve().parent / "static" / "vendor" / "lucide"
FOR_SCRIPTS = {"pencil": 13, "folder-up": 16, "folder": 16, "file-archive": 16, "x": 12}  # base.html offers them to the scripts, with their size


@cache
def _lines(name: str) -> str:
    text = (FOLDER / f"{name}.svg").read_text(encoding="utf-8")
    return re.sub(r"\s*\n\s*", "", re.search(r"<svg[^>]*>(.*)</svg>", text, re.DOTALL).group(1))


def _svg(name: str, content: str, size: int, css: str, title: str) -> Markup:
    named = Markup(' role="img" aria-label="{}"').format(title) if title else Markup(' aria-hidden="true"')
    return Markup('<svg data-icon="{}"{} viewBox="0 0 24 24" width="{}" height="{}" fill="none" stroke="currentColor" '
                  'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" focusable="false"{}>{}{}</svg>').format(
        name, Markup(' class="{}"').format(css) if css else "", size, size, named,
        Markup("<title>{}</title>").format(title) if title else "", Markup(content))


def icon(name: str, size: int = 16, css: str = "", title: str = "") -> Markup:
    """The icon as part of the page; title is for those that stand alone, others are named by what is around them."""
    return _svg(name, _lines(name), size, css, title)


def picture_icon(small: str, size: int = 18, width: float = 3.2) -> Markup:
    """The picture with a small icon in its lower right corner, which is kept free of the lines behind it;
    width is that of its lines."""
    lines = f'<g transform="translate(11.5 11.5) scale(.56)">{_lines(small)}</g>'
    return _svg(f"image {small}", f'{_lines("image")}<g class="knockout" stroke-width="{width + 6}">{lines}</g>'
                f'<g class="{small}" stroke-width="{width}">{lines}</g>', size, "", "")
