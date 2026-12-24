# SPEC-049: Model folders inside model folders

- Status: Draft, on hold (user, 2026-12-23: not convinced; too close to groups to have both, even if some
  functionality is lost; the guided clean-up, SPEC-050, comes first and may solve the nested cases with
  groups). Refined with the user 2026-12-23 (Q-244 to Q-247, Q-315 to Q-320); kept for traceability. Proposed split: 19a the rule, the pages and inner models (NST-01 to NST-07, NST-11);
  19b Import folder (NST-08 to NST-10).
- Owner: (user)
- Related: SPEC-001 (LIB-13, LIB-14), SPEC-004 (ADD-02, ADD-07, ADD-43), SPEC-009 (PRV-05), SPEC-044, SPEC-014
  (GRP-08, GRP-10, GRP-27, GRP-30), SPEC-035 (MEM-03), SPEC-048 (DEP-16), SPEC-050

## Purpose

A model folder may not contain another folder with model files (LIB-13); such folders are reported as
"nested" and not adopted, and sub-folders without model files (`Images/`) are ignored silently. Feedback from
a user (2026-12-21): a model folder inside a model folder is frequent. The user's own collection has almost no
nesting (local/collection-notes.md); the cases below are therefore not checked against real data.

## Typical cases

1. Sub-folders that are parts of one model: `Knight/knight.3mf`, `Knight/Supported/`, `Knight/Unsupported/`.
2. Variants: `Shelf/` with `shelf.stl` and `Shelf/Wide/` with `shelf wide.stl`.
3. A folder with own model files and model sub-folders (a figure with base and add-ons).
4. Folders without model files (`Images/`, `Docs/`).
5. A folder without own model files whose sub-folders hold model files (`Knight/STL/`, `Knight/Supported/`):
   the same shape as a category with two models.
6. A managed model put inside another managed model by hand: two sidecars.

## User story

As a maker whose model folders contain sub-folders with model files, I want 3D Butler to accept them, so
that I need not flatten every model folder first.

## Decisions

- Q-244, Q-247: every sub-folder of a model, at any depth and with or without model files, belongs to the
  model unless it has its own sidecar or group record (user, 2026-12-23). Belonging means: shown on the model's
  page, counted for the model in the overview's file type filter, moved, renamed and deleted with the model,
  copied on import, not adopted on its own and not reported.
- Q-245: at a rescan, on every branch of the tree the highest folder with model files becomes the model;
  nothing is written into the folders below it. A folder with own model files and model sub-folders is one
  model; groups are made by the user's choice only (as Q-292), with the clean-up of SPEC-050 (user, 2026-12-23).
  Groups stay: their members are models with their own title, creator, licence, keywords and links, while
  the sub-folders of a model are files of one design.
- Q-246: renaming a model leaves its sub-folders and their files as they are (user, 2026-12-23).
- Page: the model's own files first, then one collapsible section per sub-folder, as the members on a group
  page (user, 2026-12-23).
- Q-315: a folder without own model files whose sub-folders hold model files (case 5) stays as today: its
  sub-folders are adopted as models; the user fixes it by hand when needed (SPEC-050) (user, 2026-12-23).
- Inner models (case 6): a sub-folder with its own sidecar is accepted as a model of its own inside the outer
  model; it is not reported and not part of the outer model's files (user, 2026-12-23).
- Q-316: the two pages link each other; the inner model's category is the outer model's (user, 2026-12-23).
- Q-317: an inner model has a card of its own in the overview (user, 2026-12-23).
- Q-318: moving or deleting the outer model takes its inner models along, and the delete confirmation names
  them; renaming the outer model leaves the inner folders' names; changing an inner model's category takes it
  out of the outer model (user, 2026-12-23).
- Conversions ("make this model a group", "make an inner model part of the outer model") belong to the guided
  clean-up, SPEC-050 (user, 2026-12-23).
