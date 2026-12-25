"""Combining the models of a folder into one (SPEC-050 CLN-12, CLN-13): propose() says what the one model would be,
combine() replaces the models' records by its record. No file moves; the former models become parts (SPEC-059)."""

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .filetypes import is_ignored
from .ignoring import IGNORE_NAME, ask_again, folder_ignored, kept_separate
from .library import Question, Reason, list_files, model_files
from .parts import part_names
from .sidecar import SIDECAR_NAME, ModelRecord, SidecarError, read_sidecar, write_sidecar
from .sorting import look, remove_record
from .splitting import take_back
from .subfolders import moved_info, set_part_names

# The details of which one is taken over -> what a message calls them
SINGLE = {"description": "description", "creator_name": "creator", "license": "license"}

# Replaceable in tests to simulate failures (CLN-08).
_write = write_sidecar
_remove = os.unlink


class CombineRefused(ValueError):
    """The models were not combined; nothing was changed."""


class ModelsChanged(CombineRefused):
    """The folder is not as it was when the page was opened."""


@dataclass
class Proposal:
    record: ModelRecord  # the one model; without the details that the user has to choose
    models: list[str]  # the titles of the models it is made of
    folders: list[Path]  # and their folders
    choices: dict[str, list[tuple[str, list[str]]]]  # detail -> its different values, with the models that have them
    files: list[tuple[str, str]]  # all files with their part names
    stamp: str  # identifies what the page was made from


def combinable(folder: Path) -> bool:
    """CLN-13: the folder holds nothing but models, at least two, directly in it. Raises OSError."""
    if (folder / SIDECAR_NAME).is_file() or list_files(folder):
        return False
    inner = [p for p in folder.iterdir() if p.is_dir() and not is_ignored(p.name) and not folder_ignored(p)]
    return len(inner) >= 2 and all((p / SIDECAR_NAME).is_file() for p in inner)


def _joined(lists) -> list[str]:
    """All entries once, ignoring case, in the order met."""
    found: dict[str, str] = {}
    for entry in (entry for each in lists for entry in each):
        found.setdefault(entry.casefold(), entry)
    return list(found.values())


def propose(root: Path, folder: Path) -> Proposal:
    """Only reads. Raises OSError or SidecarError if the models cannot be read, CombineRefused if they cannot be
    combined."""
    view = look(root, Question(folder, Reason.MODELS))
    if not view.models or view.groups or view.record or any(path.parent != folder for path, _ in view.models):
        raise CombineRefused(f"{folder.name} does not hold models that can be combined.")
    old = [(path.name, read_sidecar(path)) for path, _ in view.models]
    record = ModelRecord.new(folder.name)
    record.keywords = _joined(r.keywords for _, r in old)
    record.source_urls = _joined(r.source_urls for _, r in old)
    record.created_at = min((r.created_at for _, r in old if r.created_at), default=record.created_at)
    record.preview_file = next((f"{name}/{r.preview_file}" for name, r in old if r.preview_file), None)
    names = [f.name for f in model_files(folder)]
    for name, r in old:
        record.file_info |= moved_info(r, name)
        record.extra = {**r.extra, **record.extra}
        names += [f"{name}/{f.name}" for f in model_files(folder / name)]
    set_part_names(record, names)
    choices = {}
    for detail in SINGLE:
        values: dict[str, list[str]] = {}
        for _, r in old:
            if value := getattr(r, detail):
                values.setdefault(value, []).append(r.title)
        if len(values) == 1:
            setattr(record, detail, next(iter(values)))
        elif values:
            choices[detail] = list(values.items())
    parts = part_names(record.file_info)
    return Proposal(record, [r.title for _, r in old], [path for path, _ in view.models], choices,
                    [(name, parts.get(name, "")) for name in sorted(names, key=lambda n: ("/" in n, n.casefold()))],
                    view.stamp)


def combine(root: Path, folder: Path, chosen: dict[str, int], seen: str) -> ModelRecord:
    """Combine the models as proposed; chosen gives the number of the value for each detail in Proposal.choices, seen
    the stamp of the page. Raises CombineRefused and leaves everything as it was if that is not possible (CLN-08)."""
    undo: list[Callable[[], None]] = []
    try:
        proposal = propose(root, folder)
        if proposal.stamp != seen:
            raise ModelsChanged(f"{folder.name} has changed since the page was opened. Nothing was changed.")
        record = proposal.record
        for detail, values in proposal.choices.items():
            if not 0 <= chosen.get(detail, -1) < len(values):
                raise CombineRefused(f"Please choose the {SINGLE[detail]}.")
            setattr(record, detail, values[chosen[detail]][0])
        undo.append(lambda: (folder / SIDECAR_NAME).unlink(missing_ok=True))
        _write(folder, record)
        for path in proposal.folders:  # not those in hidden or ignored folders
            remove_record(path / SIDECAR_NAME, undo, _remove)
        if kept_separate(folder):
            note = (folder / IGNORE_NAME).read_bytes()
            undo.append(lambda: (folder / IGNORE_NAME).write_bytes(note))
            ask_again(folder, separate=True)  # nothing is separate any more
    except (OSError, SidecarError) as error:
        left = take_back(undo)
        done = "Not everything could be put back; please check the folder." if left else "Nothing was changed."
        reason = getattr(error, "strerror", None) or error
        raise CombineRefused(f"The models in {folder.name} could not be combined: {reason}. {done}") from None
    return record
