# SPEC-059: Files in a model's sub-folders

- Status: Implemented (step 20b, 2026-12-25; approved by the user 2026-12-25, revised the same day for existing
  libraries: SUB-02, SUB-03, SUB-06, SUB-09), waits for the user's check; replaces SPEC-049
- Owner: (user)
- Related: SPEC-003 (FIL-03), SPEC-027 (part names), SPEC-045, SPEC-001 (LIB-13, LIB-14), SPEC-009 (PRV-05),
  SPEC-004 (ADD-43), SPEC-050 (the answer "One model")

## Purpose

A model's files can lie in sub-folders (`Dragon/STL/`, `Dragon/Supported/`, `Lamp/images/`). Today 3D Butler
shows only the files directly in the model folder and does not import the others. They become ordinary
files of the model, with the sub-folder's name as part name.

## User story

As a maker whose models have sub-folders, I want to see and use all their files on the model's page, so that I
need not flatten the folders.

## Decisions

- A file in a sub-folder belongs to the part named after the sub-folder until the user enters another part name.
  The name is set once and is an ordinary part name from then on: no second
  kind of part name (user, 2026-12-25).
- Existing libraries: a rescan fills in the part names, also in existing records, and a sub-folder without a record
  joins the model around it (user, 2026-12-25).
- Part names hide file names only when each occurs once per file type (user, 2026-12-25).
- Q-330: deeper sub-folders give the whole path, "Supported / Large" (user, 2026-12-25).
- No models inside models: a sub-folder is either part of the model or, in a group, a member (SPEC-049
  withdrawn, user, 2026-12-25).
- The sub-folder is left out of the shown file name while the Part column repeats it (user, 2026-12-25). Accepted:
  files of the same name differ only in the Part column, and the name changes with the part name.
- Kept from SPEC-049: every sub-folder at any depth belongs to the model (Q-244, Q-247), and renaming the model
  leaves sub-folders and their files as they are (Q-246).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SUB-01 | The files in all sub-folders of a model folder, at any depth, are files of the model (revises FIL-03). Hidden files and folders are left out, and so are sub-folders with their own model or group record (still reported, LIB-13) and everything below them. | Must |
| SUB-02 | The details page lists these files with the model's other files, in the same sections by type, with the part name in the Part column. While the part name is the sub-folder's (SUB-03), the name is shown without the sub-folder (`base.stl`); after the part name is changed or cleared, the sub-folder is shown in front of it (`Base/base.stl`). The label of the view follows the same rule. The whole path stays as tooltip, on the edit page, and on a group's page, which has no Part column. "Group by: Part" (PRT-03) shows one section per part. Preview, open, slicer and thumbnail choice work as for other files. | Must |
| SUB-03 | Each file in a sub-folder gets the sub-folder's name as part name once, with the whole path for deeper sub-folders ("Supported / Large", Q-330): when a folder becomes a model (adoption, an answer of SPEC-050, import), and at a rescan (ADD-01) for files that have no entry yet, also in models that already have a record. It is stored in the record as any part name and can be changed or cleared like one. Clearing it keeps an empty entry, so that it is not filled in again. A part name that exists is never overwritten, and filling them in does not change the model's date of change. | Must |
| SUB-04 | Files in sub-folders may share a part name: PRT-09 (unique per file type) applies only to files directly in the model folder, the only ones that a rename names by part. | Must |
| SUB-05 | Part names replace file names (SPEC-045 PNF-01, PNF-02) only when, in addition to the present condition, no part name occurs more than once for the same file type in that list. Otherwise the file names are shown, with the Part column. | Must |
| SUB-06 | Renaming a model and "Tidy file names" change only the files directly in the model folder, and only those decide whether it is single-part for renaming (PRT-11). On the pages, a model with CAD or printable files in sub-folders is never single-part, so that their part names are shown even when every file type occurs once (`box.3mf`, `Lid/lid.stl`). | Must |
| SUB-07 | The overview's file type filter and the automatic thumbnail (PRV-05) include these files; for the thumbnail, files directly in the model folder come first. | Must |
| SUB-08 | Importing a model copies its sub-folders with their files, except hidden ones (revises ADD-43). This holds for a single model, the list, and members of a group. | Must |
| SUB-09 | When files of a sub-folder that had model files and no record join a model that already has a record, the report of that rescan names the models that gained files this way. This is told once, with the part names of SUB-03. | Must |

## Acceptance criteria

- **AC-1** (SUB-01 to SUB-03, SUB-05): Given `Dragon/` with `STL/dragon.stl` and `Supported/dragon.stl`, when it
  becomes one model, then its record holds the part names "STL" and "Supported", and its page shows them in
  place of the file names.
- **AC-2** (SUB-03): Given AC-1, when the user enters "Print this" for the second file, then its part is "Print
  this"; when the field is cleared, the file has no part name, also after a rescan.
- **AC-3** (SUB-04, SUB-05): Given two STL files in `Supported/`, both with the part "Supported", then the edit page saves without a duplicate
  message and the details page shows both file names.
- **AC-4** (SUB-06): Given "Knight" with `knight.stl` and `Supported/knight.stl`, when it is renamed to
  "Paladin", then the files are `Paladin.stl` and `Supported/knight.stl`.
- **AC-5** (SUB-07): Given "Dragon" with its only 3MF file in a sub-folder, then the filter 3MF shows it.
- **AC-6** (SUB-08): Given a source folder `Lamp/` with `lamp.stl` and `images/photo.jpg`, when it is imported
  alone or from the list, then the library holds both files in the same structure.

- **AC-7** (SUB-03): Given a file added to `Supported/` after the adoption, when the library is rescanned, then it
  has the part "Supported" and the other part names and the date of change are unchanged.
- **AC-8** (SUB-01, SUB-03, SUB-09): Given model "Knight" with a record, `knight.stl` and `Base/base.stl`, when the
  library is rescanned, then nothing is reported as a problem, the report names "Knight", its page lists
  `base.stl` with the part "Base", and a second rescan reports nothing.
- **AC-10** (SUB-02): Given AC-8, then the details page shows `base.stl` with the tooltip `Base/base.stl` and the
  part "Base"; when the part name is changed to "Foot", it shows `Base/base.stl`.
- **AC-9** (SUB-06): Given `Box/` with `box.3mf` and `Lid/lid.stl`, then its page shows the part "Lid".

## Out of scope

- Moving files between sub-folders; renaming files in sub-folders.

## Open questions

- None (Q-330 answered; see Decisions).
