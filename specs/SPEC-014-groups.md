# SPEC-014: Groups of models

- Status: Deferred (decision 2026-12-13: start with single models only)
- Related: SPEC-001, SPEC-004, SPEC-005, SPEC-006, SPEC-007

## Purpose

Some models belong together (parts of one project, a set of variants) and are
better stored and shown as a group.

## Options (from the original SPEC-001 draft, former Q-004)

- **A:** A group directory contains one sub-directory per model, plus a group
  metadata file (`3dbutler-group.json`).
  ```
  <root>/desk-organizer/
    3dbutler-group.json
    pen-holder/   3dbutler.json, pen-holder.stl
    drawer/       3dbutler.json, drawer.3mf
  ```
- **B:** One directory holds the files of several models; the sidecar assigns
  files to models.
- Open: may groups be nested?

## Requirements (draft, moved from other specs)

| ID | Requirement | Priority | Origin |
|----|-------------|----------|--------|
| GRP-01 | Support groups of related models. | Deferred | LIB-03 |
| GRP-02 | Move models into, out of and between groups. | Deferred | LIB-08 |
| GRP-03 | Choose group when creating a model. | Deferred | ADD-06 (old) |
| GRP-04 | Show group membership on overview cards; filter by group. | Deferred | OVR-02, OVR-08 |
| GRP-05 | Show other models of the same group on the details page. | Deferred | DET-12 |
| GRP-06 | Keywords on groups. | Deferred | KEY-08 |
| GRP-07 | Overview: one card per group or flat list with group label. | Deferred | Q-014 |

## Note

Until this spec is resumed, a model may still lie at any depth below the
library root (LIB-02), so an existing collection organised in sub-directories
remains usable; the intermediate directories simply have no meaning for
3DButler yet.
