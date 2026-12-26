"""Adding files to an existing model (SPEC-003 FIL-05, FIL-05a; SPEC-018 OTH-03)."""

import shutil
from collections.abc import Iterable
from pathlib import Path

from .filetypes import is_ignored
from .importer import UploadedFile, _base_name
from .library import is_record_name
from .naming import sanitize_name, unique_name


def left_out(names: Iterable[str]) -> list[str]:
    """FIL-05a (Q-409, Q-427): the hidden files, system files and files of 3D Butler among them, which are not added."""
    return [base for name in names if is_ignored(base := _base_name(name)) or is_record_name(base)]


def add_files(directory: Path, uploads: list[UploadedFile]) -> list[str]:
    """Copy the uploads into the model directory; returns the names they got. Never overwrites."""
    existing = {entry.name for entry in directory.iterdir()}  # includes the sidecar
    written: list[Path] = []
    try:
        for upload in uploads:
            base = _base_name(upload.filename)  # no path components
            if not base or is_ignored(base) or is_record_name(base):
                continue
            name = unique_name(existing, sanitize_name(base))
            existing.add(name)
            target = directory / name
            with target.open("xb") as out:
                written.append(target)
                shutil.copyfileobj(upload.stream, out, length=1024 * 1024)
    except BaseException:
        for path in written:
            path.unlink(missing_ok=True)
        raise
    return [path.name for path in written]
