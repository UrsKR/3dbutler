# SPEC-014: Groups of models

- Status: Implemented (step 5a built 2026-12-16: GRP-01, GRP-08 to GRP-12, GRP-20, GRP-25, GRP-26 rescan part; step 5b built 2026-12-16: GRP-27 to GRP-31, added by Q-129 and approved by the user 2026-12-16; step 5c built 2026-12-16: GRP-04, GRP-13, GRP-14, GRP-15, approved by the user 2026-12-16; step 5d built 2026-12-16: GRP-16, GRP-17, GRP-18, GRP-24, GRP-26 deletion part, choosing the thumbnail of GRP-14, approved by the user 2026-12-16). Implemented; released as version 0.5.0. Deferred and withdrawn requirements excluded; GRP-23 withdrawn 2026-12-17 with SPEC-008. Approved by the user 2026-12-16 for build step 5. GRP-11 and the group count of GRP-25 withdrawn, GRP-08 extended to any depth, with SPEC-048 step 18a (user, 2026-12-23; SPEC-048 Q-291).
- Related: SPEC-001, SPEC-002, SPEC-004, SPEC-005, SPEC-006, SPEC-007, SPEC-009, SPEC-017, SPEC-027, SPEC-029, SPEC-034

## Purpose

Some models belong together: parts of one project, a base model and its add-ons,
or a set of variants. They are kept in one group folder. Each member is an ordinary
model with its own record; the overview shows the group as one entry.

## Decisions (user, 2026-12-16)

- **Q-004, storage:** option A. A group folder holds the group record
  `3dbutler-group.json`, one model folder per member, and optionally files of its own.
  Option B (several models' files in one folder) does not fit the cases below.
- **Q-127, members are models (revises Q-114, Q-121, Q-124, Q-125):** each member folder has
  an ordinary model sidecar `3dbutler.json` (SPEC-002), with its own title, source links,
  creator, licence, keywords and part names. A model folder directly inside a group folder
  is a member; nothing else marks membership (no keyword). Moving a member folder out of
  the group folder by hand makes it a normal model at the next rescan, and moving a model
  folder in makes it a member. The group record holds only id, title, description, the
  chosen thumbnail, the part names of the group's own files and timestamps. Members have
  the usual details and edit pages; their title can be changed, which renames the member
  folder and its files as for any model.
- **Q-113, recognition (revised 2026-12-23 by SPEC-048 Q-291: the rescan adopts no groups):** automatic at the third level only (category / subcategory /
  group). A folder like `Home/Shelf` with model folders below could equally be a
  subcategory, so groups at other levels are not recognised automatically (marking them, GRP-19, was withdrawn).
- **Q-114 (still valid in part):** members do not appear as cards of their own in the
  overview; the group's thumbnail comes from the group's own files first.
- **Q-115:** no nesting. A group contains members and its own files, never another group.
- **Q-123:** groups at other levels were deferred; GRP-19 withdrawn (user, 2026-12-26).
- **Q-126:** moot; the metadata fetch was withdrawn with SPEC-008 (user, 2026-12-17; GRP-23).
- **Confirmed additions:** GRP-04, GRP-12, GRP-17 and GRP-18 (user, 2026-12-16), adjusted to Q-127.
- **Q-130, counts and split (user, 2026-12-16):** overview counts count cards, a group once (GRP-04). The pages are built in two steps: 5c overview and viewing, 5d editing.
- **Q-129, importing groups (user, 2026-12-16):** "Import folder" recognises groups: a folder with model files and model sub-folders is imported as a group (GRP-27); a list of folders directly in the chosen folder can be imported as one group (GRP-28); deeper in a list, the rule of GRP-11 applies relative to the chosen folder (GRP-29). Built next, as step 5b; the group pages become step 5c.
- **Q-128, empty groups:** removed instead of kept (user, 2026-12-16): only when no member and no own file is left, after a deletion in the app and on a rescan (GRP-26).
- **Scope of step 5:** recognising and adopting groups and their members, the group on the
  overview, the group's details and edit pages, and the members' pages. Moving models into
  or out of groups in the app (GRP-02) and choosing a group on creation or import (GRP-03)
  are deferred.

## Cases (2026-12-16)

Three kinds of group, taken from the user's collection, which the user confirmed as groups (the real
folders: `local/collection-notes.md`, git-ignored). The names below are examples used in the
acceptance criteria and tests. Step 4a reports such folders as "not adopted"; none holds a sidecar.

