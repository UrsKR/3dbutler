"""Keywords across the library (SPEC-007 KEY-02 to KEY-07; SPEC-017 CAT-10, CAT-11)."""

import re
from dataclasses import dataclass
from pathlib import Path

from .editing import normalize_keywords
from .library import Library
from .sidecar import now_iso, read_sidecar, write_sidecar


def _clean(keyword: str) -> str:
    return re.sub(r"\s+", " ", keyword).strip()


def apply_spellings(keywords: list[str], known: list[str]) -> list[str]:
    """KEY-02, KEY-03, KEY-04a: normalized, without duplicates, in the library's existing spelling."""
    spelling = {k.casefold(): k for k in known}
    return normalize_keywords([spelling.get(_clean(k).casefold(), k) for k in keywords])


@dataclass
class KeywordEntry:
    """One line of the Keywords page (KEY-05): an ordinary keyword, a category or a subcategory."""

    name: str
    kind: str  # "keyword", "category" or "subcategory"
    count: int
    query: dict[str, str]  # overview filter for this entry


def keyword_list(library: Library) -> list[KeywordEntry]:
    """KEY-05, CAT-11: all keywords in use, with categories and subcategories marked (CAT-10)."""
    entries = [KeywordEntry(name, "keyword", count, {"kw": name}) for name, count in library.keyword_counts()]
    tree = library.category_tree()
    for category in tree.categories:
        entries.append(KeywordEntry(category.name, "category", category.count, {"cat": category.name}))
        for sub in category.subcategories:
            entries.append(KeywordEntry(f"{category.name} / {sub.name}", "subcategory", sub.count,
                                        {"cat": category.name, "sub": sub.name}))
    return sorted(entries, key=lambda e: e.name.casefold())


def rename_keyword(library: Library, old: str, new: str) -> list[Path]:
    """KEY-06, KEY-07: rename old to new in every model; a model that has both keeps one.

    Returns the changed model directories. Each sidecar is written atomically (MOD-05).
    """
    new = _clean(new)
    if not new:
        raise ValueError("Please enter the new name of the keyword.")
    wanted = _clean(old).casefold()
    changed = []
    for model in library.models:
        if not any(k.casefold() == wanted for k in model.record.keywords):
            continue
        record = read_sidecar(model.directory)  # current content, not the index
        if not any(k.casefold() == wanted for k in record.keywords):
            continue
        record.keywords = normalize_keywords([new if k.casefold() == wanted else k for k in record.keywords])
        record.updated_at = now_iso()
        write_sidecar(model.directory, record)
        changed.append(model.directory)
    return changed


def remove_keyword(library: Library, name: str) -> list[Path]:
    """KEY-10: remove the keyword from every model that has it (case ignored); returns the changed
    model directories. Categories and subcategories are not keywords and cannot be removed (CAT-11)."""
    wanted = _clean(name).casefold()
    holders = [m for m in library.models if any(k.casefold() == wanted for k in m.record.keywords)]
    if not wanted or not holders:
        raise ValueError(f"No model has the keyword “{_clean(name)}”.")
    changed = []
    for model in holders:
        record = read_sidecar(model.directory)  # current content, not the index
        kept = [k for k in record.keywords if k.casefold() != wanted]
        if kept == record.keywords:
            continue
        record.keywords = kept
        record.updated_at = now_iso()
        write_sidecar(model.directory, record)
        changed.append(model.directory)
    return changed
