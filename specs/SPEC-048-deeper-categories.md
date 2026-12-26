# SPEC-048: Folders deeper than category and subcategory

- Status: Implemented (step 18 done, 2026-12-23, checked by the user; Q-305 and Q-314 deferred): 18a (DEP-01 to DEP-05) built 2026-12-23, checked by the user; 18b (adding: DEP-06,
  DEP-07, DEP-10 to DEP-13 for the forms) built 2026-12-23, checked by the user; 18c (editing levels: DEP-08,
  DEP-09, DEP-13 for the "Rename or move" page) built 2026-12-23, checked by the user; 18d (DEP-14, DEP-15: the
  panel in place of the page; Q-296 to Q-299) built 2026-12-23, checked by the user; 18e (DEP-16 to DEP-18:
  category in place on the details pages, a grouping page; Q-300 to Q-304) approved by the user 2026-12-23,
  DEP-19 (the category on the overview's cards; Q-306 to Q-309) and DEP-21 (category and keywords on the group
  page; Q-311) added and approved 2026-12-23; 18e built 2026-12-23, checked by the user; 18f (DEP-20:
  inserting levels; Q-310) approved 2026-12-23, built 2026-12-23, checked by the user; 18g (DEP-22: merging
  levels; Q-312, Q-313) approved 2026-12-23, built 2026-12-23, checked by the user. DEP-11 to DEP-13 added (Q-292 to Q-295) and the split into 18b and 18c
  approved by the user 2026-12-23. Approved (user, 2026-12-23); roadmap step 18, split into 18a and 18b (user,
  2026-12-21; refined 2026-12-23)
- Owner: (user)
- Related: SPEC-017 (CAT-01 to CAT-12), SPEC-001 (LIB-02, LIB-05, LIB-15, LIB-16), SPEC-004 (ADD-02,
  ADD-07, ADD-10, ADD-48), SPEC-005 (OVR-13, OVR-14), SPEC-007 (KEY-05), SPEC-014 (GRP-08, GRP-11, GRP-25), SPEC-049,
  SPEC-050

## Purpose

Today a library has at most two levels above a model: category and subcategory (LIB-02); models deeper
down are reported as "needs sorting" and not adopted (CAT-08). Feedback from a user (2026-12-21): deeper
folder structures are common in real libraries, and reporting them all makes a long problems list.

## User story

As a maker with a deeper folder structure, I want 3D Butler to take my models where they are and to let
me sort them into categories of any depth, so that I need not restructure my library first.

## Decisions

- Q-239: option A, any number of category levels (a category path such as `Home / Kitchen / Drawers`),
  built in two steps: 18a recognises and shows deeper paths, 18b edits them (user, 2026-12-23).
- Q-240: no maximum depth (user, 2026-12-23).
- Q-241: a folder with a model record or own model files is a model, and the scan does not look inside
  it (nesting: SPEC-049); a folder with a group record is a group at any depth; every other folder is a
  category level (user, 2026-12-23). Revised by Q-291: the rescan adopts no new groups.
- Q-291: groups stay (one card for a set, own files, own record and page), but the rescan no longer
  guesses groups from the folder structure, which is ambiguous with category paths of any depth; GRP-11
  is withdrawn. New groups come from "Import folder" (GRP-27 to GRP-29) and the move page (MEM-01); a
  folder with own model files and model sub-folders goes to SPEC-049 (Q-245) (user, 2026-12-23).
- Q-292: the list of "Import folder" no longer guesses groups either (GRP-29 withdrawn); importing one
  chosen folder as a group stays (GRP-27, GRP-28) (user, 2026-12-23). See DEP-11.
- Q-293: in the list, folders at any depth inside the chosen folder are imported with their whole path
  inside it; none is skipped as too deep (user, 2026-12-23). See DEP-11.
- Q-294: the proposed path of a single imported folder is taken from the folders above it up to a stop
  folder: at least two levels, unless a stop folder is met among them (user, 2026-12-23). See DEP-12.
