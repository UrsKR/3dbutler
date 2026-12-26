"""Keywords across the library (specs/areas/keywords.md)."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .library import Library
from .sidecar import SidecarError, normalize_keywords, now_iso, read_sidecar, write_sidecar


def _clean(keyword: str) -> str:
    return re.sub(r"\s+", " ", keyword).strip()


def apply_spellings(keywords: list[str], known: list[str]) -> list[str]:
    """KEY-02, KEY-03, KEY-04a: normalized, without duplicates, in the library's existing spelling."""
    spelling = {k.casefold(): k for k in known}
    return normalize_keywords([spelling.get(k.casefold(), k) for k in normalize_keywords(keywords)])


@dataclass
class KeywordEntry:
    """One line of the Keywords page (KEY-05): a keyword and its number of models."""

    name: str
    count: int
    query: dict[str, str]  # overview filter for this entry


def keyword_list(library: Library) -> list[KeywordEntry]:
    """KEY-05: all keywords in use; categories are not listed (SPEC-062 TRL-12)."""
    entries = [KeywordEntry(name, count, {"kw": name}) for name, count in library.keyword_counts()]
    return sorted(entries, key=lambda e: e.name.casefold())


class KeywordChangeIncomplete(Exception):
    """KEY-11 (Q-416): some models could not be changed, the others were; the message names them with the reason."""

    def __init__(self, changed: list[Path], failed: list[tuple[str, str]]):
        self.changed = changed
        super().__init__("Not changed: " + ", ".join(f"“{title}” ({reason})" for title, reason in failed) + ".")


def _change_keyword(library: Library, name: str, change: Callable[[list[str], str], list[str]]) -> list[Path]:
    """Change the keywords of every model that has name (case ignored); change gets them and the folded name. Returns
    the changed model directories. Each sidecar is written atomically (MOD-05); one that cannot be read or written does
    not stop the others: then KeywordChangeIncomplete is raised at the end."""
    wanted = _clean(name).casefold()
    holders = [m for m in library.models if any(k.casefold() == wanted for k in m.record.keywords)]
    if not holders:
        raise ValueError(f"No model has the keyword “{_clean(name)}”.")
    changed, failed = [], []
    for model in holders:
        try:
            record = read_sidecar(model.directory)  # current content, not the index
            if not any(k.casefold() == wanted for k in record.keywords):
                continue
            record.keywords = normalize_keywords(change(record.keywords, wanted))
            record.updated_at = now_iso()
            write_sidecar(model.directory, record)
        except SidecarError:
            failed.append((model.title, "its record cannot be read"))
        except OSError as error:
            failed.append((model.title, error.strerror or str(error)))
        else:
            changed.append(model.directory)
    if failed:
        raise KeywordChangeIncomplete(changed, failed)
    return changed


def new_name(library: Library, old: str, new: str) -> str:
    """KEY-06, KEY-07: the name that old gets: new, or the spelling of another keyword it is merged with (Q-417).
    Raises ValueError for an empty name and one with a comma (Q-418)."""
    new = _clean(new)
    if not new:
        raise ValueError("Please enter the new name of the keyword.")
    if "," in new:
        raise ValueError("A keyword cannot contain a comma.")
    if new.casefold() == _clean(old).casefold():
        return new  # only the spelling changes
    return apply_spellings([new], [name for name, _ in library.keyword_counts()])[0]


def rename_keyword(library: Library, old: str, new: str) -> list[Path]:
    """KEY-06, KEY-07: rename old to new in every model; a model that has both keeps one."""
    new = new_name(library, old, new)
    return _change_keyword(library, old, lambda keywords, wanted: [new if k.casefold() == wanted else k for k in keywords])


def remove_keyword(library: Library, name: str) -> list[Path]:
    """KEY-10: remove the keyword from every model that has it. Categories are not keywords (CAT-12)."""
    return _change_keyword(library, name, lambda keywords, wanted: [k for k in keywords if k.casefold() != wanted])