- **G-1 Variants without own files:** `Home/Slatwall/Shelf/` contains only member folders:
  `4mm Hooks Spacer/`, `5mm Hooks Spacer/` (many STLs) and `Cloud/`.
- **G-2 Base model and add-on:** `Toys & Gaming/Board Games/Elderfields/` contains
  `Elderfields Token Organizer/` (STLs, a 3MF, a ZIP, a .webloc, README, LICENSE)
  and `Accessory Remix/` (STLs, README, LICENSE). The add-on is a remix with its own licence.
- **G-3 Group with its own files:** `Toys & Gaming/Miniatures/Droid7/` contains
  `droid7.3mf` directly in the group folder, which combines parts of the members into one
  print project, and the members `Core/`, `Fitted Torso/` (STLs, a PDF) and
  `Gear Set/` (an STL, a .webloc).

## Terms

- **Group folder:** a folder with the group record `3dbutler-group.json`.
- **Member:** a model whose folder lies directly in a group folder.
- **Group's own files:** the files directly in the group folder, except the group record.

## Requirements

| ID | Requirement | Priority | Origin |
|----|-------------|----------|--------|
| GRP-01 | The system shall support groups as defined above: a group folder with the group record, members, and optionally files of its own. | Must | LIB-03, Q-004 |
| GRP-02 | Move models into, out of and between groups in the app. (By hand in the file manager it works through GRP-10.) | Moved to SPEC-035 MEM-02, MEM-03 (user, 2026-12-16) | LIB-08 |
| GRP-03 | Choose an existing group when creating or importing a model. (Importing groups: GRP-27 to GRP-31.) | Moved to SPEC-035 MEM-04 (user, 2026-12-16) | ADD-06 (old) |
| GRP-04 | The overview shows a group as one card: thumbnail (GRP-14), title, category / subcategory, and the keywords of its members, marked as group, with the number of its members; this mark leads to the group's page, as the title does, in the grid and in the list (user, 2026-12-26). Members get no card of their own. A group matches search and filters (category, file type, keyword) when the group itself or any of its members matches, e.g. by a member's title or creator; wherever the overview would list a member, it lists the member's group once. For sorting, the group's date is the latest change of the group or any member. Counts in the overview count cards: a group counts once, in the result count (e.g. "95 models and 3 groups"), the category tree and the file type filter (Q-130); the Keywords page keeps counting models. | Must | OVR-02, OVR-08, Q-114, Q-127 |
| GRP-05 | Show other models of the same group on the details page. | Withdrawn (user, 2026-12-16): the member's page links to its group (GRP-15), and the group page lists all members (GRP-13). | DET-12 |
| GRP-06 | Keywords on groups. | Withdrawn (Q-127): keywords belong to the members; the group card shows them (GRP-04). | KEY-08 |
| GRP-07 | Overview: one card per group or a flat list with a group label? | Decided: one card per group (GRP-04). | Q-014 |
| GRP-08 | A group folder sits where a model folder may sit (`<root>/<category>/<subcategory>/<group>/`; since SPEC-048, at any depth: DEP-04). Members take the group's category path; the group level does not count as a category level (CAT-01). | Must | G-1 to G-3 |
| GRP-09 | The group record holds: id, title, description, the chosen thumbnail file (`preview_file`, a path relative to the group folder, GRP-14), the part names of the group's own files (`file_info`, SPEC-027), `created_at` and `updated_at`. It holds nothing about the members. | Must | Q-127 |
| GRP-10 | Membership follows the location: a model folder directly in a group folder is a member, at every rescan. A group folder is not a model folder; member folders inside it are no conflict under LIB-13. A group folder inside a group folder or a model folder is reported as a problem (Q-115). | Must | Q-127 |
| GRP-11 | ~~A rescan that adopts (SPEC-004 ADD-01) adopts a folder as a group when all of these hold: it is at the third level below the root (category / subcategory / folder); it has no sidecar and no group record; at least one non-hidden folder directly in it contains model files (the CAD and printable types of FIL-02) or a sidecar. Model files directly in the folder do not prevent this (G-3). The group record gets the folder name as title. Each folder directly in it with model files and no sidecar is adopted as a member, like any candidate (ADD-03, ADD-06): title from the folder name, keyword "auto-adopted", source links from its own link files. Link files directly in the group folder stay as the group's own files. Nothing is renamed.~~ | Withdrawn (user, 2026-12-23; SPEC-048 Q-291): with category paths of any depth (SPEC-048), a folder with model sub-folders can as well be a category level, so the rescan no longer guesses groups from the folder structure. Groups are recognised by their record at any depth (DEP-04); new groups come from "Import folder" (GRP-27 to GRP-29) and the move page (SPEC-035 MEM-01). A folder with own model files and model sub-folders: SPEC-049 (Q-245). | Q-113, Q-127 |
| GRP-12 | Below a member, LIB-13 applies as for any model: a folder with model files inside a member folder is reported as nested, and the rest of the group is adopted and shown. (Revised by SPEC-059 SUB-01: only a folder with a record of its own is reported.) | Must | Q-115 |
| GRP-13 | The details page of a group shows title, category / subcategory, description, the 3D view, the group's own files (with the actions of a model's file list), and then one section per member, in alphabetical order of title: the member's title as a link to its page and its files with preview icon, Open and Show in folder. Creator, licence and source links are shown on the member's own page only (user, 2026-12-17). Category and the members' keywords are shown as on a model's page (SPEC-048 DEP-21, user 2026-12-23). | Must | Q-127 |
| GRP-14 | The thumbnail source of a group (PRV-05 for groups): the chosen thumbnail file (DET-09; it may be a file of a member); otherwise the first 3MF, then the first STL, then the first OBJ (SPEC-020) among the group's own files; otherwise the same rule over the members, in alphabetical order of member folder and then file; otherwise the placeholder. The 3D view on the group page starts with this file (Q-109). If the chosen file no longer exists, the automatic choice applies. | Must | Q-114 |
| GRP-15 | A member has the details and edit pages of a model (SPEC-006), with a link to the group (first "Member of <group>" below the title; since SPEC-062 the last entry in the top bar, TRL-02). Its edit page has no category fields (moving out of a group is GRP-02). Changing its title renames the member folder and its files inside the group folder (LIB-05, LIB-14). Its own thumbnail follows PRV-05 and is used on its own page only. | Must | Q-127 |
| GRP-16 | The edit page of a group has title and description, and the group's own files with the actions of a model's edit page (delete, rename, add, part names, "Tidy file names"), named after the group's title. Changing the group's title renames the group folder and the group's own files (LIB-14); members keep their folders and file names. The single-part setting (SPEC-027 PRT-11) is not offered for groups. Since step 25 (SPEC-063) title and description are edited in place on the group's page; the edit page, "Edit files", has the group's own files. | Must | Q-121, Q-127 |
| GRP-17 | Changing a group's category or subcategory moves the group folder with all members (LIB-15); changing its title renames the group folder (LIB-05). A group folder is no category: moving a model into it is refused (confirmed by the user 2026-12-16). | Must | LIB-05, LIB-15 |
| GRP-18 | Deleting a group (SPEC-029 TRS-02) deletes the group folder with all members; the confirmation names the number of members and files. | Must | SPEC-029 |
| GRP-19 | ~~Marking a folder at another level as group (for groups outside the third level).~~ | Withdrawn (user, 2026-12-26); earlier deferred (Q-123) | Q-113 |
| GRP-20 | Each member has its own source links, creator and licence, in its own sidecar (SPEC-002). | Must | Q-124, Q-127 |
| GRP-21 | Orphaned member entries in the group record. | Withdrawn (Q-127): the group record holds no member data. | Q-125 |
| GRP-22 | Creating a new member folder in the app. (Renaming members: GRP-15.) | Moved to SPEC-035 MEM-04, MEM-05 (user, 2026-12-16) | Q-122 |
| GRP-23 | ~~Metadata fetch for members. As members are models, the fetch of SPEC-008 may work on a member's page as on any model's.~~ | Withdrawn (2026-12-17, with SPEC-008) | Q-126 |
| GRP-24 | When a member's folder or files are renamed in the app, and the group's chosen thumbnail is among them, the group record follows the new name (as TDY-06 for models). | Must | Q-127 |
| GRP-25 | ~~The rescan report (SPEC-004 ADD-09) counts adopted groups separately from adopted models, e.g. "1 group and 3 models were adopted"; adopted members count as models.~~ Groups removed under GRP-26 are named in the report. | Must; the counting of adopted groups withdrawn with GRP-11 (user, 2026-12-23; SPEC-048 Q-291) | Q-127 |
| GRP-26 | An empty group is removed: a group folder that holds no member and no files except the group record (and system files such as `.DS_Store`, as for LIB-19) is deleted with its record, and category and subcategory folders that become empty go too (LIB-19). This happens right after the app deletes the group's last member, and on a rescan that finds such a group (e.g. its last member moved out by hand). A group without members that still holds files of its own is not removed; it is reported as a problem "Group without members". | Must | user, 2026-12-16 |
| GRP-27 | "Import folder" (SPEC-004 ADD-48) imports the chosen folder as a group when it has model files directly in it and at least one non-hidden sub-folder with model files directly in it (case G-3). The preview shows the group's title (proposed from the folder name), category and subcategory (proposed as in ADD-42), all editable; the resulting group folder (LIB-05, with collision suffix); the group's own files; and the members, one per such sub-folder, with their file counts. Sub-folders without model files, and folders below a member, are listed as not imported. (Revised by SPEC-059 SUB-08: folders below a member are imported with it, except models of their own.) (Since step 20e, the user is asked what such a folder is, and a group is one of the answers: SPEC-050 CLN-10, CLN-18.) | Must | user, 2026-12-16 (Q-129) |
| GRP-28 | In the list of "Import folder" (ADD-21, ADD-48), when every listed folder lies directly in the chosen folder, the user can choose "Import as one group named <folder name>". The group's title, category and subcategory are then proposed as in GRP-27 and editable, in place of "Category for all"; the selected folders become its members. | Must | user, 2026-12-16 (Q-129) |
| GRP-29 | ~~In the list of "Import folder", a folder at the third level of the path inside the chosen folder (category / subcategory / folder) with at least one sub-folder with model files directly in it is listed as one group row, naming its members; it is imported as a group with these members and its own files (the rule of GRP-11, relative to the chosen folder). Without it, such members would be listed as too deep. With "Category for all", the group goes into that category.~~ | Withdrawn (user, 2026-12-23; SPEC-048 Q-292): the list guesses no groups, as the rescan (Q-291); folders at any depth are listed with their whole path (DEP-11). | user, 2026-12-16 (Q-129) |
| GRP-30 | Importing a group copies the files directly in the group folder as its own files, and the files directly in each member folder into a member folder of the same name (ADD-43 per folder). It writes the group record (title, GRP-09) and a sidecar per member: title from the folder name, keyword "auto-adopted" (ADD-27), source links from the member's link files (ADD-06). A group is imported all or nothing (ADD-45); an error in one group does not stop the others (ADD-24). | Must | user, 2026-12-16 (Q-129) |
| GRP-31 | Imports with a group run as the list import does, with progress and result (ADD-24, ADD-28); the result names the imported groups and the number of their members. | Must | user, 2026-12-16 (Q-129) |

