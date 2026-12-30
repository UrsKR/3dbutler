"""Texts shown to the user (NFR-11, NFR-13) and how typed values are compared."""

import re
from pathlib import PurePath


def plural(count: int, singular: str, plural_form: str | None = None) -> str:
    """"1 model", "0 models", "2 models"; irregular plurals are given explicitly."""
    word = singular if count == 1 else (plural_form or singular + "s")
    return f"{count} {word}"


def filesize(size: int) -> str:
    if size < 1024:
        return plural(size, "byte")  # NFR-11
    for unit in ("KB", "MB", "GB"):
        size /= 1024
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}"
    return f"{size:.1f} GB"


def listed(items: list[str]) -> str:
    """"a", "a and b", "a, b and c"."""
    return " and ".join(filter(None, [", ".join(items[:-1]), *items[-1:]]))


def one_line(text: str) -> str:
    """Titles and creators (MOD-02): no spaces at the start and end, and several in a row become one."""
    return " ".join(text.split())


def inner_path(path: PurePath, root: PurePath) -> str:
    """A path inside the library or a folder, with "/" on all platforms (NFR-13)."""
    return path.relative_to(root).as_posix()


def loose_key(value: str) -> str:
    """A typed value for comparison: case, spaces and hyphens ignored (LCS-05, OWN-01)."""
    return re.sub(r"[\s-]+", "", value).casefold()
