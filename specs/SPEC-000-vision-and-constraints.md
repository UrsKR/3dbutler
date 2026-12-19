# SPEC-000: Vision, scope, constraints, glossary

- Status: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md).
  Revised 2026-12-14: NFR-11 (grammatically correct texts) added at the user's request and approved.
- Related: all specs

## Vision

3D Butler is a personal, locally run library manager for 3D printing models.
It replaces "a folder full of downloads" with a browsable, searchable collection
where every model has metadata, a preview and a one-click way to open its files, e.g. in the slicer.

## Users

A single user on their own computer. No multi-user operation, no accounts,
no remote access. (See Q-001.)

## Scope of the first version

1. Overview of all known models (SPEC-005)
2. Details page per model (SPEC-006)
3. Optional source links per model; license and creator entered by hand (the fetch of SPEC-008 was withdrawn 2026-12-17; original title dropped 2026-12-15, Q-104)
4. Keywords per model (SPEC-007)
5. Local storage in a configurable parent directory with a defined structure,
   one directory per model (SPEC-001); grouping deferred (SPEC-014)
6. Several files of different types per model: FreeCAD (`.FCStd`) as CAD source,
   3MF and STL as printable files (SPEC-003)
7. ~~Configurable slicer, handover of a model to the slicer (SPEC-010)~~ Withdrawn 2026-12-14: printable files are opened with their default program, which is the slicer (SPEC-006 DET-11)
8. Model preview for STL and 3MF (SPEC-009); FreeCAD preview deferred (SPEC-012)

## Non-functional requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-01 | The system shall run entirely on the local machine and provide all functions without internet access (the metadata fetch of SPEC-008, the only exception, was withdrawn 2026-12-17). | Must |
| NFR-02 | The system shall not load any resources (scripts, fonts, styles) from the internet; all assets are bundled. | Must |
| NFR-03 | The system shall not send any telemetry or usage data. | Must |
| NFR-04 | The system shall run on macOS, Windows and Linux from the first version (Q-002, confirmed). Platform-specific behaviour (default paths, launching programs, file manager) is encapsulated. | Must |
| NFR-05 | The model files and their metadata in the library directory shall remain usable without 3D Butler (plain directories and files, human-readable metadata). | Should |
| NFR-06 | The system shall never delete or overwrite model files without an explicit user confirmation. | Must |
| NFR-07 | When accessible via a local web server, the system shall bind to the loopback interface (127.0.0.1) only by default. | Must |
| NFR-08 | The overview shall remain responsive for a library of at least 1,000 models (current collection: about 100 models, several hundred files, a few GB; Q-003). | Should |
| NFR-09 | The system shall handle single model files of at least 250 MB (current largest: about 200 MB) and models with at least 100 files (current maximum: 60). | Must |
| NFR-10 | The system shall handle file and directory names with spaces, umlauts and special characters (`&`, `+`, `'`) correctly on all platforms. | Must |
| NFR-11 | All texts shown to the user (pages, messages, command line output) shall be grammatically correct English. In particular, a number followed by a noun uses the singular for exactly 1 and the plural otherwise ("1 byte", "0 bytes", "2 models"). | Must |
| NFR-12 | After 3D Butler is updated or restarted with changed pages, the browser shall show the current look and behaviour without a manual reload: style sheets and scripts are requested under addresses that change with their content (user report 2026-12-15: an old style sheet was still in use). | Must |
| NFR-13 | Paths inside the library or inside a folder (e.g. `Home/Shelf/Variant`) shall be shown with `/` on all platforms. Full paths (e.g. "Now in:" on the move page) are shown in the platform's own form. (User, 2026-12-17; found by the Windows tests, SPEC-028.) | Must |

## Glossary

| Term | Meaning |
|------|---------|
| Library | The configurable parent directory that holds all models managed by 3D Butler. |
| Model | One printable thing (e.g. "cable clip") with its metadata and files. |
| Model directory | Directory that holds all files of one model plus its sidecar file. |
| Category | First directory level below the library root (e.g. `Home`); classifies a model (SPEC-017). |
| Subcategory | Second directory level, belongs to a category (e.g. `Home / Kitchen`). |
| Other file | File in a model directory that is neither CAD nor printable (SPEC-018). |
| Group | A set of related models stored together (e.g. parts of one project). Deferred, see SPEC-014. |
| Model file | A file belonging to a model, either a CAD file or a printable file. |
| CAD file | Editable design source. Currently FreeCAD `.FCStd`. |
| Printable file | Mesh/print file that a slicer can open. Currently `.3mf` and `.stl`. Called "compiled file" in the original request. |
| Foundry | A website that publishes models, e.g. printables.com, makerworld.com. |
| Source link | URL of the model's page on a foundry. |
| Slicer | External program that turns printable files into printer instructions (e.g. PrusaSlicer, Bambu Studio, OrcaSlicer). |
| Sidecar file | Metadata file stored next to the model files inside the model directory. |

## Out of scope (first version)

- Slicing, printer control, print queue management
- Import from foundry sites (SPEC-013, deferred)
- Groups (SPEC-014, deferred)
- FreeCAD preview (SPEC-012, deferred)
- Editing CAD files
- Synchronisation between several computers
- Multi-user operation

## Open questions

- Q-001: answered: yes, single user on a single machine.
- Q-002: answered: macOS, Windows and Linux from the start.
- Q-003: answered by inspection of the existing collection, see NFR-08, NFR-09.
