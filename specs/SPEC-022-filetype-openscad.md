# SPEC-022: OpenSCAD source files

- Status: Implemented in version 0.9.1 (sub-step 9b), built 2026-12-19 (OPE-01 to OPE-04, AC-1 to AC-5
  covered by `tests/test_step_9b.py`); reviewed and approved by the user 2026-12-19. Approved by the user 2026-12-19. Earlier: Deferred (decision
  2026-12-13, Q-036: one spec per file type, later)
- Owner: (user)
- Related: SPEC-003 (FIL-02, FIL-08, FIL-10, FIL-11), SPEC-009 (PRV-03), SPEC-005 (OVR-08),
  SPEC-041 (FIX-01), SPEC-018 (other files)

## Purpose

Support for `.scad` files, the parametric source files of OpenSCAD. Until this spec is implemented,
they are listed as other files (SPEC-018).

## Facts (checked against the user's collection, read-only, 2026-12-19)

- 3 SCAD files, plain text, 317 bytes to about 5 KB:
  - `Gridfinity/Glitter Tattoo Box/Box.scad`, in a model folder that also has STL and 3MF files;
  - `Printing/Samples/FilamentSamples.scad`, in a category folder that holds the model folders `Box`
    and `Sample Cards`;
  - `GRIPS - STL for other slicers.scad`, loose in the library root.
- Opening a file uses the system's default application (FIL-10); `.scad` is not a program file in the
  sense of FIL-11. Whether OpenSCAD registers itself for `.scad` on each system: to verify in the
  manual check.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OPE-01 | Classify `.scad` (case ignored) as CAD file (FIL-02, registry of FIL-08), with the format name "OpenSCAD source" and the short name "SCAD". Consequences that follow from existing requirements: a folder with a SCAD file is a model candidate (LIB-02, ADD-01); loose SCAD files count as model files for the problems list and "Create model folder(s)" (ADD-07, FIX-01); renaming treats SCAD as a CAD file, with the warning of LIB-14a. | Must |
| OPE-02 | "Open" opens the file in the system's default application, as for every CAD file (FIL-10); no OpenSCAD-specific launching. | Must |
| OPE-03 | No preview of SCAD files: a model with only SCAD files shows the placeholder (PRV-03); the source text is not shown (Q-196). | Must |
| OPE-05 | Render SCAD files with a locally installed OpenSCAD (command line export, cached outside the library, time limit, errors shown). | Deferred (Q-196) |
| OPE-04 | Add the type to the overview's file type filter (OVR-08). | Must |

## Acceptance criteria

- **AC-1** (OPE-01): Given a folder holding only `box.scad`, when the library is rescanned, then the
  folder is adopted as a model and `box.scad` is listed as CAD file.
- **AC-2** (OPE-02): Given that model, when the user selects "Open" on `box.scad`, then the system is
  asked to open the file with its default application.
- **AC-3** (OPE-03): Given that model, when the overview opens, then its card shows the placeholder.
- **AC-4** (OPE-04): Given models with and without SCAD files, when the user filters by "SCAD", then
  only the models with a SCAD file are shown.
- **AC-5** (OPE-01, LIB-14a): Given a model with `box.scad`, when its title is changed, then the rename
  preview warns that CAD files are affected.

## Considerations

- **Effect on the user's collection:** `GRIPS - STL for other slicers.scad` in the root is then reported
  as a loose model file with "Create model folder(s)"; `Printing/Samples` is then reported as
  "Model folder inside another model folder, or containing one" (LIB-13), also with "Create model
  folder(s)" (Q-190). Nothing changes without the user's action.
- **Renaming:** a SCAD file may `include` or `use` other files by name; LIB-14a already warns for CAD
  files. 3D Butler does not rewrite references inside files.
- **Preview options (Q-196):**
  - A. Placeholder only (simplest; a SCAD file needs OpenSCAD to become geometry).
  - B. Show the source text on the details page in place of the 3D view, read-only.
  - C. Render with a locally installed OpenSCAD (command line export to STL, cached outside the
    library). Needs the program's location per system, a time limit and error handling; proposal:
    a separate Deferred requirement (OPE-05), not part of step 9.
  - Decided (Q-196): A now; C is OPE-05, deferred; B not wanted.

## Out of scope

- Editing SCAD files or their parameters (customizer) in 3D Butler.
- Rendering with OpenSCAD (OPE-05, deferred).

## Open questions

- Q-196: answered: placeholder only; rendering deferred as OPE-05 (user, 2026-12-19).
- Q-199: answered: 9b, together with SPEC-023 (user, 2026-12-19).
