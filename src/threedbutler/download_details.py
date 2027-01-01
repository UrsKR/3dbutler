"""Creator, source link, license and description from the files of a download (RDM-01 to RDM-14): the text files of
Thingiverse, the PDF of Printables, the 3MF files of MakerWorld. Only reads. The files come from outside: whatever cannot
be read, is too large or has another form says nothing."""

import logging
import re
import zipfile
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, replace
from html import unescape
from pathlib import Path
from typing import BinaryIO
from unicodedata import normalize
from urllib.parse import unquote, urlsplit
from xml.etree.ElementTree import XMLPullParser

from pypdf import PdfReader

from .filetypes import is_model_file
from .licenses import recognise
from .linkfiles import is_web_url
from .naming import sanitize_name
from .sidecar import ModelRecord
from .text import one_line

logging.getLogger("pypdf").setLevel(logging.CRITICAL)  # what it says about damaged files is of no use to the user

MB = 1024 * 1024
LARGEST = {".txt": MB, ".pdf": 50 * MB}  # of a 3MF file, only the beginning is read
MODEL_HEAD = 4 * MB  # where the entries are, before the mesh
CHUNK = 64 * 1024
LONGEST_TEXT = 20_000  # of a description, characters

THINGIVERSE_README = re.compile(r"(.+) by (.+) on Thingiverse: (\S+)")  # the last " by " (AC-RDM-5)
THINGIVERSE_LICENSE = re.compile(r"This thing was created by Thingiverse user (.+), and is licensed under (.+)")
PRINTABLES_TITLE = "Printables PDF"
PRINTABLES_PAGE = re.compile(r"https?://(?:www\.)?printables\.com/model/\d+-([^/?#]+)")
PRINTABLES_CREATOR = re.compile(r"https?://(?:www\.)?printables\.com/@([^/?#]+?)(?:_\d+)?")
CATEGORY = re.compile(r"\S\s*>\s+\S")  # "Household > Office", the line after the summary
LICENSE_LINKS = 3  # the box with the license has its link six times; one in the text does not count
THINGIVERSE_MODELS = "files"  # the folder with the model files in a download; the texts are beside it (RDM-12)
THINGIVERSE_IMAGES = "images"
MAKERWORLD = "https://makerworld.com"  # RDM-09
METADATA, RESOURCES = "metadata", "resources"

INLINE_TAG = re.compile(r"</?(?:a|b|i|u|s|em|strong|span|sub|sup)\b[^<>]*>", re.IGNORECASE)
TAG = re.compile(r"<[^<>]*>")
HEADING = re.compile(r"<h([1-6])\b[^<>]*>.*?</h\1>", re.IGNORECASE | re.DOTALL)
SENTENCE_END = re.compile(r"[.!?]+[\"'”’»)\]]*(?=\s+(\S)|\s*$)")


@dataclass(frozen=True)
class Finding:
    """What one file says."""

    creator: str | None = None
    link: str | None = None
    license: str | None = None
    sentence: str | None = None
    file: str = ""  # its name, if it is one of those files
    title: str | None = None  # not in the texts of Thingiverse (RDM-11)
    category: tuple[str, ...] | None = None  # only in the PDF of Printables (PCA-01)
    readme_title: str | None = None  # of Thingiverse: counts only for a download with its folders (TDL-03)


def first_sentence(text: str) -> str | None:
    """RDM-04. A lower-case letter after the full stop means that it belongs to an abbreviation."""
    text = one_line(text)
    for end in SENTENCE_END.finditer(text):
        if not (end.group(1) or "").islower():
            return text[:end.end()]
    return text or None


def _finding(name: str, creator: str | None, link: str | None = None, license: str | None = None,
             summary: str = "") -> Finding:
    """RDM-07."""
    license = one_line(license or "")
    return Finding(one_line(creator or "") or None, link if link and is_web_url(link) else None,
                   license if recognise(license) else None, first_sentence(summary), name)


# --- Thingiverse ------------------------------------------------------------------------------------------------

def _text_file(name: str, stream: BinaryIO) -> Finding:
    text = stream.read().decode("utf-8-sig", errors="replace").strip()
    first, _, rest = text.partition("\n")
    if name.lower().endswith("readme.txt") and (found := THINGIVERSE_README.fullmatch(first.strip())):
        return replace(_finding(name, found[2], found[3], summary=rest.partition("Summary:")[2]), readme_title=one_line(found[1]) or None)
    if name.lower().endswith("license.txt") and (found := THINGIVERSE_LICENSE.match(first.strip())):
        return _finding(name, found[1], license=found[2])
    return Finding()


# --- Printables -------------------------------------------------------------------------------------------------

