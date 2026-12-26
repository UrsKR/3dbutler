"""Directory and file naming rules (LIB-05, CAT-09, NFR-10)."""

import re
from pathlib import Path

# Characters that are invalid in file names on at least one of macOS, Windows, Linux,
# plus ASCII control characters.
_INVALID = re.compile(r'[/\\:*?"<>|\x00-\x1f\x7f]')
_WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {
    f"LPT{i}" for i in range(1, 10)
}


def sanitize_name(title: str) -> str:
    """Turn a title into a directory or file name that is valid on all platforms.

    The title is kept as typed; only invalid characters are replaced by '-',
    leading/trailing spaces and dots are removed, and Windows reserved names
    get a trailing '_'. Raises ValueError if nothing usable remains.
    """
    name = _INVALID.sub("-", title).strip(" .")
    if not name:
        raise ValueError(f"'{title}' does not give a usable name")
    first, dot, rest = name.partition(".")
    if first.upper() in _WINDOWS_RESERVED:
        name = f"{first}_{dot}{rest}"
    return name


def names_equal(a: str, b: str) -> bool:
    """Compare category / subcategory names ignoring case and outer spaces (CAT-09)."""
    return a.strip().casefold() == b.strip().casefold()


def unique_name(existing: set[str], name: str) -> str:
    """Return name, or 'name (2)', 'name (3)', ... so that it is not in existing.

    The comparison ignores case, because macOS and Windows file systems do.
    For file names, the number goes before the extension.
    """
    taken = {n.casefold() for n in existing}
    if name.casefold() not in taken:
        return name
    stem, dot, suffix = name.rpartition(".") if "." in name.lstrip(".") else (name, "", "")
    number = 2
    while True:
        candidate = f"{stem} ({number}){dot}{suffix}"
        if candidate.casefold() not in taken:
            return candidate
        number += 1


def unique_dir_name(parent: Path, name: str, leaving: str | None = None) -> str:
    """LIB-05: resolve collisions with existing entries in parent, except the one that leaves its place."""
    existing = {p.name for p in parent.iterdir() if p.name != leaving} if parent.is_dir() else set()
    if name.casefold() not in {n.casefold() for n in existing}:
        return name
    number = 2
    while f"{name} ({number})".casefold() in {n.casefold() for n in existing}:
        number += 1
    return f"{name} ({number})"