- Q-295: renaming and moving a level is one page with one field for the whole path, with suggestions,
  a live description of the effect and refusals before saving; the same help goes into the Category
  field of the other forms (user, 2026-12-23). See DEP-06, DEP-08, DEP-09, DEP-13.
- Q-296: renaming or moving a level happens in a panel below the result heading, like the keyword panel
  (SPEC-051), instead of a page of its own (user, 2026-12-23). See DEP-14.
- Q-297: the "Rename or move" page of 18c is removed (user, 2026-12-23).
- Q-298: the panel's line shows only the operation ("Rename", "Move", "No change") or, in red, a short
  reason (user, 2026-12-23). See DEP-15.
- Q-299: the path fields of New model, Import folder and Move keep their longer line (user, 2026-12-23).
- Q-300: the category of a model or group is changed in place on its details page, with the panel of 18d; the
  "Move" page keeps only the group targets (user, 2026-12-23). See DEP-16, DEP-17.
- Q-301: the page for the group targets gets a new icon that shows it is about grouping, not moving
  (user, 2026-12-23). See DEP-17.
- Q-302: for a member of a group, the category pen holds the group's path; a different path takes the model
  out of the group into that category, and the line says "Leave group" (user, 2026-12-23). See DEP-16.
- Q-303: the grouping page has the icon of two overlapping squares (changed 2026-12-23 to a dashed frame around two
  shapes, which does not look like a copy icon), the label "Add to a group" ("Change group"
  for a member), the title "Group <title>" and the address `/models/<id>/group` (user, 2026-12-23). See DEP-17.
- Q-304: the old addresses `/models/<id>/move` and `/groups/<id>/move` are removed (user, 2026-12-23).
- Q-306: the category on each card and list row of the overview is a button that opens the same panel, so a
  category can be changed on the fly (user, 2026-12-23). After saving, the overview behaves as after a keyword
  change (Q-290, SPEC-051 KWO-05): the card shows its new path and stays until the overview is reloaded or
  filtered again. See DEP-19.
- Q-307: group cards offer it too; the group moves with its members (user, 2026-12-23). See DEP-19.
- Q-308: a card without a category shows "Add category" while the pointer is over it or the button has the
  focus, as "Add keywords" (Q-252) (user, 2026-12-23). See DEP-19.
- Q-309: on the details page the levels stay links, with the pen icon next to them (DEP-16), for now; whether
  the path becomes one button like the keywords is asked again together with Q-305 (user, 2026-12-23).
- Q-311: the details page of a group shows category and keywords just as a model's does: the path with a link
  per level and the pen icon (DEP-16), the levels as marked chips (CAT-11, as long as Q-305 keeps them), and the
  keywords of its members (GRP-04), which are not editable there (SPEC-051 KWO-09) (user, 2026-12-23). See DEP-21.
- Q-312: a level may be moved onto an existing level, which merges them: its content goes into that level, unless
  a name exists on both sides (user, 2026-12-23; revises Q-288 and SPEC-017 D-7, which refused every existing
  target). This is also the reverse of inserting a level (DEP-20). See DEP-22.
- Q-313: the line says "Merge" for it; a clash shows in red (user, 2026-12-23). See DEP-22.
- Q-310: a path below the level's own path inserts levels instead of being refused as "Inside itself": step 18f
  (user, 2026-12-23). See DEP-20.
- Q-242: categories can be added and edited at any depth (user, 2026-12-23); see DEP-06 to DEP-09.
- Q-243: no "Directly in <level>", which would repeat the names (user, 2026-12-23); see DEP-03 and Q-286.
- Q-285: a level is added only by moving or adding a model into it; there are no empty levels (user, 2026-12-23).
- Q-286: the entry for the models directly in a level is "Uncategorized" at every level, the root included
  (replacing "Without category") (user, 2026-12-23).
