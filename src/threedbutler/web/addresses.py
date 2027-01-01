"""Category paths and pages to return to, as they come in addresses and forms."""

from urllib.parse import urlencode

from ..library import Library


def category_filter(params) -> list[str]:
    """DEP-02: the overview's category path from `cat`, its levels joined with "/" (LIB-05: no "/" in
    a folder name)."""
    return [name.strip() for name in params.get("cat", "").split("/") if name.strip()]


def path_query(path) -> str:
    """The overview address of a category path (DEP-05)."""
    return "/?" + urlencode({"cat": "/".join(path)})


def local_target(target: str) -> str:
    """A path on this server to return to; anything else (other hosts, odd forms) gives the overview. Browsers read a
    backslash as a slash and leave out tabs and line breaks, so that these could hide a second slash at the start."""
    if target.startswith("/") and not target.startswith("//") and not any(c == "\\" or ord(c) < 32 for c in target):
        return target
    return "/"


def categories_of(library: Library) -> list[tuple[str, ...]]:
    """PCA-02: every existing level, as a path."""
    return [level.path for level in library.category_tree().levels()]


def path_choices(library: Library) -> list[str]:
    """DEP-06: every existing level, with its whole path, for the suggestions of a path field."""
    return [level.label for level in library.category_tree().levels()]
