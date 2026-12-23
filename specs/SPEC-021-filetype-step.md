# SPEC-021: STEP CAD files

- Status: Implemented (step 14a, 2026-12-23, version 1.1.0; checked and approved by the user). Approved by the user 2026-12-23. Earlier: Deferred (decision 2026-12-13, Q-036: one
  spec per file type, later)
- Owner: (user)
- Related: SPEC-003 (FIL-02, FIL-08, FIL-10, FIL-11), SPEC-009 (PRV-03), SPEC-005 (OVR-08), SPEC-041 (FIX-01),
  SPEC-018 (other files), SPEC-022 (OpenSCAD, the same pattern)

## Purpose

Support for `.step` and `.stp` files, the exchange format between CAD programs (ISO 10303-21). Until this
spec is implemented, they are listed as other files (SPEC-018).

## Facts (checked against the user's collection, read-only, 2026-12-23)

- A STEP file is plain text starting with `ISO-10303-21;`; the one in the collection uses the schema AP214
  (`AUTOMOTIVE_DESIGN`) and sits in a model folder that also has a 3MF file (details:
  `local/collection-notes.md`, git-ignored).
- A STEP file holds exact CAD geometry (surfaces), not triangles; showing it in 3D needs a CAD kernel that
  turns it into a mesh. A candidate is occt-import-js, a WebAssembly build of OpenCascade for the browser
  (to verify: size, licence, whether it runs offline from the bundled files).

## Decisions

- Q-271: one type "STEP" for `.step` and `.stp`, one filter entry (user, 2026-12-23).
- Q-272: no 3D preview for now; STE-05 stays deferred (user, 2026-12-23).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| STE-01 | Classify `.step` and `.stp` (case ignored) as CAD file (FIL-02, registry of FIL-08), with the format name "STEP CAD exchange" and the short name "STEP", one filter entry for both extensions (Q-271). Consequences that follow from existing requirements: a folder with a STEP file is a model candidate (LIB-02, ADD-01); loose STEP files count as model files for the problems list and "Create model folder(s)" (ADD-07, FIX-01); renaming treats STEP as a CAD file, with the warning of LIB-14a. | Must |
| STE-02 | "Open" opens the file in the system's default application, as for every CAD file (FIL-10). | Must |
| STE-03 | No preview: a model with only STEP files shows the placeholder (PRV-03). | Must |
| STE-04 | Add the type to the overview's file type filter (OVR-08). | Must |
| STE-05 | 3D preview of STEP files with a bundled CAD kernel, e.g. occt-import-js (to verify) (Q-272). | Deferred |

## Acceptance criteria

- **AC-1** (STE-01): Given a folder holding only `bracket.step`, when the library is rescanned, then the
  folder is adopted as a model and `bracket.step` is listed as CAD file; the same for `bracket.STP`.
- **AC-2** (STE-02): Given that model, when the user selects "Open" on `bracket.step`, then the system is
  asked to open it with its default application.
- **AC-3** (STE-03): Given that model, when the overview opens, then its card shows the placeholder.
- **AC-4** (STE-04): Given models with and without STEP files, when the user filters by "STEP", then only
  the models with a STEP file are shown.

## Out of scope

- Converting STEP to STL or 3MF.

## Open questions

- Q-271, Q-272: answered (Decisions above).