- Q-287: levels below the second are collapsed until their parent is selected (user, 2026-12-23).
- Q-288: moving a level onto an existing one is refused; levels are never merged (user, 2026-12-23).

## Terms

- **Category path:** the folders between the library root and a model or group folder, e.g.
  `Home / Kitchen / Drawers`. Each folder is a **level**. Category and subcategory of today are the first
  two levels of the path. The path is shown with " / " between the levels; "/" cannot occur in a folder
  name (LIB-05), so the separator is unambiguous.

## Requirements

### Step 18a: recognise and show

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-01 | A model or group can lie at any depth below the root (Q-240); the folders above it form its category path (Q-241). CAT-08 ("needs sorting") no longer applies. | Must |
| DEP-02 | The category navigation of the overview shows the paths as a tree with counts at every level; selecting a level shows everything at and below it (as a category includes its subcategories today, OVR-13). Levels below the second are collapsed until their parent is selected (Q-287). | Must |
| DEP-03 | An entry "Uncategorized" shows the models directly in a level: at the root (replacing "Without category", OVR-14) and within every level that has models of its own next to deeper levels (replacing "Without subcategory"). Its place in the tree shows its level; when selected, the results are headed with the path, e.g. "Home / Kitchen · Uncategorized" (Q-243, Q-286). As today, the entry is left out when it would show no model. | Must |
| DEP-04 | Recognising models and groups (ADD-02) follows Q-241 at any depth: a folder with a group record is a group at any depth (GRP-08), unless it lies inside a model or group folder (GRP-10). The rescan adopts no new groups (GRP-11 withdrawn, Q-291); a folder with model sub-folders and no record is a category level, and its sub-folders are models. | Must |
| DEP-05 | The text search, the keyword lists (CAT-11, KEY-05; until SPEC-062 TRL-12), the cards and the details pages use the whole category path: every level is a filter, and the details page shows every level as a link (since SPEC-062 in the top bar, TRL-01). | Must |

### Step 18b: add and edit

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-06 | The pages New model, Import folder (one folder, one group, "Category for all" of a list) and Move (of a model and of a group) (ADD-10, ADD-48, CAT-04, GRP-17, GRP-27, GRP-28) choose the target with one field "Category" for the whole path, levels separated by "/", in place of the two fields "Category" and "Subcategory". It suggests the existing paths while typing (Q-295); typing a path that does not exist yet adds the missing levels as new folders when the model is saved or moved (Q-285). Empty means the root. Below the field, DEP-13 describes the target. | Must |
| DEP-07 | Each level of the path follows the naming rule of LIB-05 and is compared ignoring case and leading or trailing spaces (CAT-09); a level that matches an existing one uses the existing folder's spelling. Empty levels (e.g. `Home //Kitchen`) are refused with a message. | Must |
| DEP-08 | Any level can be renamed (CAT-06 at every depth): its folder is renamed, and everything in it keeps its place below. The pen icon in the result heading is offered for every selected level and opens one field holding the level's whole path (Q-295): built in 18c as a page "Rename or move", replaced in 18d by the panel of DEP-14 (Q-296, Q-297); changing only its last part renames the level. | Must |
| DEP-09 | Any level can be moved to another place in the tree, with everything in it, by editing its whole path on the same page (e.g. `Kitchen / Drawers` to `Home / Kitchen / Drawers`), as a safe move (LIB-16). Refused: a target that already exists, so that two levels are never merged silently (Q-288; since step 18g an existing level is merged with, DEP-22); a target inside the level itself (since step 18f: inserts levels, DEP-20); an empty path (a level cannot become the root). | Should |
| DEP-10 | Levels that become empty through a move, rename or delete in 3D Butler are deleted (CAT-05, at every depth). | Must |
| DEP-11 | In the list of "Import folder" (ADD-21, ADD-23), each listed folder gets the path of the folders between the chosen folder and it, at any depth (Q-293); nothing is skipped as too deep. The list proposes no group rows (Q-292, GRP-29 withdrawn): a folder whose sub-folders hold model files is a level of the path. "Import as one group" (GRP-28) and importing one chosen folder as a group (GRP-27) stay. | Must |
| DEP-12 | For one imported folder or group (ADD-42, GRP-27), the proposed path consists of the folders above it, from the nearest upwards, ending below the first stop folder: at least the two folders above, unless a stop folder is among them; further up only while no stop folder is met (Q-294). Stop folders: the user's home folder, the top of a disk or mounted volume, and folders named (ignoring case) Documents, Downloads, Desktop, Models, Model, Library, 3D, 3D Models, 3D Printing, STL or Prints. | Must |
| DEP-13 | (For renaming and moving a level, since 18d: DEP-15.) Below each path field (DEP-06, DEP-08), a line says while typing what will happen (Q-295): for each level whether it exists (and in which spelling, DEP-07) or will be created; on the "Rename or move" page, e.g. "Renames Drawers to Drawer parts" or "Moves Drawers with 3 models into Home / Kitchen". A path that would be refused (DEP-07, DEP-09) is named with the reason and the button is disabled until it is changed; the server checks again when saving. | Must |

