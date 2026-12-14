"""Import dialog: creating a model from files anywhere on the computer.

SPEC-004 ADD-06, ADD-10 to ADD-13; LIB-05; CAT-02, CAT-09.
"""

import re
import shutil
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import BinaryIO

from .editing import parse_source_links
from .filetypes import is_ignored, is_model_file
from .library import check_root
from .linkfiles import is_link_file, is_web_url, read_link_file
from .naming import names_equal, sanitize_name, unique_dir_name, unique_name
from .sidecar import ModelRecord, write_sidecar


class ImportRejected(ValueError):
    """The selection cannot become a model (e.g. no model file, ADD-13)."""


@dataclass
class UploadedFile:
    filename: str
    stream: BinaryIO


def normalize_keywords(keywords: list[str]) -> list[str]:
    """KEY-02, KEY-03: trim, collapse whitespace, no case-insensitive duplicates."""
    result: list[str] = []
    seen: set[str] = set()
    for keyword in keywords:
        cleaned = re.sub(r"\s+", " ", keyword).strip()
        if cleaned and cleaned.casefold() not in seen:
            seen.add(cleaned.casefold())
            result.append(cleaned)
    return result


def _base_name(filename: str) -> str:
    """Drop any path components (both / and \\ separators) from an uploaded name."""
    return PureWindowsPath(filename).name


def _resolve_folder(parent: Path, name: str) -> Path:
    """Use an existing directory whose name matches (CAT-09), otherwise a new sanitized one."""
    if parent.is_dir():
        for entry in parent.iterdir():
            if entry.is_dir() and names_equal(entry.name, name):
                return entry
    return parent / sanitize_name(name)


def plan_target(root: Path, title: str, category: str | None,
                subcategory: str | None) -> tuple[Path, list[Path]]:
    """The new model directory and the directories that do not exist yet, outermost first.

    Existing category and subcategory directories are reused ignoring case (CAT-09);
    the model directory name follows LIB-05 with a collision suffix.
    """
    parent = root
    created: list[Path] = []
    for folder in (category, subcategory):
        if folder:
            parent = _resolve_folder(parent, folder)
            if not parent.exists():
                created.append(parent)
    model_dir = parent / unique_dir_name(parent, sanitize_name(title))
    created.append(model_dir)
    return model_dir, created


def import_model(root: Path, title: str, files: list[UploadedFile], *, category: str | None = None,
                 subcategory: str | None = None, keywords: list[str] | None = None,
                 description: str = "", source_urls: list[str] | None = None) -> Path:
    """Create a new model directory with copies of the given files. Returns the directory."""
    check_root(root)
    record = ModelRecord.new(title)  # raises ValueError for an empty title (MOD-02)
    category = (category or "").strip() or None
    subcategory = (subcategory or "").strip() or None
    if subcategory and not category:
        raise ValueError("A subcategory needs a category.")

    selected = [f for f in files if _base_name(f.filename) and not is_ignored(_base_name(f.filename))]
    if not any(is_model_file(_base_name(f.filename)) for f in selected):
        raise ImportRejected("Please select at least one model file (FCStd, 3MF or STL).")

    try:
        urls = parse_source_links("\n".join(source_urls or []))  # ADD-12, DET-05b
    except ValueError as error:
        raise ImportRejected(str(error)) from error
    model_dir, created = plan_target(root, record.title, category, subcategory)

    try:
        model_dir.mkdir(parents=True)
        names: set[str] = set()
        for upload in selected:
            name = unique_name(names, sanitize_name(_base_name(upload.filename)))
            names.add(name)
            target = model_dir / name
            with target.open("xb") as out:
                shutil.copyfileobj(upload.stream, out, length=1024 * 1024)
            if is_link_file(name):
                url = read_link_file(target)
                if url:
                    urls.append(url)
        record.source_urls = list(dict.fromkeys(u for u in urls if is_web_url(u)))
        record.keywords = normalize_keywords(keywords or [])
        record.description = description.strip()
        write_sidecar(model_dir, record)
    except BaseException:
        for directory in reversed(created):
            shutil.rmtree(directory, ignore_errors=True)
        raise
    return model_dir
