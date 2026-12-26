# SPEC-004: Adding, discovering and importing models

- Status: Implemented (steps 1, 1d, 4a, 4b, 4c; 2026-12-16; deferred and withdrawn requirements excluded). Revised 2026-12-16 at the user's request: folder import and bulk import merged into one "Import folder" action (ADD-48, Q-120), approved by the user 2026-12-16. Step-4 part approved by the user 2026-12-15, with D-10 to D-13 confirmed. Earlier: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md).
  Revised 2026-12-15 for step 4 (review with the user): discovery adopts automatically on rescan (Q-112); ADD-04, ADD-05 withdrawn; ADD-08, ADD-09 added; bulk import categories as in step 1d. The revised step-4 part was approved by the user on 2026-12-15.
  Revised 2026-12-14: ADD-40 to ADD-47 (importing a single folder from anywhere on the disk) added at the user's request and approved 2026-12-14 (build step 1d).
- Related: SPEC-001, SPEC-003, SPEC-013 (foundry import, withdrawn), SPEC-014 (groups)

## Purpose

Defines how models get into the library. The first version has three ways
(confirmed by the user, Q-013):

1. **Discovery:** the user puts model directories into the library by hand
   (e.g. via Finder); when the user rescans the library, 3D Butler finds them and
   adopts them automatically where possible (Q-112).
2. **Import dialog:** the user creates one model from files located anywhere
   on the computer.
3. **Bulk import:** the user imports all models below a given directory.

Import from foundry sites is specified separately in SPEC-013 (deferred).

A fourth way, requested by the user on 2026-12-14 with priority (build step 1d):

4. **Import folder:** the user picks one model folder anywhere on the disk;
   3D Butler copies its files into a new model directory in the library, with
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
  Finder and have 3D Butler pick them up when I rescan, and see clearly what it
  adopted and what it could not.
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

Decided by the user 2026-12-15 (Q-112): a rescan started with the rescan button
adopts every candidate it can; candidates it cannot adopt are reported as
warnings. Starting the application only reads the library and adopts nothing.

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-01 | When the user rescans the library with the rescan button (OVR-11), the system shall look for candidate directories below the library root and adopt every candidate that can be adopted (ADD-03). Nothing is adopted at any other time: not at start, not in the background, not while the user works (no file system watching). | Must |
| ADD-02 | A candidate can be adopted when it lies at any depth (SPEC-048 DEP-01; until step 18a: at most at category/subcategory/model depth, CAT-08) and neither contains nor lies inside another candidate or model (LIB-13). All other candidates are not adopted (ADD-07). | Must |
| ADD-03 | Adopting a candidate creates a sidecar file in it, with the directory name (trimmed) as the initial title. Files are neither moved nor renamed, and the directory is not renamed, even if its name does not follow LIB-05. The sidecar is the only thing written (LIB-12). | Must |
| ADD-04 | ~~The system shall allow adopting all candidates at once.~~ | Withdrawn 2026-12-15: adoption is automatic (Q-112) |
| ADD-05 | ~~Ignore list for candidates.~~ | Withdrawn 2026-12-15: not needed (user) |
| ADD-06 | When adopting or importing a directory, the system shall read link files (`.webloc` on macOS, `.url` on Windows, `.desktop` link entries on Linux) and store their http(s) URLs as source links (Q-035). On adoption they are stored without asking (user, 2026-12-15); they can be changed on the edit page. The link files themselves stay in place. | Must |
| ADD-07 | After the rescan, the system shall show a warning for every candidate that could not be adopted, with its path and the reason: (a) nested candidates or models (LIB-13), with a text of its own per case (D-16); (b) ~~deeper than category/subcategory (CAT-08)~~ (withdrawn with CAT-08, SPEC-048). It shall also report, and change nothing without the user's action (fix actions on the list: SPEC-041 FIX-07): (c) files lying outside any model directory, e.g. in the library root or in category directories; (d) empty directories; (e) directory names with leading/trailing spaces or characters invalid on other platforms (the model is still adopted, its title trimmed); (f) directories with only other files (e.g. only OBJ). | Must |
| ADD-08 | Automatically adopted models are labelled so the user can find them for cleanup (user, 2026-12-15): see D-10. | Must |
| ADD-09 | After a rescan that adopted models, the overview shows how many were adopted, with a link that shows exactly these models (ADD-08). | Must |