### Step 18d: renaming and moving in place (user, 2026-12-23)

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-14 | The pen icon in the result heading is a button; it opens a panel below the heading, as an overlay that moves nothing on the page, as the keyword panel does (SPEC-051 KWO-01, KWO-04; overlay: user, 2026-12-23): a field "Path" holding the level's whole path, with the suggestions of DEP-06, the line of DEP-15, and the buttons "Save" and "Cancel". Enter saves, as "Save" does; Escape, "Cancel" and a click outside close the panel without saving, and the focus returns to the pen icon. Saving does what the page of 18c did (DEP-08, DEP-09, DEP-10), checked again by the server; afterwards the overview shows the level at its new place. A refusal when saving is shown in the panel, which stays open. The page "Rename or move" and its address are removed (Q-297). | Must |
| DEP-15 | The panel's line says while typing only what saving will do: "Rename", "Move" or "No change" (for a member of a group on its details page also "Leave group", DEP-16); a path that would be refused shows a short reason in red and disables "Save" and Enter: "Already exists", "Inside itself" (until step 18f, DEP-20), "Empty path", "Empty level", "Model folder in path", "Group folder in path", "File in path", "Unusable name", or "No longer exists" for a level removed meanwhile (Q-298). | Must |

### Step 18e: category in place on the details pages (user, 2026-12-23)

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-16 | (Since SPEC-062, a click on the category opens the panel in place of the pen icon, TRL-05, TRL-07.) On the details page of a model and of a group, a pen icon next to the category path opens the panel of DEP-14 below it, holding the whole path; saving moves the model folder (a group with all its members, GRP-17) as the category target of the Move page did (LIB-15, LIB-16, MEM-06), and the page then shows the new path. The line says "Move" or "No change", or a reason in red (DEP-15). For a member of a group, the field holds the group's path; a different path takes the model out of the group into that category (MEM-03, GRP-26, MEM-07), and the line says "Leave group" instead of "Move" (Q-302). | Must |
| DEP-17 | The Move page of a model keeps only the group targets: "Move into existing group" and "Create new group and move into it" (MEM-01 to MEM-03, MEM-08). It is opened by a new icon, a dashed frame around two shapes as the "Group" command of drawing programs (Q-301, Q-303; two overlapping squares looked like a copy icon, changed by the user 2026-12-23), labelled "Add to a group" ("Change group" for a member); the page is titled "Group <title>" and has the address `/models/<id>/group`. The category target and its path field are removed from it; `/models/<id>/move` is removed (Q-304). | Must |
| DEP-19 | On each card (grid view) and row (list view) of the overview, the category path of a model or group is one button with the accessible name "Change category of <title>"; it opens the panel of DEP-14 at the card, holding the item's whole path, and saving moves the item as on its details page (DEP-16; a group with its members, Q-307; a member is not a card of its own). After saving, the card shows the new path; the overview keeps its filters, search and scroll position, and a card that no longer matches stays until the overview is reloaded or filtered again (Q-306, as KWO-05). A card without a category shows "Add category" in muted text while the pointer is over the card or the button has the focus (Q-308, as Q-252). Without JavaScript the path stays plain text (as KWO-06). | Must |
| DEP-21 | (Since SPEC-062, the path is in the top bar and, as a button, in front of the keywords; there are no chips, TRL-01, TRL-05.) The details page of a group shows category and keywords as a model's details page does (Q-311): the path (DEP-05, DEP-16), the levels as marked chips (CAT-11; Q-305 applies to both pages alike), and the keywords of its members (GRP-04, Q-127) as chips, with the tooltip and light red background of KWO-09 while the pointer is over them; they open no panel. This extends SPEC-014 GRP-13. | Must |
| DEP-18 | The details page of a group no longer offers the Move page: a group can only change its category (DEP-16). Its icon and the address `/groups/<id>/move` are removed (Q-304). | Must |