def _links(page) -> list[str]:
    actions = (annotation.get_object().get("/A") for annotation in page.get("/Annots") or [])
    return [str(action.get_object().get("/URI", "")) for action in actions if action]


def _license_name(link: str) -> str | None:
    """The license a link to Creative Commons stands for, as 3D Butler writes it."""
    parts = urlsplit(link)
    if (parts.hostname or "").removeprefix("www.") != "creativecommons.org":
        return None
    if found := re.match(r"/licenses/([a-z-]+)/(\d\.\d)", parts.path):
        return f"CC {found[1].upper()} {found[2]}"
    return "CC0 1.0" if re.search(r"/cc0/?$|/publicdomain/zero/1\.0", parts.path) else None


def _summary_and_category(lines: list[str]) -> tuple[str, tuple[str, ...] | None]:
    """The lines from "Summary" to the category, and the category."""
    if "Summary" not in lines:
        return "", None
    rest = lines[lines.index("Summary") + 1:]
    end = next((n for n, line in enumerate(rest) if CATEGORY.search(line)), None)
    return (" ".join(rest[:end]), _levels(rest[end])) if end is not None else ("", None)


def _levels(line: str) -> tuple[str, ...] | None:
    """PCA-01: the levels as names of folders (LIB-05), so that a "/" is no further level."""
    try:
        return tuple(sanitize_name(name) for name in line.split(">"))
    except ValueError:
        return None


def _letters(text: str) -> str:
    return "".join(c for c in normalize("NFKD", text).casefold() if c.isalnum())


def _joined(lines: list[str]) -> str:
    """The text of these lines; it is also broken after a hyphen inside a word."""
    return re.sub(r"(?<=\w)-\n", "-", "\n".join(lines)).replace("\n", " ")


def _creator_and_title(lines: list[str], address: str, account: str | None) -> tuple[str | None, str | None]:
    """The creator is above the title, both over one or several lines. address is the title as in the address of the page,
    account the creator as in that of their account."""
    if "VIEW IN BROWSER" not in lines:
        return None, None
    above = [line for line in lines[:lines.index("VIEW IN BROWSER")] if line]

    def named(before: list[str]) -> str | None:
        for count in range(1, min(3, len(before)) + 1):
            name = _joined(before[-count:])
            if account and _letters(name) == _letters(account):
                return name
        return None

    starts = range(len(above) - 1, max(0, len(above) - 10), -1)  # of the title
    for start in starts:
        if _letters("".join(above[start:])) == _letters(address):
            return named(above[:start]) or above[start - 1], _joined(above[start:])
    for start in starts:
        if name := named(above[:start]):
            return name, _joined(above[start:])
    return None, None


def _pdf_file(name: str, stream: BinaryIO) -> Finding:
    reader = PdfReader(stream)
    if (reader.metadata or {}).get("/Title") != PRINTABLES_TITLE:
        return Finding()
    links = [_links(page) for page in reader.pages]
    lines = [one_line(line) for line in reader.pages[0].extract_text().splitlines()]
    page = next(filter(None, map(PRINTABLES_PAGE.fullmatch, links[0])), None)
    account = next(filter(None, map(PRINTABLES_CREATOR.fullmatch, links[0])), None)
    licenses = Counter(filter(None, (_license_name(link) for on_page in links for link in on_page)))
    license = next((text for text, count in licenses.most_common(1) if count >= LICENSE_LINKS), None)
    creator, title = _creator_and_title(lines, unquote(page[1]) if page else "", unquote(account[1]) if account else None)
    summary, category = _summary_and_category(lines)
    return replace(_finding(name, creator, page[0] if page else None, license, summary), title=title, category=category)


# --- MakerWorld -------------------------------------------------------------------------------------------------

