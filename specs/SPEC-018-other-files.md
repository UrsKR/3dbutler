# SPEC-018: Other files

- Status: Implemented (2026-12-15; deferred and withdrawn requirements excluded). Earlier: Approved (2026-12-14, scope of build step 2 per docs/roadmap.md).
- Related: SPEC-003, SPEC-006, SPEC-019 (license and readme files, deferred), SPEC-020 to SPEC-026 (further file types, deferred)

## Purpose

Model directories contain more than model files: PDFs of the download page,
READMEs, licenses, ZIP archives, slicer projects, source links. 3D Butler lists
them so that the user sees everything that belongs to a model, without
interpreting them yet.

## Definition

An **other file** is every non-hidden file directly in a model directory that
is neither a CAD file nor a printable file (SPEC-003), except the sidecar.
File types for which a deferred spec exists (SPEC-020 to SPEC-026) are other
files until that spec is implemented. Exception: `.webloc` / `.url` / `.desktop`
link files are read as source links (SPEC-004 ADD-06) and still listed.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OTH-01 | The system shall list other files on the details page as their own group in the file list (DET-04, DET-16), with name, extension, size and modification date. Images have a group of their own (SPEC-046 IMG-07). | Must |
| OTH-02 | The system shall allow opening an other file with the operating system's default application. | Must |
| OTH-03 | The system shall allow adding other files to a model (FIL-05). Deleting them from 3D Butler: SPEC-029 TRS-01 (step 3++). | Must |
| OTH-04 | The system shall never extract, convert or modify other files (ZIP files stay as they are, Q-038). | Must |
| OTH-05 | Other files shall not count as model files: a directory with only other files is not a discovery candidate (ADD-01). | Must |
| OTH-06 | The overview's file type filter (OVR-08) shall offer "other files". | Should |

## Acceptance criteria

- **AC-1** (OTH-01): Given a model directory with `a.stl`, `info.pdf`, `parts.zip`, when the details page opens, then `info.pdf` and `parts.zip` are listed in the group "Other files".
- **AC-2** (OTH-02): Given `info.pdf`, when the user chooses "open", then it opens in the default PDF viewer.
- **AC-3** (OTH-04): Given `parts.zip`, when the model is loaded, edited and saved, then `parts.zip` is unchanged and nothing has been extracted.
- **AC-4** (OTH-05): Given a directory with only `notes.txt`, when discovery runs, then it is not a candidate.

## Out of scope

- Showing the content of README and LICENSE files (SPEC-019)
- ZIP extraction (ADD-31)
