"""Import dialog: creating a model from files anywhere on the computer.

DLG-20, ADD-06, ADD-11 to ADD-13; LIB-05; CAT-02, CAT-09.
"""

import contextlib
import os
import re
import shutil
from contextlib import nullcontext
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import BinaryIO

from .category_paths import parse_levels, resolve_levels
from .editing import parse_source_links
from .filetypes import is_ignored, is_model_file, model_types_text
from .groups import GroupRecord
from .library import check_root, is_record_name
from .linkfiles import is_link_file, is_web_url, read_link_file
from .metadata_extract import (
    apply_diff_to_record,
    extract_from_folder_name,
    extract_model_metadata,
    merge_extracted,
    plan_metadata_update,
)
from .naming import sanitize_name, unique_dir_name, unique_name
from .placing import add_complete
from .sidecar import ModelRecord, normalize_keywords, write_sidecar
from .subfolders import set_part_names
from .text import one_line


class ImportRejected(ValueError):
    """The selection cannot become a model (e.g. no model file, ADD-13)."""


@dataclass
class UploadedFile:
    filename: str
    stream: BinaryIO | None = None
    source: Path | None = None  # in place of stream: opened only while it is copied
    folder: str = ""  # the sub-folder of the model it goes to, "/" between levels (SUB-08)

    @classmethod
    def from_model(cls, directory: Path, name: str) -> "UploadedFile":
        """A file of the model folder to copy; name as in library.model_files."""
        path = PurePosixPath(name)
        return cls(path.name, source=directory / name, folder="" if len(path.parts) == 1 else str(path.parent))

    def open(self):
        return self.source.open("rb") if self.source else nullcontext(self.stream)

    def copy_to(self, target: Path) -> None:
        """Never overwrites. The copy of a file on the disk keeps its date (Q-431); an upload has none."""
        with self.open() as stream, target.open("xb") as out:
            shutil.copyfileobj(stream, out, length=1024 * 1024)
        if self.source:
            stat = self.source.stat()
            with contextlib.suppress(OSError):  # not every file system can
                os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns))


@dataclass
class Details:
    """What an imported folder brings along (CLN-17); read by import_details.py. File names are those of the
    source."""

    record: "ModelRecord | GroupRecord | None" = None  # None: there are none, or they cannot be read
    file_info: dict[str, dict] = field(default_factory=dict)  # part names from the models inside
    left_out: list[str] = field(default_factory=list)  # what is not taken over, for the user

    def spell(self, spelling: dict[str, str]) -> None:
        """KEY-04a: keywords as the library spells them (lower case -> spelling)."""
        if isinstance(self.record, ModelRecord):
            self.record.keywords = [spelling.setdefault(k.casefold(), k) for k in normalize_keywords(self.record.keywords)]

    def fill(self, record: "ModelRecord | GroupRecord", names: dict[str, str]) -> None:
        """Give the details to a new record; names: file in the source -> copied file (LIB-05)."""
        info = (self.record.file_info if self.record else {}) | self.file_info
        record.file_info = {names[name]: dict(entry) for name, entry in info.items() if name in names}
        if self.record:
            record.description, record.extra = self.record.description, dict(self.record.extra)
            record.preview_file = names.get(self.record.preview_file)
        if isinstance(self.record, ModelRecord) and isinstance(record, ModelRecord):
            record.creator_name, record.license = one_line(self.record.creator_name or "") or None, self.record.license
            record.keywords = list(self.record.keywords)
            record.source_urls = [url for url in self.record.source_urls if is_web_url(url)]


def _base_name(filename: str) -> str:
    """Drop any path components (both / and \\ separators) from an uploaded name.

    Only separators count; a colon is kept (it is replaced later by sanitize_name).
    """
    return re.split(r"[\\/]", filename)[-1]


def refuse_records(names: list[str]) -> None:
    """DLG-26 (Q-427): "Add model" takes no files of 3D Butler itself."""
    found = [base for name in names if is_record_name(base := _base_name(name))]
    if found:
        own = "is a file" if len(found) == 1 else "are files"
        raise ImportRejected(f"{', '.join(found)} {own} of 3D Butler itself. To take over whole folders with their "
                             "3D Butler details, use “Add folder”.")


