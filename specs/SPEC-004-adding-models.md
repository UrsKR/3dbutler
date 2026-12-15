# SPEC-004: Adding, discovering and importing models

- Status: Partly implemented (step 1, 1d; discovery and bulk import follow in step 4). Earlier: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md).
  Revised 2026-12-14: ADD-40 to ADD-47 (importing a single folder from anywhere on the disk) added at the user's request and approved 2026-12-14 (build step 1d).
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

A fourth way, requested by the user on 2026-12-14 with priority (build step 1d):

4. **Import folder:** the user picks one model folder anywhere on the disk;
   3DButler copies its files into a new model directory in the library, with
   title and categories proposed from the folder's path. This is the
   single-folder case of bulk import (3); step 4 builds bulk import on it.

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
| ADD-12 | The dialog shall allow entering keywords, description and source link at creation time. Typed source links follow DET-05b: an entry that is not an `http` or `https` address refuses the import with a message naming it (decision 2026-12-14; previously such entries were dropped silently). | Should |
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

### Import folder (single folder from anywhere)

Possible because the path picker is built into 3DButler (ADR-0002, option B):
the browser's own folder dialog would not reveal the folder's path, and the
backend reads the files directly from disk, without uploading them.
The source folder is only read, never changed.

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-40 | The system shall offer an "Import folder" action (on the overview and in the "new model" dialog). The user chooses a directory anywhere on the computer with the path picker (SET-09), or types or pastes its path. | Must |
| ADD-41 | Before anything is written, the system shall show a preview: title, category, subcategory, the resulting model directory (LIB-05, with collision suffix), the files that will be copied with their types, and the sub-directories that will not be imported (ADD-43). Title, category and subcategory can be changed in the preview. The user confirms with "Import" or cancels. | Must |
| ADD-42 | The title shall be proposed from the folder name (trimmed). Category and subcategory shall be proposed from the names of the folder's parent and grandparent directories (`.../<category>/<subcategory>/<folder>`), see Q-076. An existing category or subcategory with the same name (ignoring case) is reused, as in the import dialog. | Must |
| ADD-43 | Only the files lying directly in the folder are copied (Q-072, Q-024), including other files (SPEC-018) and link files; hidden files are skipped. Sub-directories and their contents are not copied. | Must |
| ADD-44 | Link files in the folder are read and pre-filled as source links (ADD-06). | Must |
| ADD-45 | On confirmation, the system shall copy the files into the new model directory and create the sidecar, as the import dialog does (ADD-11). If copying fails, nothing remains in the library (no half-imported model). | Must |
| ADD-46 | The system shall refuse the folder, with an explanation and without writing anything, if it (a) does not exist, is not a directory or cannot be read; (b) is the library root or lies inside it (as ADD-25; adopting folders in the library is discovery, step 4); (c) contains no supported model file directly in it (ADD-13). | Must |
| ADD-47 | After the import, the system shall show the new model's details page; the overview includes the model without a full rescan. | Must |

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

- **AC-9** (ADD-40 to ADD-42, ADD-45): Given `<src>/Home/Kitchen/Lid holder/` outside the library with `lid.stl`, `lid.FCStd` and `photo.jpg`, when the user chooses this folder with "Import folder", then the preview shows title "Lid holder", category "Home", subcategory "Kitchen" and the three files; when the user confirms, then `<root>/Home/Kitchen/Lid holder/` contains the three files and `3dbutler.json` with title "Lid holder", the source folder is unchanged, and the details page shows the model.
- **AC-10** (ADD-41): Given the preview of AC-9, when the user changes the category to "Kitchenware" and clears the subcategory, then the model is created at `<root>/Kitchenware/Lid holder/`; when the user cancels instead, then nothing in the library has changed.
- **AC-11** (ADD-43): Given the source folder also has `Images/photo2.jpg` and `Bins/bin.stl`, when it is imported, then only the files directly in it are copied, and the preview listed `Images` and `Bins` as not imported.
- **AC-12** (ADD-44): Given the source folder contains `Printables.webloc` pointing to an http(s) URL, when it is imported, then that URL is a source link of the model.
- **AC-13** (ADD-46): Given a path that does not exist, a folder inside the library root, and a folder with only `readme.pdf`, when each is chosen, then each is refused with its own explanation and nothing is written.
- **AC-14** (ADD-41, ADD-42): Given the library already has `<root>/home/Kitchen/Lid holder/`, when the folder of AC-9 is imported, then the existing category `home` is reused and the new model directory is `<root>/home/Kitchen/Lid holder (2)/`.
- **AC-15** (ADD-45): Given copying fails after the first file, when the import runs, then no new directory remains in the library and the error is shown.
- **AC-16** (ADD-11, ADD-45, P-05): Given an import (dialog or folder) is interrupted while copying (Ctrl+C, KeyboardInterrupt), then no new directory remains in the library.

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
- Q-072: answered (for now): only files directly in the folder.
- Q-073: answered: import from anywhere on the disk (copy), not adoption in the library.
- Q-074: answered: build step 1d.
- Q-076: answered: parent and grandparent names, editable, with a hint for new categories.
- Q-077: answered: no marking in the picker.