### Step 18f: inserting levels (user, 2026-12-23)

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-20 | A new path that starts with the level's own path and has more levels below it (e.g. Home / Kitchen / Drawers to Home / Kitchen / Drawers / Inner) inserts levels: everything in the level, including subfolders whose names match the added levels, moves to the last new level, which is created with the levels between it and the old place; the old level keeps its place and name and holds only the new levels (Q-310). The folder is renamed to a temporary name next to itself, the old level is created again, then the missing levels, then the folder is moved in under its new name; if a step fails, the steps before it are undone and nothing is changed (LIB-16). The line says "Move"; "Inside itself" is no longer shown (DEP-15). | Must |

### Step 18g: merging levels (user, 2026-12-23)

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-22 | A new path that names an existing level (case ignored; not the level itself, and not a model or group folder) merges the level into it (Q-312): everything directly in the level moves into the existing level, and the level, now empty, is removed, as are levels left empty above it (DEP-10). The line says "Merge" (Q-313). Refused when a folder or file directly in the level has the name of one directly in the existing level (case ignored; LIB-15, LIB-16): the line says "Name clash: <name>" in red ("Name clash: <name> and <n> more" for several), and nothing changes. Folders are not merged further down: a clash is refused, not merged level by level (simplicity first). System files that do not keep a folder from counting as empty (D-5, e.g. `.DS_Store`) are no clash; the level's own are deleted. This covers the reverse of DEP-20: Home / Kitchen / Drawers / Inner to Home / Kitchen / Drawers. The moves are safe moves: when one fails, the entries moved so far go back and nothing is changed. | Must |

## Acceptance criteria

- **AC-1** (DEP-01, DEP-04): Given `<root>/Home/Kitchen/Drawers/Handle/` with `handle.stl`, when the
  library is rescanned, then "Handle" is adopted with the category path Home / Kitchen / Drawers and no
  "needs sorting" is reported; "Drawers" is not adopted as a group (Q-291). A folder with a group record
  at the fourth level is a group with the category path of the folders above it.
- **AC-2** (DEP-02): Given "Handle" in Home / Kitchen / Drawers and "Lid rack" in Home / Kitchen, when the
  user selects "Home / Kitchen", then both are shown; when the user selects "Drawers", only "Handle".
- **AC-3** (DEP-03): Given AC-2, then the entry "Uncategorized" within "Home / Kitchen" shows only "Lid rack",
  headed "Home / Kitchen · Uncategorized".
- **AC-4** (DEP-05): Given AC-1, when the user searches "drawers", then "Handle" is found; its details
  page shows Home / Kitchen / Drawers with a link per level.
