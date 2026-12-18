# SPEC-041: Fixing folder problems from the problems list

- Status: Draft (user, 2026-12-18; noted during the release issues of step 8, to take up afterwards)
- Owner: (user)
- Related: SPEC-004 (ADD-07 (c) files outside any model folder, (d) empty folders; D-12 where the
  warnings are shown), SPEC-001 (LIB-02 places of model folders, LIB-05 naming rule, LIB-14),
  SPEC-017 (categories), SPEC-029 (deleting), SPEC-014 (groups)

## Purpose

The rescan reports files outside any model folder and empty folders, but leaves the user to fix them
in the file manager. Offer the fix directly in the problems list.

## User story

As a maker tidying my library, I want to fix "Files outside any model folder" and "Empty folder" with
one action in the problems list, so that I don't have to switch to the file manager; and for any other warning, I want to open its
folder in the file manager with one click.

## Requirements (draft; the user's suggestions, with Claude's proposals marked)

| ID | Requirement | Priority |
|----|-------------|----------|
| FIX-01 | For "Files outside any model folder" (ADD-07 c), the problems list offers "Create model folder": a model folder named after the model's title is created where the files lie, the files are moved into it and the folder is adopted as a model (as a rescan would adopt it). Which files form one model and what the title is: Q-185. | Must |
| FIX-02 | For "Empty folder" (ADD-07 d), the problems list offers "Delete folder". | Must |
| FIX-03 | (Proposal) Both actions ask for confirmation, naming the files or the folder, and the list is updated afterwards without a full rescan, or by one (Q-187). | Should |
| FIX-04 | (Proposal) "Delete all empty folders" for all reported empty folders at once (Q-186). | Could |
| FIX-05 | (Proposal) ADD-07 changes from "without changing anything" to "reports, and offers FIX-01 and FIX-02"; nothing is changed without the user's action. | Must |
| FIX-06 | Every warning in the problems list, of every kind (not only those of FIX-01 and FIX-02), offers "Show folder": the folder the warning names opens in the system's file manager (Finder, Explorer, the desktop's file manager), with the same mechanism and error message as FIL-09. Only folders inside the library are opened; the action is not offered when the folder no longer exists. (User, 2026-12-18) | Must |

## Acceptance criteria (draft)

- **AC-1** (FIX-01): Given `Figures/Dragon.stl` and `Figures/Dragon.3mf` outside any model folder, when
  the user selects "Create model folder" and confirms, then `Figures/Dragon/` holds both files and a
  sidecar, the model "Dragon" is in the overview and the problem is gone.
- **AC-2** (FIX-02): Given an empty folder `Figures/Old/`, when the user selects "Delete folder" and
  confirms, then the folder is gone and the problem is gone.

## Proposals and considerations (Claude, 2026-12-18; for the refinement)

- **Which files form a model (Q-185):** the problem "Files outside any model folder" reports a folder,
  not one model; it may hold several unrelated files. Proposal: one model per file name without
  extension (`Dragon.stl` and `Dragon.3mf` become the model "Dragon"; `Castle.stl` becomes "Castle"),
  the title taken from that name and the folder named by LIB-05. The action is offered per proposed
  model, listing its files.
- **Only for model files:** offer "Create model folder" only for CAD and printable files (FCStd, 3MF,
  STL). Loose other files (e.g. `notes.txt` in a category folder) stay a report; a model of only
  other files would be reported as "only other files" right away.
- **Files in the library root:** the model folder is created in the root; categories are optional
  (Q-043, CAT-02), so a model directly in the root is allowed.
- **Name collisions:** if a folder of that name already exists, LIB-05's ` (2)` rule applies; an
  existing model folder of the same name is never merged into.
- **Empty folders:** "empty" means what the scan means: no files except hidden ones (e.g.
  `.DS_Store`; to verify in the scan). Deleting removes those hidden files with the folder. Deleting is
  permanent, as in SPEC-029; the confirmation says so. A parent that becomes empty is reported at the
  next rescan rather than deleted along (simpler, nothing deleted unasked).
- **Show folder (FIX-06):** the building block exists (FIL-09, `reveal_command`); for a warning about
  files the folder containing them is opened. In the Linux Flatpak it goes through the portal, like
  FIL-09 (part of the check of 8f).
- **Order of work:** FIX-06 and FIX-02 are small and independent; FIX-01 needs the import logic of
  ADD (sidecar, naming) and is larger. Building FIX-06 and FIX-02 first is possible.

## Out of scope

- Fix actions for other problem kinds (nested folders, too deep, odd names, invalid sidecars);
  possible later. "Show folder" (FIX-06) covers them all.
- Moving files between existing models.

## Open questions

- Q-185: Which loose files form one model, and what is its title? Proposal: one model per file name
  without extension; title = that name.
- Q-186: Also "Delete all empty folders" at once? Proposal: yes, with one confirmation listing them.
- Q-187: After a fix, update the list directly or run a rescan? Proposal: a rescan, as it already
  exists and keeps the list exact.