- Q-319: "Import folder" for a folder with own model files and sub-folders with model files offers "One model"
  (preselected) or "A group"; with "One model", each sub-folder with model files can be marked "Own model"
  (an inner model); with "A group", each such sub-folder is a member, since one without a sidecar would be
  adopted as a member at the next rescan anyway (user, 2026-12-23). Revises GRP-27 (Q-129: always a group).
- Q-320: in the list of "Import folder", such a folder is one row, one model with everything below it; each
  sub-folder with model files in it can be marked "Own model" (an inner model) (user, 2026-12-23).

## Terms

- **Sub-folder of a model:** a folder anywhere below a model folder without its own sidecar or group record.
- **Inner model:** a model folder (with its own sidecar) below another model folder, the **outer model**.

## Requirements

### Step 19a: the rule, the pages and inner models

| ID | Requirement | Priority |
|----|-------------|----------|
| NST-01 | A rescan (SPEC-004 ADD-02) treats as a candidate the highest folder with model files on each branch that has no sidecar, no group record and no model or group above it, at any depth (SPEC-048 DEP-01). Everything below a model folder belongs to it (Q-244), except folders with their own sidecar (inner models, NST-05) and folders with a group record (still reported, SPEC-014 GRP-10). This replaces the refusal of LIB-13; the problem "Model folder inside another model folder, or containing one" is no longer reported. Inside a group folder, the rule applies below the group: each highest folder with model files is a member (GRP-10). | Must |
| NST-02 | A model's details page lists its own files first, then one collapsible section per sub-folder that holds files, named by its path below the model folder (e.g. "Supported", "Supported / Large"), in alphabetical order, with the actions of the model's own files: preview, open, show in folder, choose as thumbnail (as the member sections of a group page, SPEC-014 GRP-13, collapsible and remembered as in SPEC-044). Sub-folders without files are not shown. The edit page offers the actions on files directly in the model folder only. | Must |
| NST-03 | The files in a model's sub-folders count for the model in the overview's file type filter and its file type list on cards and rows. The automatic thumbnail (PRV-05) takes the model's own files first, then those in its sub-folders in the order of NST-02. | Must |
| NST-04 | Renaming a model (LIB-14) and "Tidy file names" change the model folder and the files directly in it only; sub-folders and their files keep their names (Q-246). Moving and deleting a model take its sub-folders along, as they do today. | Must |
| NST-05 | An inner model is a model of its own: it has its own card (Q-317), its own details and edit pages, and its files are not those of the outer model (NST-02, NST-03). Its category is the outer model's category path. Its page says "Inside <outer>" with a link to the outer model; the outer model's page lists its inner models with links, after its sub-folder sections (Q-316). | Must |
| NST-06 | Moving the outer model (SPEC-048 DEP-16) takes its inner models along; deleting it deletes them too, and the confirmation names them; renaming it leaves the inner models' folder names (Q-318). Changing an inner model's category on its page (DEP-16) moves it out of the outer model into that category; its own path (the outer model's) means "No change", and another path shows "Leave model" in the panel's line (as "Leave group", Q-302). An inner model cannot be moved into a group or start one while it is inside its outer model (SPEC-035, to keep the rule of GRP-10 simple). | Must |
| NST-07 | A group record in a model folder or below it is still reported (GRP-10, NESTED_GROUP); its folder and everything below it are not part of the model. | Must |

### Step 19b: Import folder

| ID | Requirement | Priority |
|----|-------------|----------|
| NST-08 | "Import folder" for a single model (ADD-43) copies its sub-folders with everything in them, as the rule of NST-01 makes them part of the model; hidden files and folders are skipped. Revises ADD-43 ("sub-directories are not copied"). | Must |
| NST-09 | "Import folder" for a folder with model files directly in it and at least one sub-folder with model files offers "One model" (preselected) or "A group" (Q-319), replacing the group-only import of GRP-27. With "One model", each highest sub-folder with model files is listed with a checkbox "Own model": checked, it gets a sidecar (title from its folder name, keyword "auto-adopted", ADD-27) and becomes an inner model; unchecked, it is part of the model. With "A group", each such sub-folder is a member (GRP-30, then copied with its own sub-folders, NST-08). | Must |
| NST-10 | In the list of "Import folder" (ADD-21, DEP-11), a folder with model files is one row with everything below it; folders below it are not listed as rows of their own. Each highest sub-folder with model files in it is named in the row with a checkbox "Own model", unchecked by default; checked, it becomes an inner model as in NST-09 (Q-320). | Must |

### Elsewhere

| ID | Requirement | Priority |
|----|-------------|----------|
| NST-11 | Conversions are offered by the guided clean-up (SPEC-050): make a model a group (its sub-folders with model files become members), and make an inner model part of the outer model (its sidecar is removed). Not part of this spec. | Deferred |

## Acceptance criteria

- **AC-1** (NST-01, NST-02): Given `Knight/` with `knight.3mf` and `Knight/Supported/knight supported.stl`,
  when the library is rescanned, then "Knight" is adopted as one model, no sidecar is written in `Supported/`,
  nothing is reported, and its page lists `knight.3mf` and a section "Supported" with `knight supported.stl`.
- **AC-2** (NST-01, NST-03): Given `Shelf/` with `shelf.stl` and `Shelf/Wide/shelf wide.3mf`, when the overview
  is filtered by 3MF, then "Shelf" is shown.
- **AC-3** (NST-01, Q-315): Given `Knight/STL/a.stl` and `Knight/Supported/b.stl` with nothing directly in
  `Knight/`, when the library is rescanned, then "STL" and "Supported" are adopted as models in the level Knight.
- **AC-4** (NST-04): Given "Knight" with `Supported/knight supported.stl`, when it is renamed to "Paladin", then
  its folder and its own files are renamed and `Supported/knight supported.stl` keeps its name.
- **AC-5** (NST-05): Given "Shelf" in Home with an inner model "Wide" (its own sidecar in `Shelf/Wide/`), then
  the overview shows the cards "Shelf" and "Wide", both in Home; Wide's page says "Inside Shelf", and Shelf's
  page lists "Wide" and not its files.
- **AC-6** (NST-06): Given AC-5, when "Shelf" is moved to Workshop, then `Workshop/Shelf/Wide/` exists and
  "Wide" is in Workshop; when Wide's category is changed to `Garden`, the line says "Leave model" and Wide is
  then at `Garden/Wide/`, and Shelf's page no longer lists it.
- **AC-7** (NST-06): Given AC-5, the confirmation for deleting "Shelf" names "Wide".
- **AC-8** (NST-07): Given a group record in `Knight/Set/`, then the problem is reported as today and Set's
  files are not listed on Knight's page.
- **AC-9** (NST-08, NST-09): Given a source folder `Figure/` with `figure.3mf`, `Figure/Base/base.stl` and
  `Figure/Images/a.png`, when it is imported as "One model" with "Base" unchecked, then the library holds one
  model "Figure" with `Base/base.stl` and `Images/a.png`; with "Base" checked, "Base" is an inner model; with
  "A group", "Base" is a member and `figure.3mf` the group's own file.
- **AC-10** (NST-10): Given a chosen folder with `Home/Shelf/shelf.stl` and `Home/Shelf/Wide/wide.stl`, the list
  shows one row "Shelf" naming "Wide" with an unchecked "Own model".

## Considerations

- A model with many sub-folders (e.g. one per print size) gets a long page; the sections are collapsible.
- Search does not look at file names today; the sub-folders' names are not searched either.

## Out of scope

- Moving files between folders automatically; flattening sub-folders.
- Recognising part folders by their names (Q-315).
- The conversions of NST-11 (SPEC-050).

## Open questions

- None (Q-244 to Q-247, Q-315 to Q-320 answered; see Decisions).
