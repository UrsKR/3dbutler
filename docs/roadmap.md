# Roadmap

Each build step: specs approved -> tests written -> production code until all
tests pass -> user review. Claude asks before starting each step.
Order approved by the user on 2026-12-13.

| Step | Content | Specs / requirements | Status |
|------|---------|----------------------|--------|
| 1 | Walking skeleton: `3dbutler` command, settings and first start, reading existing models from their sidecars (index), categories derived from location, import dialog, overview with category navigation, keyword filter and text search | SPEC-015, SPEC-011, SPEC-001 (without rename/move), SPEC-002 (record format), SPEC-003 (classification), SPEC-017 (read-only part), SPEC-004 ADD-06, ADD-10 to ADD-13, SPEC-005 | Done, reviewed and approved by the user (2026-12-14) |
| 1b | Overview additions: grid/list toggle, file type filter, "Without category" / "Without subcategory"; path picker for library and slicer (ADR-0002; slicer part removed 2026-12-14) | SPEC-005 OVR-07, OVR-08, OVR-14; SPEC-011 SET-09 to SET-14 | Done, reviewed and approved by the user (2026-12-14) |
| 1c | Creating a missing library directory: on save in the settings, via "Create it" when missing at start, "New folder" in the picker; `--library` refuses missing paths | SPEC-011 SET-07, SET-15 to SET-19; SPEC-015 RUN-07; SPEC-001 LIB-11 | Done, reviewed and approved by the user (2026-12-14) |
| 1d | Import folder: copy a single model folder from anywhere on the disk into the library, title and categories proposed from its path | SPEC-004 ADD-40 to ADD-47 | Done, reviewed and approved by the user (2026-12-14) |
| 2 | Details page and editing, split into sub-steps 2a to 2j (Q-078), see below | SPEC-006, SPEC-002, SPEC-003, SPEC-007, SPEC-018, SPEC-027, SPEC-001, SPEC-017, SPEC-005 | Done, reviewed and approved by the user (2026-12-15); look-and-feel round on the details page and top bar included. Released as version 0.2.0 |
| 3 | Preview: STL and 3MF 3D view, thumbnails | SPEC-009; SPEC-006 DET-03, DET-09 (Q-079) | Done, reviewed and approved by the user (2026-12-15); decisions D-1 to D-8 of SPEC-009 confirmed; thumbnail choice revised (Q-110, Q-111). Released as version 0.3.0 |
| 3+ | Follow-ups from step 3, done before step 4 (user, 2026-12-15): 3a 3MF files in other units than millimetres; 3b removing cached thumbnails of models that no longer exist; 3c finding out why some 3MF files load slowly; 3d showing the picture stored in FreeCAD files for models without STL or 3MF | SPEC-009 (D-1, D-5, PRV-07, PRV-13), SPEC-012 (narrowed 2026-12-15) | Done, reviewed and approved by the user (2026-12-15): 3a, 3b, 3d built; 3c: three.js loader kept, own reader deferred (SPEC-033). Released as version 0.3.1 |
| 3++ | Clean-up before step 4 (user, 2026-12-16): tidy the file names of a model or of a single file with the current title (LIB-14 rules); delete a file or a model on the edit page | SPEC-034 TDY-01 to TDY-06; SPEC-029 TRS-01 to TRS-04 | Done, reviewed and approved by the user (2026-12-16); TDY-04 wording corrected to match AC-4; confirmations as dialogs titled "3DButler". Released as version 0.3.5 (user, 2026-12-16); step 4 will be 0.4.0 |
| 4a | Discovery: the rescan button adopts new model folders automatically, labels them, warns about folders it cannot adopt (Q-112) | SPEC-004 ADD-01 to ADD-03, ADD-06 to ADD-09; SPEC-001 LIB-13; SPEC-017 CAT-08; SPEC-007 KEY-10 (D-11) | Done, reviewed and approved by the user (2026-12-16); D-14, D-15 confirmed |
| 4b | Bulk import: copy many model folders from a source directory, categories from the relative path | SPEC-004 ADD-20 to ADD-25, ADD-27, ADD-28 (ADD-26 deferred) | Specs approved by the user (2026-12-15); revised and approved 2026-12-16 (ADD-23 per Q-119 option B, ADD-25 wording, ADD-27, ADD-28, no cancelling). Built 2026-12-16, awaiting the user's review. Step 4 released as version 0.4.0 |
| 4c | One import: folder import and bulk import merged into "Import folder"; "Import" menu in the overview's top bar (user, 2026-12-16) | SPEC-004 ADD-40, ADD-46, ADD-48; SPEC-005 OVR-17 | Built 2026-12-16, awaiting the user's review. Released as version 0.4.1 (user, 2026-12-16) |
| 5 | Groups (before step 6, user 2026-12-15); cases from the collection: Skadis/Shelf, Etherfields, Dummy13 (SPEC-014 G-1 to G-3). Split into 5a and 5b, each with its own review (user, 2026-12-16). Step 5 released as version 0.5.0 (user, 2026-12-16) | SPEC-014 (GRP-02, GRP-03, GRP-19, GRP-22 deferred; GRP-23 with step 6; GRP-05, GRP-06, GRP-21 withdrawn) | Spec approved by the user (2026-12-16; revised per Q-127, Q-128). Done; released as version 0.5.0 (2026-12-16) |
| 5a | Groups, recognition and records: a rescan adopts groups at the third level and their members, membership follows the location, empty groups are removed, problems reported ("Group without members", groups inside groups); report counts groups. Until 5b, members show as separate cards | SPEC-014 GRP-01, GRP-08 to GRP-12 (GRP-09: the group record), GRP-20, GRP-25, GRP-26; AC-1 to AC-4, AC-11, AC-12, AC-16 (rescan part), AC-17 | Done, reviewed and approved by the user (2026-12-16) |
| 5b | Groups, import: "Import folder" recognises groups (a folder with model files and model sub-folders; a list as one group; groups deeper in a list), with progress and result (Q-129, user 2026-12-16) | SPEC-014 GRP-27 to GRP-31; SPEC-004 ADD-48; AC-18 to AC-21 | Done, reviewed and approved by the user (2026-12-16) |
| 5c | Groups, overview and viewing: group cards with search, filters, sorting and counts (Q-130), the group's details page with its own files and member sections, the group thumbnail, member pages with "Member of <group>" and without category fields | SPEC-014 GRP-04, GRP-13, GRP-14, GRP-15; AC-5 to AC-10 | Done, reviewed and approved by the user (2026-12-16) |
| 5d | Groups, editing: the group's edit page (title, description, own files), renaming and moving a group, deleting a group, the chosen thumbnail following renames, removing a group after its last member is deleted. Step 5 then released as version 0.5.0 | SPEC-014 GRP-16, GRP-17, GRP-18, GRP-24, GRP-26 (deletion part); AC-13 to AC-16 | Done, reviewed and approved by the user (2026-12-16); tidying a group's own files follows TDY-01, an empty group also goes after its last own file is deleted, deleting a group always deletes its files, models cannot be moved into a group folder. Released as version 0.5.0 |
| 5e | Tidying long names of other files in single-part models: the only other file of its extension with a multi-word name becomes `<title>.<extension>` (Q-131, user 2026-12-16); a separate step after 5d | SPEC-001 LIB-14 (Q-131 exception), AC-23; SPEC-034 AC-8 | Spec change approved by the user (2026-12-16). Done, reviewed and approved by the user (2026-12-16). Released as version 0.5.1 |
| 5f | Managing group membership: start a group from a model (it becomes the first member), move models into, out of and between groups, create or import a model into a group, add models from the group page (Q-132, user 2026-12-16) | SPEC-035 MEM-01 to MEM-07 (takes over SPEC-014 GRP-02, GRP-03, GRP-22) | Spec approved by the user (2026-12-16; Q-133, Q-134 as proposed). Done, reviewed and approved by the user (2026-12-17); move page shows every target, unavailable ones disabled, members can start a new group next to their current one (Q-135). Released as version 0.5.5 |
| 6 | External systems reduced to offline work: the spike on foundries (Q-019) was done 2026-12-17 and the metadata fetch then withdrawn by the user (SPEC-008, DET-08, GRP-23). Step 6 consists of 6a (tests) and 6b (license summary), in this order (user, 2026-12-17) | | |
| 6a | Tests on Windows and Linux | SPEC-028 (GitHub Actions, public repository, Q-138) | Built 2026-12-17: workflow `.github/workflows/tests.yml`; first green run on Linux, Windows and macOS (run 50019918715, commit 7d8947f). Fixes: three.js was git-ignored; tests made platform-independent; NFR-13 (paths with `/`). Done, reviewed and approved by the user (2026-12-17) |
| 6b | License links and suggestions (go given by the user 2026-12-17): built-in list of common licenses with a link to the license text, suggestions while typing, offline; no summaries (user, 2026-12-17; Q-136, Q-147) | SPEC-036; SPEC-006 DET-15 | |
| 7 | Own creations: published and unpublished, overview filter (after step 6, user 2026-12-15) | SPEC-031 (to be refined first: Q-084 to Q-089, Q-099 to Q-102) | |

