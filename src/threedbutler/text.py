"""Texts shown to the user (NFR-11, NFR-13)."""

from pathlib import PurePath


def plural(count: int, singular: str, plural_form: str | None = None) -> str:
    """"1 model", "0 models", "2 models"; irregular plurals are given explicitly."""
    word = singular if count == 1 else (plural_form or singular + "s")
    return f"{count} {word}"


def inner_path(path: PurePath, root: PurePath) -> str:
    """A path inside the library or a folder, with "/" on all platforms (NFR-13)."""
    return path.relative_to(root).as_posix()