- **AC-5** (DEP-06): Given "Lid rack" in Home / Kitchen, when the user moves it to `Home / Kitchen / Lids`,
  then it is at `<root>/Home/Kitchen/Lids/Lid rack/`, the level "Lids" exists and Home / Kitchen keeps its
  other models.
- **AC-6** (DEP-07): Given the level "Kitchen", when the user types `home / kitchen / Lids`, then the
  existing folders `Home` and `Kitchen` are used.
- **AC-7** (DEP-08): Given "Handle" in Home / Kitchen / Drawers, when the user renames "Drawers" to
  "Drawer Parts", then "Handle" is at `<root>/Home/Kitchen/Drawer Parts/Handle/`.
- **AC-9** (DEP-11): Given a chosen folder with `Home/Slatwall/Shelf/Hook/` and `Home/Slatwall/Shelf/Bracket/`
  with STLs and `A/B/C/D/Deep/` with an STL, when the user opens it in "Import folder", then the list shows
  three model rows: Hook and Bracket with the path Home / Slatwall / Shelf, Deep with A / B / C / D; no
  group row and nothing too deep.
- **AC-10** (DEP-12): Given `<home>/Downloads/Printables/Home/Kitchen/Lid rack/`, the proposed path is
  Printables / Home / Kitchen; given `<home>/Documents/3D Models/Home/Kitchen/Lid rack/`, Home / Kitchen;
  given `<home>/Downloads/Lid rack/`, the root (empty); given `/data/archive/Lid rack/` with no stop folder
  below the top of the disk, data / archive.
- **AC-11** (DEP-13; since 18d replaced by AC-13): Given the level Home / Kitchen / Drawers with 3 models, when the user types
  `Home / Kitchen / Drawer parts` on its "Rename or move" page, then the page says "Renames Drawers to
  Drawer parts"; when the user types `Home / Kitchen / Drawers / Inner`, it says the level cannot be moved
  into itself and the button is disabled.
- **AC-12** (DEP-14): Given the level Home / Kitchen / Drawers selected in the overview, when the user clicks
  the pen icon, then a panel opens below the heading with `Home / Kitchen / Drawers` in the field; when the
  user types `Home / Kitchen / Drawer parts` and presses Enter, then the folder is renamed and the overview
  shows Home / Kitchen / Drawer parts; Escape closes the panel without change.
- **AC-13** (DEP-15): Given AC-12, the line says "No change" at first, "Rename" for `Home / Kitchen / Drawer
  parts`, "Move" for `Home / Drawers`, and "Model folder in path" in red for `Home / Kitchen / Lid rack / Drawers`,
  with "Save" disabled. (Until step 18f, `Home / Kitchen / Drawers / Inner` showed "Inside itself"; it now inserts
  a level, DEP-20.)
- **AC-14** (DEP-16): Given model "Hook" in `Home/Slatwall/Hook/`, when the user opens the category pen on its
  details page, types `Workshop / Wall` and presses Enter, then the model is at `Workshop/Wall/Hook/` and the
  page shows Workshop / Wall; the line said "No change" at first and "Move" after typing.
- **AC-15** (DEP-16, Q-302): Given member "Cloud" of group "Shelf" in `Home/Slatwall/Shelf/`, the pen holds
  `Home / Slatwall`; typing `Workshop` shows "Leave group", and saving puts the model at `Workshop/Cloud/`
  without "Member of".
- **AC-16** (DEP-16, DEP-18): Given group "Shelf" with two members, when its category is changed to `Workshop`
  on its details page, then `Workshop/Shelf/` holds both members; the group page has no Move icon, and
  `/groups/<id>/move` answers 404.
- **AC-17** (DEP-17): Given model "Hook", its details page has "Add to a group", which opens "Group Hook" at
  `/models/<id>/group` with only the two group targets; `/models/<id>/move` answers 404.
