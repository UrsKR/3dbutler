# SPEC-048: Folders deeper than category and subcategory

- Status: Partly implemented: 18a (DEP-01 to DEP-05) built 2026-12-23, awaiting the user's check; 18b (DEP-06 to
  DEP-10) open. Approved (user, 2026-12-23); roadmap step 18, split into 18a and 18b (user, 2026-12-21; refined
  2026-12-23)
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
| DEP-05 | The text search, the keyword lists (CAT-11, KEY-05), the cards and the details pages use the whole category path: every level is a filter, and the details page shows every level as a link. | Must |

### Step 18b: add and edit

| ID | Requirement | Priority |
|----|-------------|----------|
| DEP-06 | The pages New model, Import folder and Move (ADD-10, ADD-48, CAT-04) choose the target with one field "Category" for the whole path in place of the two fields "Category" and "Subcategory". It suggests the existing paths while typing; typing a path that does not exist yet adds the missing levels as new folders when the model is saved or moved (Q-285). Empty means the root. | Must |
| DEP-07 | Each level of the path follows the naming rule of LIB-05 and is compared ignoring case and leading or trailing spaces (CAT-09); a level that matches an existing one uses the existing folder's spelling. Empty levels (e.g. `Home //Kitchen`) are refused with a message. | Must |
| DEP-08 | Any level can be renamed (CAT-06 at every depth): its folder is renamed, and everything in it keeps its place below. | Must |
| DEP-09 | Any level can be moved to another place in the tree, with everything in it, by editing its whole path (e.g. `Kitchen / Drawers` to `Home / Kitchen / Drawers`), as a safe move (LIB-16). A target that already exists is refused, so that two levels are never merged silently (Q-288). | Should |
| DEP-10 | Levels that become empty through a move, rename or delete in 3D Butler are deleted (CAT-05, at every depth). | Must |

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

- None (Q-239 to Q-243, Q-285 to Q-288 and Q-291 answered; see Decisions).
- For step 18b (to raise before it starts): "Import folder" still offers groups only at the third level
  of the chosen folder (GRP-29), and skips folders deeper than category / subcategory in a list
  ("deeper than category / subcategory"). Both are tied to the old fixed depth.