### Import dialog (single model, from anywhere)

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-10 | The system shall offer a "new model" dialog in which the user enters a title and selects one or more files from anywhere on the computer. (Reviewed in step 23b: SPEC-061 DLG-20 to DLG-25.) | Must |
| ADD-11 | The system shall copy the selected files into a new model directory in the category and subcategory the user chooses (SPEC-017; directory name per LIB-05) and create the sidecar. The original files remain unchanged. | Must |
| ADD-12 | The dialog shall allow entering keywords, description and source link at creation time. Typed source links follow DET-05b: an entry that is not an `http` or `https` address refuses the import with a message naming it (decision 2026-12-14; previously such entries were dropped silently). | Should |
| ADD-13 | The system shall reject the import if none of the selected files is a supported model file, with an explanation. Other files (images, PDFs, ...) are accepted in addition to at least one model file. | Must |

### Bulk import (below a given directory)

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-20 | The user specifies a source directory outside the library, typed or chosen with the path picker (SET-09, Q-063). Since 2026-12-16 part of the one "Import folder" action (ADD-48); there is no separate "bulk import" action. | Must |
| ADD-21 | The system shall scan the source directory recursively and list every candidate directory found, with a preview of the resulting model directory name. | Must |
| ADD-22 | The user shall be able to deselect candidates before the import starts. | Must |
| ADD-23 | (Since step 18b: the whole path inside the source directory, at any depth: SPEC-048 DEP-11.) The system shall copy each selected candidate into its own new model directory and create its sidecar, using the source directory name as the initial title. Category and subcategory are taken as in the folder import (ADD-42), from the path relative to the source directory: `<source>/<category>/<subcategory>/<model>`; existing categories are reused ignoring case (user, 2026-12-15). The list shows them per candidate, not editable; one optional setting above the list puts all candidates into a given category and subcategory instead. Single models are corrected after the import with "Move" (CAT-04) (Q-119, option B, user 2026-12-16). Nested and too deep candidates are handled as in ADD-02 and ADD-07. | Must |
| ADD-24 | The system shall report the result: imported models, skipped candidates and errors (e.g. unreadable files), and continue with the remaining candidates after an error. | Must |
| ADD-25 | The system shall refuse a source directory that lies inside the library root, with the hint to put new folders into the library and rescan instead (ADD-01; reworded 2026-12-16). It also refuses a source directory that contains the library root, which would copy the library into itself (added during step 4b, 2026-12-16). | Must |
| ADD-26 | The system shall warn when a candidate appears to be already in the library (same file names and sizes). | Draft; roadmap step 26 (user, 2026-12-26); earlier deferred |
| ADD-27 | Models created by a bulk import get the keyword "auto-adopted", as on a rescan (ADD-08, D-10), so they can be found for cleanup (user, 2026-12-16). | Must |
| ADD-28 | While a bulk import copies files, the system shall show its progress: folders done of folders selected, and the folder being copied. The page may be reloaded or left and opened again without affecting the import. A running import cannot be cancelled (user, 2026-12-16). | Must |

### Import folder (single folder from anywhere)

