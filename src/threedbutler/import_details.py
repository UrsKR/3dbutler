"""The details that an imported folder brings along in its records (CLN-17). Only reads; the records are
data from outside, so values of a wrong kind are left out."""

from pathlib import Path

from .combining import SINGLE
from .combining import propose as combined
from .download_details import folder_title, read_beside, readme_title
from .groups import GROUP_RECORD_NAME, GroupRecord, read_group_record
from .importer import Details
from .library import Reason, download_folder, model_folders
from .sidecar import SIDECAR_NAME, ModelRecord, SidecarError, read_sidecar
from .subfolders import in_sub_folder, moved_info
from .text import listed, one_line

UNREADABLE = "all details, since the record cannot be read"


def _checked(record):
    """The record without values of a wrong kind."""
    def strings(values) -> list[str]:
        return [v for v in values if isinstance(v, str)] if isinstance(values, list) else []

    if not isinstance(record.description, str):
        record.description = ""
    if not isinstance(record.preview_file, str):
        record.preview_file = None
    info = record.file_info if isinstance(record.file_info, dict) else {}
    record.file_info = {name: entry for name, entry in info.items() if isinstance(entry, dict)}
    if isinstance(record, ModelRecord):
        record.keywords, record.source_urls = strings(record.keywords), strings(record.source_urls)
        for name in ("creator_name", "license"):
            if not isinstance(getattr(record, name), str):
                setattr(record, name, None)
    return record


def _own(folder: Path) -> tuple[ModelRecord | GroupRecord | None, bool]:
    """The record in the folder itself, and whether there is one that cannot be read. A model's record wins."""
    for name, read in ((SIDECAR_NAME, read_sidecar), (GROUP_RECORD_NAME, read_group_record)):
        if (folder / name).is_file():
            try:
                return _checked(read(folder, strict=False)), False
            except SidecarError:
                return None, True
    return None, False


def title_of(folder: Path) -> str:
    """The title a folder brings along in its record or a file (RDM-11, TDL-03), otherwise its name."""
    record = _own(folder)[0]
    if record:
        return one_line(record.title)  # MOD-02
    return one_line(folder_title(folder) or download_folder(folder) and readme_title(folder) or folder.name)


def _inner(folder: Path) -> list[Path]:
    """The folders with a record of their own inside, at any depth."""
    found = []
    for name in model_folders(folder)[1]:
        found += [folder / name, *_inner(folder / name)]
    return found


def one_model(folder: Path, reason: Reason | None = None) -> Details:
    """The folder as one model; reason says why it is unclear."""
    record, unreadable = _own(folder)
    details = Details(record if isinstance(record, ModelRecord) else None, found=read_beside(folder))
    if unreadable:
        details.left_out.append(UNREADABLE)
    if reason is Reason.MODELS:
        try:
            proposal = combined(folder.parent, folder)
        except (SidecarError, ValueError):
            details.left_out.append(UNREADABLE)
        else:  # Q-350: what differs is left out
            details.record = _checked(proposal.record)
            if differ := [SINGLE[name] for name in proposal.choices]:
                details.left_out.append(
                    f"the {listed(differ)}, which {'differs' if len(differ) == 1 else 'differ'} between the models")
        return details
    titles = []
    for inner in _inner(folder):  # CLN-07: only the part names given there stay
        old = _own(inner)[0]
        titles.append(title_of(inner))
        if old:
            details.file_info |= moved_info(old, inner.relative_to(folder).as_posix())
    if titles:
        details.left_out.append(f"the details of {listed(titles)}")
    return details


def group(folder: Path) -> Details:
    """What the group made of the folder takes over: from a group record, or what a group can hold of a model's."""
    record, unreadable = _own(folder)
    details = Details(record, left_out=[UNREADABLE] if unreadable else [])
    if isinstance(record, ModelRecord):
        lost = [label for label, value in (("keywords", record.keywords), ("creator", record.creator_name),
                                           ("license", record.license), ("source links", record.source_urls)) if value]
        if lost:
            details.left_out.append(f"{listed(lost)}, which a group does not have")
        record.file_info = {name: info for name, info in record.file_info.items() if not in_sub_folder(name)}
    return details
