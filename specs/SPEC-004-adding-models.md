# SPEC-004: Adding, discovering and importing models

- Status: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md)
- Related: SPEC-001, SPEC-003, SPEC-013 (foundry import, deferred), SPEC-014 (groups, deferred)

## Purpose

Defines how models get into the library. The first version has three ways
(confirmed by the user, Q-013):

1. **Discovery:** the user puts model directories into the library by hand
   (e.g. via Finder); 3DButler finds them on demand.
2. **Import dialog:** the user creates one model from files located anywhere
   on the computer.
3. **Bulk import:** the user imports all models below a given directory.

Import from foundry sites is specified separately in SPEC-013 (deferred).

## Terms

- **Candidate directory:** a directory that contains at least one supported
  model file (SPEC-003: CAD or printable) directly in it and has no sidecar
  file yet. Only the files directly in it belong to the model (Q-024).
  Sub-directories are examined separately; handling of candidates inside
  other candidates or models: Q-033.

## User stories

- As a maker, I want to drop downloaded model folders into my library with
  Finder and have 3DButler pick them up when I ask it to.
- As a maker, I want to create a model from files anywhere on my disk without
  first moving them into the library by hand.
- As a maker, I want to import a whole existing folder of models in one go.

## Note on file selection in the browser

Because the UI runs in the browser (ADR-0001), the import dialog (ADD-10) uses
the browser's file picker and uploads the selected files to the local backend,
which writes them into the library. For bulk import (ADD-20), the user types or
pastes the source directory path, which the backend reads directly.

## Requirements

### Discovery (in the library)

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-01 | The system shall offer a "discover new models" action that scans the library root for candidate directories. The scan runs only when the user triggers it; there is no background or continuous scanning. | Must |
| ADD-02 | The system shall show the discovered candidates as a list (directory path, number and types of files) and let the user select which ones to adopt. | Must |
| ADD-03 | When a candidate is adopted, the system shall create a sidecar file in the directory, using the directory name (trimmed) as the initial title. Files are neither moved nor renamed, and the directory is not renamed, even if its name does not follow LIB-05. | Must |
| ADD-04 | The system shall allow adopting all candidates at once. | Should |
| ADD-05 | The system shall allow marking a candidate as "ignore", so that it is not offered again. (Storage of the ignore list: outside the library, LIB-09.) | Could |
| ADD-06 | When adopting or importing a directory, the system shall read link files (`.webloc` on macOS, `.url` on Windows, `.desktop` link entries on Linux) and pre-fill their URLs as source links, for the user to confirm (Q-035). The link files themselves stay in place. | Must |
| ADD-07 | Discovery shall report, besides candidates, everything that needs the user's attention, without changing it (Q-039): (a) nested candidates or models (LIB-13); (b) candidates deeper than category/subcategory (CAT-08); (c) files lying outside any model directory, e.g. in the library root or in category directories; (d) empty directories; (e) directory names with leading/trailing spaces or characters invalid on other platforms; (f) directories with only other files (e.g. only OBJ). | Must |

### Import dialog (single model, from anywhere)

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-10 | The system shall offer a "new model" dialog in which the user enters a title and selects one or more files from anywhere on the computer. | Must |
| ADD-11 | The system shall copy the selected files into a new model directory in the category and subcategory the user chooses (SPEC-017; directory name per LIB-05) and create the sidecar. The original files remain unchanged. | Must |
| ADD-12 | The dialog shall allow entering keywords, description and source link at creation time. | Should |
| ADD-13 | The system shall reject the import if none of the selected files is a supported model file, with an explanation. Other files (images, PDFs, ...) are accepted in addition to at least one model file. | Must |

### Bulk import (below a given directory)

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-20 | The system shall offer a "bulk import" action in which the user specifies a source directory outside the library, typed or chosen with the path picker (SET-09, Q-063). | Must |
| ADD-21 | The system shall scan the source directory recursively and list every candidate directory found, with a preview of the resulting model directory name. | Must |
| ADD-22 | The user shall be able to deselect candidates before the import starts. | Must |
| ADD-23 | The system shall copy each selected candidate into its own new model directory and create its sidecar, using the source directory name as the initial title. The user assigns category and subcategory per candidate or for all at once; as a default, the first two directory levels below the source directory are proposed as category and subcategory. | Must |
| ADD-24 | The system shall report the result: imported models, skipped candidates and errors (e.g. unreadable files), and continue with the remaining candidates after an error. | Must |
| ADD-25 | The system shall refuse a source directory that lies inside the library root (use discovery instead). | Must |
| ADD-26 | The system shall warn when a candidate appears to be already in the library (same file names and sizes). | Could |

### Later (not in the first version)

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-30 | Drag and drop of files onto the application window. | Deferred |
| ADD-31 | Import of ZIP archives (extract into the new model directory). | Deferred |
| ADD-32 | Move instead of copy on import. | Deferred (Q-025: copy only) |

## Acceptance criteria

- **AC-1** (ADD-01, ADD-02): Given the library contains a new directory `<root>/hook/` with `hook.stl` and no sidecar, when the user runs "discover new models", then `hook` is listed as a candidate.
- **AC-2** (ADD-01): Given no user action, when files are added to the library via Finder, then 3DButler does not change anything in the library.
- **AC-3** (ADD-03): Given the candidate `hook`, when the user adopts it, then `<root>/hook/3dbutler.json` exists with title "hook", and `hook.stl` is unchanged and in the same place.
- **AC-4** (ADD-10, ADD-11): Given the "new model" dialog, when the user enters "Cable Clip" and selects `~/Downloads/clip.stl`, then `<root>/cable-clip/clip.stl` and `<root>/cable-clip/3dbutler.json` exist, and `~/Downloads/clip.stl` is unchanged.
- **AC-5** (ADD-13): Given the dialog, when only `readme.pdf` is selected, then the import is refused with the message that at least one model file is required.
- **AC-6** (ADD-21, ADD-23): Given a source directory with sub-directories `a/` (with `a.stl`) and `b/` (with `b.3mf`), when the user runs bulk import and confirms, then two models `a` and `b` exist in the library.
- **AC-7** (ADD-24): Given one of three candidates contains an unreadable file, when bulk import runs, then the other two are imported and the error is reported.
- **AC-8** (ADD-25): Given a source directory inside the library root, when the user starts bulk import, then it is refused with a hint to use discovery.

## Out of scope

- Continuous file system watching
- Import from foundry sites (SPEC-013)
- Groups (SPEC-014)

## Open questions

- Q-024: answered: no sub-directories per file type; a model's files lie directly in its directory.
- Q-028: answered: visible `3dbutler.json` is acceptable.
- Q-025: answered: copy.
- Q-033: answered: B, report as conflict; the user sorts them.
- Q-035: answered: yes, see ADD-06.
- Q-039: answered: report them, see ADD-07.