def _entries(stream: BinaryIO) -> dict[str, str]:
    """The metadata of a 3MF file; it is in front of the mesh, which is not read."""
    entries: dict[str, str] = {}
    with zipfile.ZipFile(stream) as archive, archive.open("3D/3dmodel.model") as model:
        parser = XMLPullParser(("start", "end"))
        for _ in range(MODEL_HEAD // CHUNK):
            chunk = model.read(CHUNK)
            parser.feed(chunk)
            for event, element in parser.read_events():
                kind = element.tag.rpartition("}")[2]
                if kind == RESOURCES:
                    return entries
                if event == "end" and kind == METADATA:
                    entries[element.get("name", "")] = (element.text or "").strip()
            if not chunk:
                break
    return entries


def _plain_text(html: str) -> str:
    """The text of a description, without the creator's advertisement in front of it."""
    if "<" not in html:  # escaped twice
        html = unescape(html)
    before, ad, rest = html.partition("<boostme>")
    html = before + rest.partition("</boostme>")[2] if ad else html
    html = html[:LONGEST_TEXT]
    texts = (one_line(unescape(TAG.sub(" ", INLINE_TAG.sub("", part)))) for part in (HEADING.sub(" ", html), html))
    return next(filter(None, texts), "")  # RDM-14


def _license_as_written(text: str) -> str | None:
    """RDM-13."""
    text = one_line(text)
    return f"CC {text}" if not recognise(text) and recognise(f"CC {text}") else text or None


def _model_file(name: str, stream: BinaryIO) -> Finding:
    entries = _entries(stream)
    if not (entries.get("Designer") and entries.get("DesignerUserId")):  # in a file that is not from there, one is empty
        return Finding()
    found = _finding(name, entries.get("Designer"), MAKERWORLD, summary=_plain_text(entries.get("Description", "")))
    return replace(found, license=_license_as_written(entries.get("License", "")), title=one_line(entries.get("Title", "")) or None)


# --- all of them ------------------------------------------------------------------------------------------------

READERS = {".txt": _text_file, ".pdf": _pdf_file, ".3mf": _model_file}


def read(name: str, stream: BinaryIO) -> Finding:
    """What the file with this name and content says."""
    kind = Path(name).suffix.lower()
    if kind not in READERS:
        return Finding()
    try:
        if stream.seek(0, 2) > LARGEST.get(kind, float("inf")):
            return Finding()
        stream.seek(0)
        return READERS[kind](name, stream)
    except Exception:  # noqa: BLE001 - RDM-07: a damaged file can fail in any way
        return Finding()


def read_all(folder: Path, names: Iterable[str] | None = None) -> list[Finding]:
    """What the files directly in the folder say, or those of names, in name order. Raises OSError for the folder only."""
    names = [path.name for path in folder.iterdir()] if names is None else [name for name in names if "/" not in name]
    found = []
    for name in sorted(names, key=str.casefold):
        if Path(name).suffix.lower() in READERS:
            try:
                with (folder / name).open("rb") as stream:
                    found.append(read(name, stream))
            except OSError:
                continue
    return found


def read_shared(folder: Path) -> list[Finding]:
    """What counts for each model made of a folder, as its link files do: the files in it that are no model files, and those
    beside it."""
    return [*read_all(folder, [path.name for path in folder.iterdir() if not is_model_file(path.name)]), *read_beside(folder)]


def thingiverse_texts(folder: Path) -> list[Finding]:
    """What the README and the license file of Thingiverse directly in the folder say; empty if there are none."""
    try:
        return [each for each in read_all(folder, [path.name for path in folder.iterdir() if path.suffix.lower() == ".txt"])
                if each.file]
    except OSError:
        return []


def read_beside(folder: Path) -> list[Finding]:
    """RDM-12: what the texts of Thingiverse beside the folder with the model files say, also for a folder in it (TDL-06)."""
    models = next((path for path in (folder, *folder.parents) if path.name.casefold() == THINGIVERSE_MODELS), None)
    return thingiverse_texts(models.parent) if models else []


def _agreed[T](values: Iterable[T | None]) -> T | None:
    """RDM-06."""
    different = set(filter(None, values))
    return different.pop() if len(different) == 1 else None


def link_of(findings: Iterable[Finding]) -> str | None:
    return _agreed(each.link for each in findings)


def title_in(findings: Iterable[Finding]) -> str | None:
    """RDM-11."""
    return _agreed(each.title for each in findings)


def category_in(findings: Iterable[Finding]) -> tuple[str, ...] | None:
    """PCA-01."""
    return _agreed(each.category for each in findings)


def folder_category(folder: Path) -> tuple[str, ...] | None:
    """PCA-01: the category that the files directly in the folder give, if it can be read."""
    try:
        return category_in(read_all(folder))
    except OSError:
        return None


def folder_title(folder: Path) -> str | None:
    """RDM-11: the title that the files directly in the folder give, if it can be read."""
    try:
        return title_in(read_all(folder))
    except OSError:
        return None


def readme_title(folder: Path) -> str | None:
    """TDL-03: the title in the README of Thingiverse."""
    return _agreed(each.readme_title for each in thingiverse_texts(folder))


def fill(record: ModelRecord, findings: Iterable[Finding]) -> None:
    """RDM-02, RDM-05: give what the files say to the empty fields of a new model."""
    findings = list(findings)
    record.creator_name = record.creator_name or _agreed(each.creator for each in findings)
    record.license = record.license or _agreed(each.license for each in findings)
    if not record.source_urls and (link := link_of(findings)):
        record.source_urls = [link]
    if not record.description and (sentence := _agreed(each.sentence for each in findings)):
        file = next(each.file for each in findings if each.sentence == sentence)
        record.description = f"{sentence}\n(from {file})"  # RDM-04
