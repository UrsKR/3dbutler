# Roadmap (proposed, awaiting approval)

Each build step: specs approved -> tests written -> production code until all
tests pass -> user review. Claude asks before starting each step.

| Step | Content | Specs / requirements |
|------|---------|----------------------|
| 1 | Walking skeleton: `3dbutler` command, settings and first start, library scan and index, categories derived from location, discovery report and adopting candidates (incl. link files), overview with category navigation and text search | SPEC-015, SPEC-011, SPEC-001 (without rename/move), SPEC-017 (read-only part), SPEC-004 ADD-01 to ADD-07, SPEC-005, SPEC-018 (listing) |
| 2 | Details page and editing: metadata, keywords, part names, rename with file renaming, change category (move), delete empty directories | SPEC-006, SPEC-002, SPEC-007, SPEC-027, SPEC-001 LIB-14 to LIB-19, SPEC-017 CAT-04 to CAT-06 |
| 3 | Preview: STL and 3MF 3D view, thumbnails | SPEC-009 |
| 4 | Import dialog and bulk import | SPEC-004 ADD-10 to ADD-26 |
| 5 | Slicer handover (Creality Print) | SPEC-010 |
| 6 | Technical spike on foundries (Q-019), then source links and metadata fetch, license summary | SPEC-008 |

Deferred: SPEC-012, 013, 014, 016, 019 to 026.
