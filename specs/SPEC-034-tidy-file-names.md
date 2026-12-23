# SPEC-034: Tidying file names

- Status: Implemented (2026-12-16, build step 3++); change for Q-131 approved by the user 2026-12-16, built in step 5e and approved by the user 2026-12-16 (version 0.5.1). Earlier: Approved (2026-12-16).
- Owner: (user)
- Related: SPEC-001 (LIB-05, LIB-14, LIB-14a, LIB-16), SPEC-006, SPEC-027 (part names)

## Purpose

File names derived from title and part name (LIB-14) are only applied when the
title changes. To apply them today, the user has to rename "Model" to "Model x"
and back. Tidying applies the naming with the current title directly, for the
whole model or for a single file (user, 2026-12-16).

## User story

As a maker who has given every file of a model a part name, I want to rename the
files to `<title> - <part name>` with one click, without renaming the model back
and forth, and I want to do the same for a single file.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| TDY-01 | The edit page shall offer "Tidy file names" when the model is single-part (PRT-11) or every CAD and printable file has a part name (rule 0 of LIB-14), and at least one file name would change. | Must |
| TDY-02 | "Tidy file names" applies the renaming of a title change (LIB-14, all rules, other files included) with the current title, as if the title had been changed away and back. The title stays unchanged. If the model folder's name differs from the name the title gives under LIB-05, it is renamed as well (D-1). | Must |
| TDY-03 | Before anything is renamed, the system shall show the old and new names and the CAD warning, as for a title change (LIB-14a); the user confirms or cancels. Conflicts block the rename (LIB-16, AC-17 of SPEC-001). | Must |
| TDY-04 | The details page shall offer per file a "Tidy name" action, shown only when the file's tidy name differs from its current name. The tidy name is `<title> - <part name>.<extension>` if the file has a part name (in a multi-part model); otherwise the name TDY-02 would give this file (LIB-14 with the current title). Corrected 2026-12-16 during implementation: the earlier wording ("always the name of TDY-02") contradicted AC-4, because LIB-14 renames by part name only when all files have one. | Must |
| TDY-05 | "Tidy name" asks for confirmation naming the old and new name (with the CAD warning for CAD files) and renames only that file. A file of that name already existing (case ignored) blocks it. | Must |
| TDY-06 | Renames under TDY-02 and TDY-05 are safe (LIB-16): all or nothing, the part names stay with their files (PRT-02), a chosen thumbnail file keeps being the thumbnail (SPEC-009), and the model's `updated_at` is set. | Must |

## Acceptance criteria

- **AC-1** (TDY-01, TDY-02, TDY-06): Given model "Pen Tray" in folder `Pen Tray/` with `left.FCStd`, `left.stl` (part "left"), `tray v2.stl` (part "tray") and `readme.pdf` (no part name), when the user tidies the file names and confirms, then the files are `Pen Tray - left.FCStd`, `Pen Tray - left.stl`, `Pen Tray - tray.stl` and `Pen Tray - readme.pdf` (part name "readme", LIB-14), the folder name and title are unchanged, and the part names are kept.
- **AC-2** (TDY-01): Given a model with two STL files of which one has no part name, then the edit page does not offer "Tidy file names"; given all names are already tidy, it does not offer it either.
- **AC-3** (TDY-03): Given the action is started, then nothing is renamed until the user confirms; cancelling changes nothing.
- **AC-4** (TDY-04, TDY-05): Given model "Shelf" with `bracket_final2.stl` (part "bracket") and `shelf.stl` (no part name), when the user chooses "Tidy name" in its row and confirms, then the file is `Shelf - bracket.stl` and no other file changed.
- **AC-5** (TDY-04): Given a file whose name already is its tidy name, then its row offers no "Tidy name"; given `readme.pdf` without part name in model "Shelf", then its row offers "Tidy name" with the new name `Shelf - readme.pdf`.
- **AC-6** (TDY-05, TDY-06): Given model "Shelf" contains `Shelf - Bracket.stl` without part name and `b2.stl` with part "bracket", when `b2.stl` is tidied, then nothing is renamed and the message names the conflict.
- **AC-8** (TDY-02, TDY-04, Q-131): Given single-part model "Gear Set" with `gear.stl` and `gear set for lucky_droid 7 by maker _ Printables.com.webloc`, then the edit page offers "Tidy file names" and the webloc row offers "Tidy name" with the new name `Gear Set.webloc`; after confirming, the files are `Gear Set.stl` and `Gear Set.webloc` (LIB-14, SPEC-001 AC-23).
- **AC-7** (TDY-06): Given the thumbnail file is `bracket_final2.stl`, when it is tidied, then `Shelf - bracket.stl` is the thumbnail file.

## Decisions (confirmed by the user 2026-12-16)

- **D-1 Scope (decided by the user 2026-12-16):** "without extraneous renaming"
  means without renaming the model away and back. Tidying applies the full rules
  of LIB-14, other files included (e.g. `readme.pdf` becomes
  `Pen Tray - readme.pdf`). The folder is renamed only where its name differs
  from what the title gives (LIB-05), e.g. for adopted folders (SPEC-004 ADD-03).
- **D-2 Where:** "Tidy file names" on the edit page, in the "Part names" section
  next to the rule-0 note (PRT-08); for single-part models next to their note (D-6
  of SPEC-027). "Tidy name" as an icon in the file row of the details page, next
  to the open icon. Unsaved changes on the edit page must be saved first.
- **D-3 Confirmation:** a separate confirmation page (like the rename preview of
  LIB-14a) for the whole model; for a single file a confirmation dialog drawn by the page
  and titled "3D Butler", as in SPEC-029 D-1 (user, 2026-12-16).

## Out of scope

- Renaming a single file to a freely typed name (Q-117: not at this point, user 2026-12-16).
- Proposing part names from file names (PRT-06, Could).

## Open questions

- Q-116: D-1 decided by the user; D-2, D-3 confirmed ("good", 2026-12-16).
- Q-117: answered: not at this point.
- Q-131: answered by the user 2026-12-16; change to LIB-14 approved 2026-12-16, step 5e (SPEC-001 AC-23, AC-8 here).

Note (2026-12-23): SPEC-025 GCO-09 (Q-278) keeps a G-code file's name when another model file has the same name
without extension.
