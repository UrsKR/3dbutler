"""Built-in list of common licenses: links to the license text and suggestions (specs/areas/details.md, Q-147).

Bundled with the application; recognising a license needs no internet access (LCS-01).
"""

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from .linkfiles import is_web_url
from .text import loose_key

CC_BASE = "https://creativecommons.org/licenses/"
CC0_LINK = "https://creativecommons.org/publicdomain/zero/1.0/"
CC_VERSIONS = ("2.0", "2.5", "3.0", "4.0")  # LCS-05
NO_VERSION = "Version not stated; the link shows the current version."  # LCS-07
FOUNDRY_TERMS = "Terms set by the foundry; see the model's source page."  # LCS-08
MAKERWORLD_TERMS = "Terms set by MakerWorld; see the model's source page."  # LCS-15

# Creative Commons: path at creativecommons.org and accepted spellings, normalised (LCS-05).
_CREATIVE_COMMONS = {
    "by": ("ccby", "creativecommonsattribution"),
    "by-sa": ("ccbysa", "creativecommonsattributionsharealike"),
    "by-nc": ("ccbync", "creativecommonsattributionnoncommercial"),
    "by-nc-sa": ("ccbyncsa", "creativecommonsattributionnoncommercialsharealike"),
    "by-nd": ("ccbynd", "creativecommonsattributionnoderivatives"),
    "by-nc-nd": ("ccbyncnd", "creativecommonsattributionnoncommercialnoderivatives"),
}
_CC0 = ("cc0",)
_PUBLIC_DOMAIN = ("publicdomain",)
_STANDARD_DIGITAL_FILE = ("standarddigitalfilelicense", "sdfl")  # LCS-08
_MAKERWORLD_EXCLUSIVE = ("makerworldexclusivelicense",)  # LCS-15

# Shown while typing in the license field (INE-06).
SUGGESTIONS = ["CC BY 4.0", "CC BY-SA 4.0", "CC BY-NC 4.0", "CC BY-NC-SA 4.0", "CC BY-ND 4.0",
               "CC BY-NC-ND 4.0", "CC0 1.0", "Public Domain", "Standard Digital File License",
               "MakerWorld Exclusive License"]

_VERSION = re.compile(r"^(.*?)(\d\.\d)$")


@dataclass(frozen=True)
class License:
    """A recognised license: the link to its text and a note, each optional."""

    link: str | None = None
    note: str | None = None
    button: str | None = None  # file below static/vendor/ (LCS-10, LCS-15)
    foundry_button: bool = False  # own button with the foundry's initial (LCS-12)


def recognise(value: str | None) -> License | None:
    """The list entry a license value matches, or None: then it is shown as text only (LCS-01)."""
    if not value:
        return None
    key = loose_key(value)  # LCS-05
    found = _VERSION.match(key)
    base, version = (found.group(1), found.group(2)) if found else (key, None)
    for path, spellings in _CREATIVE_COMMONS.items():
        if base in spellings:
            if version is None:
                return License(f"{CC_BASE}{path}/", NO_VERSION, f"cc/{path}.svg")  # LCS-07, LCS-10
            if version in CC_VERSIONS:
                return License(f"{CC_BASE}{path}/{version}/", button=f"cc/{path}.svg")
            return None
    if base in _CC0 and version in (None, "1.0"):
        return License(CC0_LINK, button="cc/cc-zero.svg")
    if version is None and key in _PUBLIC_DOMAIN:
        return License(button="cc/publicdomain.svg")  # LCS-10
    if version is None and key in _STANDARD_DIGITAL_FILE:
        return License(note=FOUNDRY_TERMS, foundry_button=True)  # LCS-12
    if version is None and key in _MAKERWORLD_EXCLUSIVE:
        return License(note=MAKERWORLD_TERMS, button="makerworld/exclusive-license.svg")  # LCS-15
    return None


def foundry_initial(source_urls: list[str] | None) -> str | None:
    """The initial of the foundry of the first source link, upper case, or None if there is none of A to Z and
    0 to 9 (LCS-12)."""
    if not source_urls or not is_web_url(source_urls[0]):
        return None
    host = urlsplit(source_urls[0].strip()).hostname or ""
    host = host.removeprefix("www.")
    initial = next((c.upper() for c in host if c.isalnum()), "")
    return initial if initial.isascii() and initial else None
