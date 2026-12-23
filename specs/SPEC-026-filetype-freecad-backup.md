# SPEC-026: FreeCAD backup files

- Status: Withdrawn (user, 2026-12-23). Earlier: Deferred (decision 2026-12-13, Q-036: one spec per file type, later)
- Related: SPEC-003, SPEC-018

## Purpose

Support for `.FCBak` files, the backup copies FreeCAD writes next to a document (named
`<document name>.<date and time>.FCBak`). Withdrawn: they stay listed as other files (SPEC-018).

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| FRE-01 | Hide backup files from the file list by default, with an option to show them. | Withdrawn |
| FRE-02 | Offer to delete old backups. | Withdrawn |