def plan_target(root: Path, title: str, levels, group_dir: Path | None = None) -> tuple[Path, list[Path]]:
    """The new model directory and the directories that do not exist yet, outermost first.

    levels is the category path (DEP-06); existing levels are reused ignoring case (CAT-09), and
    a level that is a model or group folder is refused (PathRefused). The model directory name follows LIB-05 with
    a collision suffix. With group_dir, the model is created in that group folder and the path is not used
    (DLG-23).
    """
    resolved = [] if group_dir else resolve_levels(root, levels)
    parent = resolved[-1].folder if resolved else group_dir or root
    created = [level.folder for level in resolved if not level.exists]
    model_dir = parent / unique_dir_name(parent, sanitize_name(title))
    created.append(model_dir)
    return model_dir, created


def import_model(root: Path, title: str, files: list[UploadedFile], *, category: str | None = None,
                 keywords: list[str] | None = None, description: str = "",
                 source_urls: list[str] | None = None,
                 group_dir: Path | None = None, details: Details | None = None) -> Path:
    """Create a new model directory with copies of the given files. Returns the directory. category is the
    whole path (DEP-06). With group_dir, in that group folder (DLG-23). With
    details that have a record, those count instead of the link files, keywords and description (CLN-17)."""
    check_root(root)
    title = one_line(title)  # MOD-02
    record = ModelRecord.new(title)  # raises ValueError for an empty title (MOD-02)
    levels = parse_levels(category)  # CAT-09

    selected = [f for f in files if _base_name(f.filename) and not is_ignored(_base_name(f.filename))]
    if not any(is_model_file(_base_name(f.filename)) for f in selected):
        raise ImportRejected(f"Please select at least one model file ({model_types_text()}).")

    try:
        urls = parse_source_links("\n".join(source_urls or []))  # ADD-12, DET-05b
    except ValueError as error:
        raise ImportRejected(str(error)) from error
    return add_complete(root, lambda: plan_target(root, record.title, levels, group_dir),
                        lambda folder: write_model(folder, record, selected, urls, keywords, description, details))


def write_model(model_dir: Path, record: ModelRecord, files: list[UploadedFile], urls: list[str],
                keywords: list[str] | None = None, description: str = "",
                details: Details | None = None) -> dict[str, str]:
    """Create model_dir with copies of the files and the sidecar; for add_complete (ADD-45). Returns the names of the copies by those in the source."""
    model_dir.mkdir()
    taken: dict[str, set[str]] = {}
    copied: dict[str, str] = {}
    urls = list(urls)
    for upload in files:
        folder = "/".join(sanitize_name(level) for level in upload.folder.split("/")) if upload.folder else ""
        names = taken.setdefault(folder.casefold(), set())
        name = unique_name(names, sanitize_name(_base_name(upload.filename)))
        names.add(name)
        (model_dir / folder).mkdir(parents=True, exist_ok=True)
        target = model_dir / folder / name
        upload.copy_to(target)
        old = _base_name(upload.filename)
        copied[f"{upload.folder}/{old}" if upload.folder else old] = f"{folder}/{name}" if folder else name
        if is_link_file(name) and not folder:
            url = read_link_file(target)
            if url:
                urls.append(url)
    record.source_urls = list(dict.fromkeys(u for u in urls if is_web_url(u)))
    record.keywords = normalize_keywords(keywords or [])
    record.description = description.strip()
    if details:
        details.fill(record, copied)
    source_paths = [upload.source for upload in files if upload.source is not None]
    extracted = extract_model_metadata(model_dir, source_paths=source_paths)
    if source_paths:
        extracted = merge_extracted([extracted, extract_from_folder_name(source_paths[0].parent)])
    apply_diff_to_record(record, plan_metadata_update(record, extracted))
    set_part_names(record, copied.values())  # SUB-03
    write_sidecar(model_dir, record)
    return copied