Possible because the path picker is built into 3D Butler (ADR-0002, option B):
the browser's own folder dialog would not reveal the folder's path, and the
backend reads the files directly from disk, without uploading them.
The source folder is only read, never changed.

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-40 | The system shall offer an "Import folder" action (in the overview's "Import" menu, OVR-17, and in the "new model" dialog). The user chooses a directory anywhere on the computer with the path picker (SET-09), or types or pastes its path. (Since step 23c in a dialog: SPEC-061 DLG-30 to DLG-38.) | Must |
| ADD-48 | "Import folder" decides by the chosen folder (user, 2026-12-16, Q-120): if it has model files directly in it, it becomes one model with the preview of ADD-41 to ADD-47 (title, category and subcategory editable; its sub-folders are not imported); otherwise the model folders below it are listed and imported as in ADD-21 to ADD-28 (categories from the path inside the chosen folder, one setting for all, label "auto-adopted"). A single model imported this way gets no label. Groups are recognised as in SPEC-014 GRP-27 to GRP-31 (Q-129, step 5b). (Since step 20e, unclear folders are asked about, and the list is worked through piece by piece: SPEC-050 CLN-10 to CLN-18.) | Must |
| ADD-41 | Before anything is written, the system shall show a preview: title, category, subcategory, the resulting model directory (LIB-05, with collision suffix), the files that will be copied with their types, and the sub-directories that will not be imported (ADD-43). Title, category and subcategory can be changed in the preview. The user confirms with "Import" or cancels. (Since step 23c the resulting directory is only mentioned if its name differs from the title: SPEC-061 DLG-33.) | Must |
| ADD-42 | (Since step 18b: the proposal goes up to a stop folder: SPEC-048 DEP-12.) The title shall be proposed from the folder name (trimmed). Category and subcategory shall be proposed from the names of the folder's parent and grandparent directories (`.../<category>/<subcategory>/<folder>`), see Q-076. An existing category or subcategory with the same name (ignoring case) is reused, as in the import dialog. | Must |
| ADD-43 | Only the files lying directly in the folder are copied (Q-072, Q-024), including other files (SPEC-018) and link files; hidden files are skipped. Sub-directories and their contents are not copied. (Revised by SPEC-059 SUB-08: sub-folders are copied, except models of their own.) | Must |
| ADD-44 | Link files in the folder are read and pre-filled as source links (ADD-06). | Must |
| ADD-45 | On confirmation, the system shall copy the files into the new model directory and create the sidecar, as the import dialog does (ADD-11). If copying fails, nothing remains in the library (no half-imported model). | Must |
| ADD-46 | The system shall refuse the folder, with an explanation and without writing anything, if it (a) does not exist, is not a directory or cannot be read; (b) is the library root or lies inside it (as ADD-25; adopting folders in the library is discovery, step 4); (c) contains no supported model file directly in it and no folder with model files below it (ADD-13, ADD-48). | Must |
| ADD-47 | After the import, the system shall show the new model's details page; the overview includes the model without a full rescan. | Must |

### Later (not in the first version)

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-30 | Drag and drop of files onto the application window. | Deferred |
| ADD-31 | Import of ZIP archives (extract into the new model directory). | Draft; roadmap step 27b (user, 2026-12-26); ZIP contents without extraction: SPEC-047 (27a) |
| ADD-32 | ~~Move instead of copy on import.~~ | Withdrawn (user, 2026-12-26): import always copies (Q-025) |

## Acceptance criteria

- **AC-1** (ADD-01, ADD-03, ADD-09): Given the library contains a new directory `<root>/hook/` with `hook.stl` and no sidecar, when the user clicks the rescan button, then `<root>/hook/3dbutler.json` exists with title "hook", `hook.stl` is unchanged and in the same place, the model is in the overview, and the overview says that 1 model was adopted.
- **AC-2** (ADD-01): Given new folders are added to the library via Finder, when 3D Butler is started or pages are opened without using the rescan button, then nothing in the library changes.
- **AC-3** (ADD-02, ADD-07): Given `<root>/Home/Shelf/` with `a.stl` and its sub-directory `Variant/` with `b.stl`, and `<root>/A/B/C/Model/` with `m.stl`, when the user rescans, then none of them is adopted, and the overview shows a warning for each with its reason.
- **AC-17** (ADD-06): Given `<root>/hook/` also contains `Printables.webloc` with an https URL, when it is adopted, then the URL is a source link of the model.
- **AC-18** (ADD-08): Given models were adopted automatically, when the user filters for the label, then exactly these models are shown; when the user removes the label from a model, then it no longer appears there.
- **AC-4** (ADD-10, ADD-11): Given the "new model" dialog, when the user enters "Cable Clip" and selects `~/Downloads/clip.stl`, then `<root>/cable-clip/clip.stl` and `<root>/cable-clip/3dbutler.json` exist, and `~/Downloads/clip.stl` is unchanged.
- **AC-5** (ADD-13): Given the dialog, when only `readme.pdf` is selected, then the import is refused with the message that at least one model file is required.
- **AC-6** (ADD-21, ADD-23): Given a source directory with sub-directories `a/` (with `a.stl`) and `b/` (with `b.3mf`), when the user runs bulk import and confirms, then two models `a` and `b` exist in the library.
- **AC-7** (ADD-24): Given one of three candidates contains an unreadable file, when bulk import runs, then the other two are imported and the error is reported.
- **AC-8** (ADD-25): Given a source directory inside the library root, when the user starts bulk import, then it is refused with the hint to put the folders into the library and rescan.
- **AC-19** (ADD-27): Given a bulk import of `a/` and `b/`, then both new models have the keyword "auto-adopted".
- **AC-21** (ADD-48): Given a folder `<src>/Clip/` with `clip.stl`, when the user chooses it with "Import folder", then the single-model preview with title "Clip" is shown; given `<src>/Downloads/` with sub-folders `a/` and `b/` with model files and none directly in it, then the list of `a` and `b` is shown.
- **AC-22** (ADD-46 c, ADD-48): Given a folder with neither model files nor folders with model files below it, then it is refused with an explanation.
- **AC-20** (ADD-28): Given a bulk import of several folders is running, when the import page is opened, then it shows how many of the selected folders are done and which folder is being copied; when all are done, it shows the result (ADD-24).

- **AC-9** (ADD-40 to ADD-42, ADD-45): Given `<src>/Home/Kitchen/Lid rack/` outside the library with `lid.stl`, `lid.FCStd` and `photo.jpg`, when the user chooses this folder with "Import folder", then the preview shows title "Lid rack", category "Home", subcategory "Kitchen" and the three files; when the user confirms, then `<root>/Home/Kitchen/Lid rack/` contains the three files and `3dbutler.json` with title "Lid rack", the source folder is unchanged, and the details page shows the model.
- **AC-10** (ADD-41): Given the preview of AC-9, when the user changes the category to "Kitchenware" and clears the subcategory, then the model is created at `<root>/Kitchenware/Lid rack/`; when the user cancels instead, then nothing in the library has changed.
- **AC-11** (ADD-43): Given the source folder also has `Images/photo2.jpg` and `Bins/bin.stl`, when it is imported, then only the files directly in it are copied, and the preview listed `Images` and `Bins` as not imported. (Replaced by SPEC-059 AC-6.)
- **AC-12** (ADD-44): Given the source folder contains `Printables.webloc` pointing to an http(s) URL, when it is imported, then that URL is a source link of the model.
- **AC-13** (ADD-46): Given a path that does not exist, a folder inside the library root, and a folder with only `readme.pdf`, when each is chosen, then each is refused with its own explanation and nothing is written.
- **AC-14** (ADD-41, ADD-42): Given the library already has `<root>/home/Kitchen/Lid rack/`, when the folder of AC-9 is imported, then the existing category `home` is reused and the new model directory is `<root>/home/Kitchen/Lid rack (2)/`.
- **AC-15** (ADD-45): Given copying fails after the first file, when the import runs, then no new directory remains in the library and the error is shown.
- **AC-16** (ADD-11, ADD-45, P-05): Given an import (dialog or folder) is interrupted while copying (Ctrl+C, KeyboardInterrupt), then no new directory remains in the library.

## Decisions for step 4 (proposed by Claude, confirmed by the user 2026-12-15)

- **D-10 Label.** Automatically adopted models get the keyword "auto-adopted" (wording by the user)
  (stored in the sidecar like any keyword, KEY-01). It shows on the cards, can be used
  as a filter in the sidebar (OVR-05), and is removed per model on its edit page.
  Rationale: it uses what exists and keeps working without 3D Butler.
- **D-11 Removing the label from all models.** The Keywords page gets "Remove from
  all models" for any keyword, with a confirmation naming the number of models
  (KEY-10 in SPEC-007), so the label can be cleared in one step after cleanup.
- **D-12 Where the warnings are shown.** In the existing "problems found while reading
  the library" section of the overview (open after a rescan with warnings), grouped
  by reason.
- **D-14 Where the rescan result is shown (decided during step 4a, confirmed by the user 2026-12-16).**
  OVR-11 returns to the page the rescan was started from, and ADD-09 asks for a message on
  the overview. Both hold: the message ("N models were adopted", with "Show them";
  "N folders could not be adopted") appears below the top bar of the page the user returns
  to; from other pages it links to the warnings in the overview. The address gets
  `rescanned=1` only when there is something to report. "Show them" filters the overview
  to the models of the last rescan (`?adopted=last`), kept in memory until the next rescan.
- **D-16 Texts for nested folders (user, 2026-12-25).** One text for all cases was unclear. A folder without a record
  that has model files and holds candidates or models: "Not adopted: has model files of its own and models in its
  sub-folders". A candidate inside such a folder: "Not adopted: inside a folder that has model files of its own".
  A model with a record inside another model: "Not shown: a model inside another model". Since SPEC-050 (step 20c)
  most of these folders are asked about instead; the texts remain for categories that already hold records and for
  a model inside one whose record cannot be read. The list of "Import
  folder" gives the first two reasons in the same words.
- **D-15 Notes at every read (decided during step 4a, confirmed by the user 2026-12-16).** The reports of ADD-07 are made
  whenever the library is read, also at start; reading never writes (LIB-12). Only the
  rescan button adopts. Reasons are listed in this order: nested, too deep, adoption
  failed, invalid sidecar, duplicate id, loose files, folders with only other files,
  empty folders, odd names.
- **D-13 Split.** Step 4a: discovery and automatic adoption (ADD-01 to ADD-03,
  ADD-06 to ADD-09). Step 4b: bulk import (ADD-20 to ADD-25).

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
- Q-112: answered 2026-12-15: discovery adopts automatically on a rescan started with the rescan button; candidates that cannot be adopted are shown as warnings; adopted models are labelled.
