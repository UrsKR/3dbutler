"""Adding files to an existing model (SPEC-003 FIL-05, FIL-05a; SPEC-018 OTH-03)."""

import shutil
from pathlib import Path

from .filetypes import is_ignored
from .importer import UploadedFile, _base_name
from .naming import sanitize_name, unique_name


def add_files(directory: Path, uploads: list[UploadedFile]) -> list[str]:
    """Copy the uploads into the model directory; returns the names they got. Never overwrites."""
    existing = {entry.name for entry in directory.iterdir()}  # includes the sidecar
    written: list[Path] = []
    try:
        for upload in uploads:
            base = _base_name(upload.filename)  # no path components
            if not base or is_ignored(base):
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
