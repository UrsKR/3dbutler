# SPEC-029: Removing files and models via the system trash

- Status: Deferred (2026-12-14, Q-080)
- Related: SPEC-002 (MOD-08), SPEC-003 (FIL-06, FIL-09), SPEC-018 (OTH-03)

## Purpose

Remove single files or whole models from within 3DButler, moving them to the
system trash so that nothing is lost by mistake (NFR-06).

## Why deferred

Python's standard library cannot move files to the trash on macOS, Windows and
Linux. A small third-party package (candidate: Send2Trash; license, maintenance
and offline use to verify) or own platform code would be needed. Until then the
user removes files in the system file manager ("Show in file manager", FIL-09)
and rescans.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| TRS-01 | The system shall allow removing a file from a model; the file is moved to the system trash after confirmation (formerly FIL-06). | Deferred |
| TRS-02 | The system shall allow deleting a model; the user chooses whether the files are moved to the system trash or only the metadata (sidecar) is removed (formerly MOD-08). | Deferred |
| TRS-03 | A directory that becomes empty through TRS-01 or TRS-02 is deleted (LIB-19). | Deferred |

## Open questions

- To verify before this spec is taken up: a trash package for all three platforms, or own platform code.