- **AC-18** (DEP-19): Given the overview filtered to Home / Slatwall with model "Hook", when the user clicks its
  category on the card, types `Workshop / Wall` and saves, then the model is at `Workshop/Wall/Hook/`, the card
  shows Workshop / Wall and stays until the overview is filtered again; Escape returns the focus to the button.
- **AC-19** (DEP-19, Q-308): Given "Loose" in the library folder, its card shows "Add category" only while the
  pointer is over it; saving `Garden` moves it to `Garden/Loose/`.
- **AC-21** (DEP-21): Given group "Shelf" in Home / Slatwall whose members have the keywords "wall" and "gift",
  its details page shows Home / Slatwall with the pen icon, the chips "Home" and "Slatwall" marked as category
  and subcategory, and "wall" and "gift" with the tooltip of KWO-09.
- **AC-20** (DEP-20): Given Home / Kitchen / Drawers with "Handle" and the subfolder level Small, when the path
  is changed to `Home / Kitchen / Drawers / Inner`, then the line says "Move", and after saving `Home/Kitchen/
  Drawers/Inner/Handle/` and `Home/Kitchen/Drawers/Inner/Small/` exist and `Home/Kitchen/Drawers/` holds only
  `Inner`; when the move of the folder fails, `Home/Kitchen/Drawers/` is as before.
- **AC-22** (DEP-22): Given Home / Kitchen / Drawers holding only the level Inner with "Handle" and "Knob", when
  Inner's path is changed to `Home / Kitchen / Drawers`, then the line says "Merge", and after saving "Handle"
  and "Knob" are directly in `Home/Kitchen/Drawers/` and `Inner` is gone.
- **AC-23** (DEP-22): Given Kitchen / Drawers with "Handle" and "Old handle" and Home / Kitchen / Drawers with
  "Handle", when Kitchen / Drawers is changed to `home / kitchen / drawers`, then the line says "Name clash:
  Handle" in red, "Save" is disabled, and nothing changes; without the clash, both models end in
  `Home/Kitchen/Drawers/` and `Kitchen/` is removed.
- **AC-8** (DEP-09): Given the level `Kitchen / Drawers` and no `Home / Kitchen / Drawers`, when the user
  changes its path to `Home / Kitchen / Drawers`, then everything in it is moved there; if
  `Home / Kitchen / Drawers` exists, the change is refused with a message.

## Considerations

- **Usable without 3D Butler:** the folders stay the only place of the path; nothing about the path is
  written into the records (CAT-03).
- **Adding a level without a model:** a level exists only as a folder with something in it; an empty
  folder would be deleted (CAT-05) or reported (ADD-07). So a new level is added by moving or adding a
  model into it (DEP-06), not on its own (Q-285).
- **Addresses:** the overview's filter addresses use `cat` and `sub` today; 18a needs one parameter for
  the whole path. Old bookmarks with `cat` and `sub` keep working. Built (18a): `cat` holds the whole path
  with "/" between the levels (`?cat=Home/Kitchen/Drawers`, URL-encoded), `direct=1` selects
  "Uncategorized"; old `sub`, `nosub` and `nocat` are still read.
- **Renaming in 18a:** the rename icon in the result heading (CAT-06) is offered for the first two levels
  only, as before; renaming any level is DEP-08 (18b).
- **Size:** 18a touches the scan, the navigation, the filters, search and the keyword lists; 18b the
  three forms, the rename page and moving folders. Each step gets its own review.

## Out of scope

- Models outside the library root.
- Model folders inside model folders and groups outside the third level (SPEC-049).
- Merging two levels into one.

## Open questions

- None for this spec (Q-239 to Q-243, Q-285 to Q-288 and Q-291 to Q-304 answered; see Decisions). Q-305
  (removing the category chips of CAT-11) was raised during 18e and deferred by the user into a separate change.
  Q-314 (editing from the "Uncategorized" view) was raised after 18g and deferred by the user for later
  consideration.