## Step 2 sub-steps (approved 2026-12-14, Q-078)

Each sub-step is specified, tested and reviewed on its own. Sub-steps without a
dependency can be built in any order; the order below is the proposal.

| Sub-step | Content | Requirements | Depends on |
|----------|---------|--------------|------------|
| 2a | Fixes from earlier reviews: filters keep a typed search; "other files" in the file type filter; test for Ctrl+C during an import | OVR-04 (P-02, AC-2a), OTH-06, SPEC-004 AC-16 (P-05) | - (done, approved by the user 2026-12-14) |
| 2b | Details page, read-only: all record fields, category and subcategory, files grouped by category with size and date, other files in their own section, description as plain text, source link in a new tab | DET-01, DET-02, DET-04, DET-06, DET-10, DET-14 (display), DET-16, FIL-04, OTH-01, LIB-17 | - (done, approved by the user 2026-12-14) |
| 2c | Editing the record, except the title: description, source links, original title, creator, license; conflict check; warning on unsaved changes | DET-05 (without title), MOD-04, MOD-09, DET-13 | 2b (done, approved by the user 2026-12-14) |
| 2d | Keywords on the details page: add and remove, autocomplete; category and subcategory shown as keywords | KEY-01 to KEY-04, CAT-11 | 2c (edit form) (done together with 2e, approved by the user 2026-12-14) |
| 2e | Keywords across all models: rename, merge | KEY-06, KEY-07 | - (done together with 2d, approved by the user 2026-12-14) |
| 2f | Files: add files, open a file with its default application, show model or file in the file manager | FIL-05, FIL-09, FIL-10, OTH-02, OTH-03, DET-11 | 2b (done, approved by the user 2026-12-14) |
| 2f+ | Appearance: light, dark, follow system (requested 2026-12-14, scheduled as early as possible: directly after 2f, before 2g) | SPEC-032 APP-01 to APP-07 | - (done, approved by the user 2026-12-14) |
| 2f++ | One file list on the details page: one table with group rows, "Add files" and "Show folder" in its header line (decided 2026-12-14) | SPEC-006 DET-04, DET-11, DET-16; SPEC-018 OTH-01 | 2b, 2f (done, approved by the user 2026-12-14) |
| 2g | Part names: assign, show and group, uniqueness, orphaned part names, rule-0 indicator | PRT-01, PRT-03 to PRT-05, PRT-08, PRT-09, PRT-11 | 2b (done, approved by the user 2026-12-14; D-1 to D-5 confirmed 2026-12-14; single-part models PRT-11 and D-6 added) |
| 2h | Change category and subcategory: move the model directory, safe move, delete directories left empty | CAT-04, DET-14 (edit), LIB-15, LIB-16, LIB-19, CAT-05 | 2b (done, approved by the user 2026-12-14; D-1 to D-5 confirmed) |
| 2i | Rename a model: new title renames directory and files (rules 0 to 2), preview with CAD warning, part names kept or created | DET-05 (title), DET-05a, LIB-14, LIB-14a, LIB-16, LIB-19, PRT-02, PRT-07, PRT-10 | 2c, 2g (done, approved by the user 2026-12-15; D-1 to D-6 confirmed) |
| 2j | Rename a category or subcategory (from the overview's category navigation) | CAT-06, LIB-16, LIB-19 | - (done, approved by the user 2026-12-15; D-6 to D-9 confirmed) |

Shared code: LIB-16 (safe rename/move) and LIB-19 (delete empty directories)
are built by whichever of 2h, 2i, 2j comes first and reused by the others.

The earlier step 5 (slicer handover, SPEC-010) was removed on 2026-12-14: the user withdrew SPEC-010, because "Open" on a printable file already opens the slicer. Step 5 now holds groups (2026-12-15).

Deferred: SPEC-013, 016, 019 to 026, 029, 030.

To be refined and scheduled (requested by the user 2026-12-14):

- SPEC-031 Own creations: scheduled as step 7, after step 6 (user, 2026-12-15); to be refined before it starts.
