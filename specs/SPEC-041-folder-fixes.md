# SPEC-041: Fixing folder problems from the problems list

- Status: Implemented in version 0.8.5 (sub-step 8g). Approved by the user 2026-12-18 (Q-185 to Q-188,
  Q-190 answered; build order FIX-06, FIX-02 and FIX-03, then FIX-01); built 2026-12-18 (FIX-01 to
  FIX-07, AC-1 to AC-9 covered by `tests/test_step_8g.py`); reviewed and approved by the user
  (2026-12-18)
- Owner: (user)
- Related: SPEC-004 (ADD-07 (c) files outside any model folder, (d) empty folders; D-12 where the
  warnings are shown), SPEC-001 (LIB-02 places of model folders, LIB-05 naming rule, LIB-14),
  SPEC-017 (categories), SPEC-029 (deleting), SPEC-014 (groups)

## Purpose

The rescan reports files outside any model folder and empty folders, but leaves the user to fix them
in the file manager. Offer the fix directly in the problems list.

## User story

As a maker tidying my library, I want to fix "Files outside any model folder" and "Empty folder" with
one action in the problems list, so that I don't have to switch to the file manager; and for any
other warning, I want to open its folder in the file manager with one click.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FIX-01 | "Create model folder(s)" is offered (a) on "Files outside any model folder" (ADD-07 c) when the folder holds at least one model file (a CAD or printable file of FIL-02; since SPEC-020 also OBJ), and (b) on "Model folder inside another model folder, or containing one" (LIB-13) for a folder that holds model folders and loose model files (Q-190). The loose model files are grouped by their name without extension, ignoring case (Q-185); each group becomes a model folder in the same folder, named after that name by LIB-05 (on a collision with any existing folder: ` (2)`, ` (3)`, ...). Other files with the same name without extension move along; other loose files stay. Existing model folders are never changed or merged into. The new folders are adopted as models by the rescan of FIX-05 (ADD-01, ADD-02). | Must |
| FIX-02 | "Delete folder" is offered on "Empty folder" (ADD-07 d). It deletes the folder only if the folder holds nothing but ignored files (hidden files and the system's metadata files, LIB-18) and no subfolder at all, hidden ones included; otherwise nothing is deleted and a message says why (Q-188). Deleting is permanent, as in SPEC-029. | Must |
| FIX-03 | "Delete all empty folders" is offered above the problems list when it reports at least one empty folder; it applies FIX-02 to each of them, and reports the folders it did not delete (Q-186). | Should |
| FIX-04 | Every action of FIX-01 to FIX-03 asks for confirmation first, naming what will change: the models to create with their files, or the folders to delete, and that deleting cannot be undone. Cancelling changes nothing. | Must |
| FIX-05 | After an action, a rescan runs and the problems list shows the new state (Q-187). A folder that becomes empty through an action is reported by that rescan, not deleted along. If an action fails part-way (e.g. a file cannot be moved), it stops, the message names what was done and what not, and the rescan shows the state on disk. | Must |
| FIX-06 | Every warning in the problems list, of every kind, offers "Show folder": the folder the warning names opens in the system's file manager (Finder, Explorer, the desktop's file manager), with the same mechanism and error message as FIL-09. Only folders inside the library are opened; the action is not offered when the folder no longer exists. (User, 2026-12-18) | Must |
| FIX-07 | SPEC-004 ADD-07 changes from reporting "without changing anything" to reporting and offering the actions of FIX-01 to FIX-03 and FIX-06; nothing is changed without the user's action. | Must |

## Acceptance criteria

- **AC-1** (FIX-01, FIX-05): Given `Dragon.stl`, `Dragon.3mf` and `Castle.stl` in the library root, when
  the user selects "Create model folder(s)" and confirms, then `Dragon/` holds both Dragon files,
  `Castle/` holds `Castle.stl`, both are models in the overview and the warning is gone.
- **AC-2** (FIX-01, Q-190): Given `Figures/` with the model folder `Figures/Knight/` and the loose file
  `Figures/Dragon.stl`, when the user creates the model folder(s) from that warning, then
  `Figures/Dragon/` is a model, `Figures/Knight/` is unchanged and the warning is gone.
