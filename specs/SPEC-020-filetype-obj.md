# SPEC-020: OBJ (Wavefront) mesh files

- Status: Deferred (decision 2026-12-13, Q-036: one spec per file type, later)
- Related: SPEC-003, SPEC-018

## Purpose

Support for `.obj` files. Printable mesh format. 3 files in the collection; `Home/Aquarium/Moss Shelf` contains only OBJ files and is therefore not discovered as a model until this spec is implemented.

Until this spec is implemented, these files are listed as other files (SPEC-018).

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| OBJ-01 | Classify `.obj` as printable file. | Deferred |
| OBJ-02 | 3D preview (three.js provides an OBJ loader; to verify). | Deferred |
| OBJ-03 | ~~Slicer handover (to verify that Creality Print opens OBJ).~~ | Withdrawn 2026-12-14 with SPEC-010 |
| OBJ-04 | Add the type to the overview's file type filter (OVR-08). | Deferred |
