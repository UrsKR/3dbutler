# Roadmap

Each build step: specs approved -> tests written -> production code until all
tests pass -> user review. Claude asks before starting each step.
Order approved by the user on 2026-12-13.

| Step | Content | Specs / requirements | Status |
|------|---------|----------------------|--------|
| 1 | Walking skeleton: `3dbutler` command, settings and first start, reading existing models from their sidecars (index), categories derived from location, import dialog, overview with category navigation, keyword filter and text search | SPEC-015, SPEC-011, SPEC-001 (without rename/move), SPEC-002 (record format), SPEC-003 (classification), SPEC-017 (read-only part), SPEC-004 ADD-06, ADD-10 to ADD-13, SPEC-005 | Implemented, all tests pass; awaiting user review |
| 1b | Overview additions: grid/list toggle, file type filter, "Without category" / "Without subcategory"; path picker for library and slicer (ADR-0002) | SPEC-005 OVR-07, OVR-08, OVR-14; SPEC-011 SET-09 to SET-14 | Implemented, all tests pass; awaiting user review |
| 1c | Creating a missing library directory: on save in the settings, via "Create it" when missing at start, "New folder" in the picker; `--library` refuses missing paths | SPEC-011 SET-07, SET-15 to SET-19; SPEC-015 RUN-07; SPEC-001 LIB-11 | Done, reviewed and approved by the user (2026-12-14) |
| 1d | Import folder: copy a single model folder from anywhere on the disk into the library, title and categories proposed from its path | SPEC-004 ADD-40 to ADD-47 | Done, reviewed and approved by the user (2026-12-14) |
| 2 | (Gate: ask P-01 to P-06 in specs/open-questions.md first) Details page and editing: metadata, keywords, part names, rename with file renaming, change category (move), delete empty directories, other files | SPEC-006, SPEC-002, SPEC-007, SPEC-027, SPEC-018, SPEC-001 LIB-14 to LIB-19, SPEC-017 CAT-04 to CAT-06 | |
| 3 | Preview: STL and 3MF 3D view, thumbnails | SPEC-009 | |
| 4 | Discovery of new models in the library and bulk import | SPEC-004 ADD-01 to ADD-07, ADD-20 to ADD-26 | |
| 5 | Slicer handover (Creality Print) | SPEC-010 | |
| 6 | External systems: technical spike on foundries (Q-019), source links and metadata fetch, license summary; tests on Windows and Linux | SPEC-008, SPEC-028 | |

Deferred: SPEC-012, 013, 014, 016, 019 to 026.
