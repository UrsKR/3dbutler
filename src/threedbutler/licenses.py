"""Built-in list of common licenses: links to the license text and suggestions (SPEC-036, Q-147).

Bundled with the application; recognising a license needs no internet access (LCS-02).
"""

import re
from dataclasses import dataclass

CC_BASE = "https://creativecommons.org/licenses/"
CC0_LINK = "https://creativecommons.org/publicdomain/zero/1.0/"
CC_VERSIONS = ("2.0", "2.5", "3.0", "4.0")  # LCS-05
NO_VERSION = "Version not stated; the link shows the current version."  # LCS-07
FOUNDRY_TERMS = "Terms set by the foundry; see the model's source page."  # LCS-08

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
_PUBLIC_DOMAIN = ("publicdomain",)  # LCS-09
_STANDARD_DIGITAL_FILE = ("standarddigitalfilelicense", "sdfl")  # LCS-08

# Shown while typing on the edit page (LCS-06).
SUGGESTIONS = ["CC BY 4.0", "CC BY-SA 4.0", "CC BY-NC 4.0", "CC BY-NC-SA 4.0", "CC BY-ND 4.0",
               "CC BY-NC-ND 4.0", "CC0 1.0", "Public Domain", "Standard Digital File License"]

_VERSION = re.compile(r"^(.*?)(\d\.\d)$")


@dataclass(frozen=True)
class License:
    """A recognised license: the link to its text and a note, each optional."""

    link: str | None = None
    note: str | None = None


def _normalise(value: str) -> str:
    """Case, spaces and hyphens are ignored (LCS-05)."""
    return re.sub(r"[\s-]+", "", value).casefold()


def recognise(value: str | None) -> License | None:
    """The list entry a license value matches, or None: then it is shown as text only (LCS-03)."""
    if not value:
        return None
    key = _normalise(value)
    found = _VERSION.match(key)
    base, version = (found.group(1), found.group(2)) if found else (key, None)
    for path, spellings in _CREATIVE_COMMONS.items():
        if base in spellings:
            if version is None:
                return License(f"{CC_BASE}{path}/", NO_VERSION)  # LCS-07
            if version in CC_VERSIONS:
                return License(f"{CC_BASE}{path}/{version}/")
            return None
    if base in _CC0 and version in (None, "1.0"):
        return License(CC0_LINK)
    if version is None and key in _PUBLIC_DOMAIN:
        return License()
    if version is None and key in _STANDARD_DIGITAL_FILE:
        return License(note=FOUNDRY_TERMS)
    return None
