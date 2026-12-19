# SPEC-020: OBJ (Wavefront) mesh files

- Status: Implemented in version 0.9.0 (sub-step 9a), built 2026-12-19 (OBJ-01, OBJ-02, OBJ-04 to OBJ-06,
  AC-1 to AC-6 covered by `tests/test_step_9a.py` and `tests/ui/test_ui_9a.py`); reviewed and approved
  by the user 2026-12-19. Approved by the user 2026-12-19 (Q-194 to Q-199 answered 2026-12-19). Earlier: Deferred
  (decision 2026-12-13, Q-036: one spec per file type, later)
- Owner: (user)
- Related: SPEC-003 (FIL-02, FIL-08, FIL-10), SPEC-009 (PRV-01 to PRV-13), SPEC-005 (OVR-08),
  SPEC-004 (ADD-01, D-10), SPEC-041 (FIX-01), SPEC-018 (other files), ADR-0001

## Purpose

Support for `.obj` files, a printable mesh format. Until this spec is implemented, OBJ files are listed
as other files (SPEC-018), so a folder holding only OBJ files is not discovered as a model.

## Facts (checked against the user's collection, read-only, 2026-12-19)

- A few OBJ files, all in one model folder that holds nothing else (a few hundred KB each, text). Details: `local/collection-notes.md` (git-ignored, not in the repository).
- None of them references a material file (`mtllib`); the collection holds no `.mtl` files.
- Their coordinates do not start at the origin (e.g. x from 214 to 274); the sizes (60 x 30 x 6 and
  56 x 26 x 0.4) are plausible millimetres. The OBJ format itself declares no unit.
- The bundled three.js files are identical to the npm package `three` 0.187.0 (r187), checked
  2026-12-19. That package contains `examples/jsm/loaders/OBJLoader.js`, which imports only from
  `three`; it is bundled from there (OBJ-06).

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| OBJ-01 | Classify `.obj` (case ignored) as printable file (FIL-02, registry of FIL-08), with the format name "Wavefront OBJ" and the short name "OBJ". Consequences that follow from existing requirements: a folder with an OBJ file is a model candidate (LIB-02, ADD-01); loose OBJ files count as model files for the problems list and "Create model folder(s)" (ADD-07, FIX-01); renaming treats OBJ as a printable file (LIB-14). | Must |
| OBJ-02 | Show OBJ files in the 3D view like STL files (PRV-01, PRV-06, PRV-07, PRV-11): the preview icon in the file list, dimensions, the loading indicator and the 300 MB limit. The numbers count as millimetres and Z is up, as for STL, with no conversion (Q-194); materials and colours are ignored (as PRV-09). | Must |
| OBJ-03 | ~~Slicer handover (to verify that Creality Print opens OBJ).~~ | Withdrawn 2026-12-14 with SPEC-010 |
| OBJ-04 | Add the type to the overview's file type filter (OVR-08). | Must |
| OBJ-05 | Thumbnail source order (PRV-05, GRP-14): the chosen preview file, otherwise the first 3MF, otherwise the first STL, otherwise the first OBJ (alphabetical order), otherwise the placeholder; existing thumbnails do not change (Q-195). | Must |
| OBJ-06 | ADR-0001 records the OBJ loader beside the STL and 3MF loaders; it is bundled locally like them (no CDN). | Must |

## Acceptance criteria

- **AC-1** (OBJ-01): Given a folder holding only `shelf.obj`, when the library is rescanned, then the
  folder is adopted as a model and `shelf.obj` is listed as printable file.
- **AC-2** (OBJ-02): Given an OBJ file of a 20 mm cube, when previewed, then a cube is shown and the
  dimensions show 20 x 20 x 20 mm.
- **AC-3** (OBJ-02): Given an OBJ file that references a missing `.mtl` file, when previewed, then the
  geometry is shown and nothing fails.
- **AC-4** (OBJ-04): Given models with and without OBJ files, when the user filters by "OBJ", then only
  the models with an OBJ file are shown, and the filter shows their number.
- **AC-5** (OBJ-05): Given a model with `a.obj` and `b.stl` and no chosen preview file, then the
  thumbnail is made from `b.stl`; with `a.obj` alone, from `a.obj`.
- **AC-6** (OBJ-01): Given `Shelf.obj` loose in the library root, then the problems list offers
  "Create model folder(s)" for it.

## Considerations

- **Effect on the user's collection:** at the first rescan after the update, the folder with only OBJ files
  becomes a model and is adopted with the keyword "auto-adopted" (D-10).
- **Units and orientation (Q-194, decided):** OBJ has no unit; millimetres and Z up, like STL.
- **Material files:** a `.mtl` file stays an "other" file (SPEC-018). With FIX-01 it moves along with an
  OBJ of the same name; an `.mtl` of a different name stays behind (acceptable; it is not needed for
  the preview).
- **Thumbnail order (Q-195, decided):** 3MF, then STL, then OBJ.
- **Texts adjusted with this spec (2026-12-19):** OVR-08, SPEC-041 FIX-01 and GRP-11 refer to the CAD
  and printable types of FIL-02; PRV-05, DET-03 and GRP-14 name OBJ after STL. Texts in the
  application that list the types (hints, messages, tooltips) are built from the registry, so later
  types appear there without further changes.

## Out of scope

- Colours, materials and textures from `.mtl` files.
- Converting OBJ into other formats.

## Open questions

- Q-194: answered: millimetres, Z up (user, 2026-12-19).
- Q-195: answered: 3MF, STL, then OBJ (user, 2026-12-19).
- Q-199: answered: 9a OBJ; 9b OpenSCAD and Fusion; one version per sub-step (user, 2026-12-19).
