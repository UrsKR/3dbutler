"""Category paths and pages to return to, as they come in addresses and forms."""

from urllib.parse import urlencode

from ..library import Library


def category_filter(params) -> list[str]:
    """SPEC-048 DEP-02: the overview's category path from `cat`, its levels joined with "/" (LIB-05: no "/" in
    a folder name); an old address's `sub` adds the second level."""
    levels = [name.strip() for name in params.get("cat", "").split("/") if name.strip()]
    sub = params.get("sub", "").strip()
    return [*levels, sub] if sub and levels else levels


def typed_path(form) -> str:
    """SPEC-048 DEP-06: the text of a form's path field; a "subcategory" field of an older form adds a level."""
    return " / ".join(text for name in ("category", "subcategory") if (text := str(form.get(name, "")).strip()))


def path_query(path) -> str:
    """The overview address of a category path (DEP-05)."""
    return "/?" + urlencode({"cat": "/".join(path)})


def local_target(target: str) -> str:
    """A path on this server to return to; anything else (other hosts, odd forms) gives the overview."""
    if target.startswith("/") and not target.startswith(("//", "/\\")) and "\\" not in target:
        return target
    return "/"


def path_choices(library: Library) -> list[str]:
    """SPEC-048 DEP-06: every existing level, with its whole path, for the suggestions of a path field."""
    return [level.label for level in library.category_tree().levels()]