- **AC-3** (FIX-01): Given loose `Dragon.stl`, `dragon.3MF`, `Dragon.txt` and `notes.txt` in the root,
  then one model folder `Dragon/` gets the three Dragon files and `notes.txt` stays where it is.
- **AC-4** (FIX-01): Given a folder `Dragon/` already exists next to the loose `Dragon.stl`, then the
  new model folder is `Dragon (2)/`; `Dragon/` is unchanged.
- **AC-5** (FIX-02): Given the empty folder `Figures/Old/` holding only `.DS_Store`, when the user
  selects "Delete folder" and confirms, then the folder is gone and the warning is gone.
- **AC-6** (FIX-02, Q-188): Given `Figures/Old/` holding only the hidden folder `.git/`, then "Delete
  folder" deletes nothing and says that the folder holds a hidden subfolder.
- **AC-7** (FIX-03): Given three empty folders, one of them with a hidden subfolder, when the user
  selects "Delete all empty folders" and confirms, then two are deleted and the message names the
  third.
- **AC-8** (FIX-04): Given any of the actions, when the user cancels the confirmation, then nothing on
  disk changes.
- **AC-9** (FIX-06): Given any warning, when the user selects "Show folder", then the system's file
  manager is asked to open that folder; for a folder that no longer exists the action is not shown.

## Considerations (2026-12-18)

- **Which files form a model (Q-185):** the problem "Files outside any model folder" reports a folder,
  not one model; it may hold several unrelated files. Hence "Create model folder(s)" (user,
  2026-12-18): one action per warning. Decision (Q-185): one model per file name without extension
  (`Dragon.stl` and `Dragon.3mf` become the model "Dragon"; `Castle.stl` becomes "Castle"), the title
  taken from that name and the folder named by LIB-05; the confirmation lists the models and their
  files.
- **Only for model files:** offer "Create model folder(s)" only for CAD and printable files (FCStd, 3MF,
  STL). Loose other files (e.g. `notes.txt` in a category folder) stay a report; a model of only
  other files would be reported as "only other files" right away.
- **Files in the library root:** the model folder is created in the root; categories are optional
  (Q-043, CAT-02), so a model directly in the root is allowed.
- **Name collisions:** if a folder of that name already exists, LIB-05's ` (2)` rule applies; an
  existing model folder of the same name is never merged into.
- **Empty folders (checked in the code 2026-12-18):** the scan calls a folder empty when it holds no
  visible files and no visible subfolders; hidden files, the system's metadata files (`.DS_Store` and
  the like, LIB-18) and hidden subfolders (e.g. `.git`) are ignored. Decision (Q-188): "Delete folder"
  deletes a folder only if it holds nothing but ignored files; a folder with a hidden subfolder is not
  deleted, and the message says why. Deleting is permanent, as in SPEC-029; the confirmation says
  so. A parent that becomes empty is reported at the next rescan rather than deleted along (nothing
  deleted unasked).
- **Where "Files outside any model folder" comes from (checked in the code 2026-12-18):** model files
  (FCStd, 3MF, STL) in the library root, and other files in a folder that also has subfolders. Model
  files in a category folder that also holds model folders are reported differently, as "Not
  adopted: has model files of its own and models in its sub-folders" (LIB-13, SPEC-004 D-16; without any record in
  the sub-folders, the folder is asked about instead, SPEC-050). "Create model folder(s)" is
  offered there too, for the loose model files only (Q-190).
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

- Q-185: answered: one model per file name without extension; title = that name (user, 2026-12-18).
- Q-186: answered: yes, "Delete all empty folders" with one confirmation listing them (user,
  2026-12-18).
- Q-187: answered: a rescan after each action (user, 2026-12-18).
- Q-188: answered: delete only folders holding nothing but ignored files; never a hidden subfolder
  (user, 2026-12-18).
- Q-190: answered: yes, also for loose model files in a folder that holds model folders (user,
  2026-12-18).