## Acceptance criteria

- **AC-1** (GRP-11, G-1): ~~Given `Home/Slatwall/Shelf/` with three member folders holding STLs, when the user rescans, then `3dbutler-group.json` is written in `Shelf/` with title "Shelf", each member folder gets a `3dbutler.json` with its folder name as title and the keyword "auto-adopted", nothing is renamed, and the report says "1 group and 3 models were adopted".~~ Withdrawn with GRP-11 (user, 2026-12-23; SPEC-048 Q-291).
- **AC-2** (GRP-11, G-3): ~~Given `Toys & Gaming/Miniatures/Droid7/` with `droid7.3mf` and member folders, when the user rescans, then it is adopted as one group with three members.~~ Withdrawn with GRP-11 (user, 2026-12-23; SPEC-048 Q-291).
- **AC-3** (GRP-11): ~~Given `Home/Shelf/Variant/` (second level) with STLs in both, when the user rescans, then no group is adopted and the folder is still reported as nested.~~ Withdrawn with GRP-11 (user, 2026-12-23; SPEC-048 Q-291).
- **AC-4** (GRP-11, GRP-20, ADD-06): ~~Given a `.webloc` file in the member folder `Gear Set/`, when the group is adopted, then its URL is a source link of the member "Gear Set".~~ Withdrawn with GRP-11 (user, 2026-12-23; SPEC-048 Q-291).
- **AC-5** (GRP-04): Given the group "Droid7" with three members, when the overview opens, then it shows one card "Droid7" marked as group with "3 members", and no card for "Core".
- **AC-6** (GRP-04): Given the group "Droid7", when the user searches for "Fitted Torso", then the card of "Droid7" is shown once.
- **AC-7** (GRP-14): Given "Droid7", the group's thumbnail is rendered from `droid7.3mf`; given "Shelf" (no own files), from the first STL of `4mm Hooks Spacer/`.
- **AC-8** (GRP-13): Given "Droid7", when its details page opens, then `droid7.3mf` is listed first, followed by the sections "Core", "Fitted Torso" and "Gear Set", each linking to the member's page.
- **AC-9** (GRP-15, GRP-20): Given the member "Accessory Remix", when the user sets its creator, licence and a source link on its edit page and saves, then they are stored in `Accessory Remix/3dbutler.json` and shown on the member's page; the group page does not show them (changed by the user 2026-12-17).
- **AC-10** (GRP-15): Given the member "Core", when its title is changed to "Core parts", then its folder is `Droid7/Core parts/`, its files are renamed by LIB-14, and it is still a member of "Droid7".
- **AC-11** (GRP-10): Given the member folder `Cloud/` moved by hand to `Home/Slatwall/Cloud/`, when the user rescans, then "Cloud" is a normal model with a card of its own and "Shelf" has two members; moving it back makes it a member again.
- **AC-12** (GRP-10, GRP-12): Given a group folder inside a group folder, or a folder with model files inside a member folder, then a problem is reported for that folder and the group is still shown.
- **AC-13** (GRP-16, GRP-17): Given the group "Shelf", when its title is changed to "Slatwall Shelf", then the group folder is renamed, and no member folder or member file is renamed; when its category is changed, the group folder with all members is at the new place and all pages work under the same addresses.
- **AC-14** (GRP-18): Given a group with three members, when the user deletes the group and confirms, then the group folder with all members is gone.
- **AC-15** (GRP-24): Given "Shelf" with a chosen thumbnail in `Cloud/`, when the member "Cloud" is renamed to "Cloud shelf" in the app, then the group's thumbnail is still that file under its new path.
- **AC-16** (GRP-26): Given the group "Shelf" with one member and no own files, when the user deletes that member and confirms, then the folder `Shelf/` is gone; given the same group with its member moved out by hand, the next rescan removes `Shelf/` and the report names it.
- **AC-17** (GRP-26): Given "Droid7" whose members were all deleted, then `droid7.3mf` and the group remain, and the problem list shows "Group without members" for it.
- **AC-18** (GRP-27, GRP-30): Given `Droid7/` outside the library with `droid7.3mf` and the sub-folders `Core/`, `Fitted Torso/` and `Gear Set/` with STLs, when the user imports it with category "Toys & Gaming" and subcategory "Miniatures", then the library contains `Toys & Gaming/Miniatures/Droid7/` with the group record, `droid7.3mf` and three member folders, each with its files and a sidecar labelled "auto-adopted"; the source folder is unchanged.
- **AC-19** (GRP-28): Given `Shelf/` outside the library with three sub-folders holding STLs and no files of its own, when the user chooses "Import as one group named Shelf" and imports, then one group "Shelf" with three members is created; without that choice, three separate models are created as before.
- **AC-20** (GRP-29): Withdrawn with GRP-29 (SPEC-048 AC-9). ~~Given a source folder with `Home/Slatwall/Shelf/` holding three model sub-folders and `Home/hook/` with an STL, when the user opens it in "Import folder", then the list shows "hook" as a model row and "Shelf" as one group row with three members, and nothing is listed as too deep.~~
- **AC-21** (GRP-30): Given a group import where copying one member's file fails, then nothing of that group remains in the library, the error is reported, and the other selected folders are imported.

## Open questions

None. Q-127 (this revision), Q-128 (empty groups), Q-129 (importing groups) and Q-130 (counts) were decided by the user on 2026-12-16.
