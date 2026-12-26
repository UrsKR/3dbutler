# SPEC-003: Model files and file types

- Status: Implemented (2026-12-15; deferred and withdrawn requirements excluded). Earlier: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md).
  Revised 2026-12-14: FIL-06 deferred to SPEC-029; FIL-09 extended to "show in file manager" as the replacement for now (Q-080); approved 2026-12-14.
- Related: SPEC-001, SPEC-009, SPEC-010

## Purpose

A model consists of several files of different types: editable CAD sources
and printable files derived from them. 3D Butler must know which is which.

## Supported file types (first version)

| Category | Format | Extension | Preview (SPEC-009) | Slicer (SPEC-010, withdrawn) |
|----------|--------|-----------|--------------------|-------------------|
| CAD | FreeCAD document | `.FCStd` | placeholder (FreeCAD preview deferred, SPEC-012) | no |
| Printable | 3D Manufacturing Format | `.3mf` | interactive 3D | yes |
| Printable | Stereolithography | `.stl` (ASCII and binary) | interactive 3D | yes |
| Other | any other file (see SPEC-018) | any | no | no |

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FIL-01 | The system shall allow any number of files per model. | Must |
| FIL-02 | The system shall classify each file by its extension (case-insensitive) into CAD, Printable or Other, according to the table above. | Must |
| FIL-03 | The system shall determine the files of a model from the files directly in its model directory (no sub-directories, Q-024), not from a separately maintained list, so that files added outside 3D Butler are picked up. (Revised by SPEC-059 SUB-01: files in sub-folders belong to the model too.) Hidden files and the sidecar itself are excluded (LIB-18). | Must |
| FIL-04 | The system shall show for each file: name, category, format, size and modification date. | Must |
| FIL-05 | The system shall allow adding files from anywhere on the computer to an existing model (copied into the model directory). | Must |
| FIL-05a | Adding never overwrites: a file whose name already exists in the model (ignoring case, including `3dbutler.json`) gets a number, e.g. `clip (2).stl` (LIB-05). Names are made valid on all platforms; hidden files are skipped. If copying fails, none of the files of that action remain. Link files added this way are not read as source links. (proposed in step 2f, confirmed by the user 2026-12-14) | Must |
| FIL-06 | The system shall allow removing a file from a model (after confirmation). | Moved to SPEC-029 TRS-01 (Draft, step 3++, Q-118) |
| FIL-07 | The system shall allow renaming a file. | Could |
| FIL-08 | The file type registry shall be extensible so that further formats (e.g. STEP, OBJ, `.gcode`/`.bgcode`) can be added later without changing the data model. | Should |
| FIL-09 | The system shall offer "Show in file manager" for the model directory: it opens the directory in the system file manager (macOS: `open <directory>`, verified; Windows: `explorer <directory>`, to verify; Linux: `xdg-open <directory>`, to verify), encapsulated in the platform layer (NFR-04). There is no per-file "show" button, to keep the file list uncluttered (decided by the user 2026-12-14). Until SPEC-029, this is how the user removes files: in the file manager, followed by a rescan (Q-080). | Must |
| FIL-10 | The system shall allow opening a CAD file in its default application (FreeCAD). | Should |
| FIL-11 | "Open" shall not be offered for program and script files (e.g. `.app`, `.exe`, `.bat`, `.cmd`, `.command`, `.sh`, `.ps1`, `.msi`, `.jar`, `.scr`, `.vbs`), so that a downloaded model folder cannot start a program through 3D Butler; the folder can still be shown in the file manager (FIL-09). Only files of the model (FIL-03, SPEC-059 SUB-01) can be opened or shown. (proposed in step 2f, confirmed by the user 2026-12-14) | Must |

## Acceptance criteria

- **AC-1** (FIL-02): Given files `a.FCStd`, `b.3MF`, `c.stl`, `d.pdf`, when the model is loaded, then they are classified as CAD, Printable, Printable, Other.
- **AC-2** (FIL-03): Given a model, when a file `extra.stl` is copied into its directory via Finder and the model is reloaded, then `extra.stl` is listed.
- **AC-4** (FIL-03): Given a model directory containing `.DS_Store` and `3dbutler.json`, when its files are listed, then neither appears.
- **AC-3** (FIL-05): Given "Edit files" (SPEC-063 INE-26), when the user adds a file, then it is copied into the model directory and listed.
- **AC-5** (FIL-05a): Given the model has `clip.stl`, when the user adds another `clip.stl`, then the model has `clip.stl` (unchanged) and `clip (2).stl`.
- **AC-6** (FIL-11): Given the model folder contains `setup.command`, when the details page opens, then `setup.command` has no "Open" button.
- **AC-7** (FIL-09): Given the details page, when the user chooses "Show folder in file manager", then the model directory opens in the file manager; the file list has no per-file "show" buttons.

## Out of scope

- Conversion between formats (e.g. FCStd to STL export)
- Tracking which printable file was derived from which CAD file (Q-010)

## Open questions

- Q-010: answered: not now; matching part names show the relation informally.
- Q-011: answered: no sub-directories; all files of a model lie directly in its directory.
- Q-036: answered: one deferred spec per further file type (SPEC-020 to SPEC-026); until then they are other files (SPEC-018).
