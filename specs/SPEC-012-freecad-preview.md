# SPEC-012: FreeCAD (FCStd) preview

- Status: Deferred (decision 2026-12-13: simplicity first, previews limited to STL and 3MF for now)
- Related: SPEC-003, SPEC-009

## Purpose

Show a preview for FreeCAD `.FCStd` files, which are currently shown with a
placeholder only (PRV-03).

## Possible approaches (to evaluate when this spec is resumed)

1. Show the image FreeCAD can embed in the `.FCStd` file when saving
   (depends on a FreeCAD preference; to verify against real files).
2. Call a locally installed FreeCAD in headless mode to export a mesh, then
   render it like an STL.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| FCP-01 | The system shall show the embedded thumbnail of an `.FCStd` file, if present. | Deferred |
| FCP-02 | The system shall use the FCStd thumbnail as overview thumbnail for models without printable files. | Deferred |
| FCP-03 | The system shall optionally render the FCStd geometry in 3D via a locally installed FreeCAD. | Deferred |

## Open questions

- (Former Q-016) Which approach is sufficient?
