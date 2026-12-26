# SPEC-001: Library storage and directory structure

- Status: Implemented (2026-12-15; change for Q-131 to LIB-14 approved by the user 2026-12-16, built in step 5e and approved by the user 2026-12-16 (version 0.5.1); deferred and withdrawn requirements excluded). Earlier: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md)
- Related: SPEC-002, SPEC-003, SPEC-004, SPEC-011, SPEC-017 (categories), SPEC-014 (groups, deferred)

## Purpose

All models live as plain files in one configurable parent directory, in a
predictable structure, so that the collection stays usable and backupable
independently of 3D Butler. The user already keeps a collection in this kind
of structure on purpose (Q-007); 3D Butler must fit into it, not replace it.

## User story

As a maker, I want all my models stored in one directory tree that I choose
and organise into folders, with one directory per model, and I want to rename
and reorganise them from 3D Butler, so that the structure on disk always
matches what I see.

## Observed structure of the existing collection (2026-12-13, read-only check)

- About 100 model directories, several hundred files, a few GB in total.
- Folders up to 4 levels deep. Upper levels are folders for sorting
  (e.g. `Home/Kitchen/`); the lowest level holds the model files.
- Directory names in natural language: capitals, spaces, umlauts, `&`, `+`,
  in one case a trailing space.
- A few directories contain model files **and** sub-directories with model files
  (e.g. a shelf with variant sub-directories). See Q-033.
- Details: `local/collection-notes.md` (git-ignored, not in the repository).

## Structure (first version: single models only)

```
<library root>/
  Home/                            <- category (SPEC-017)
    Kitchen/                       <- subcategory
      Lid rack/                  <- model directory
        3dbutler.json              <- sidecar metadata (SPEC-002)
        lid-rack.stl
        lid-rack.3mf
  Node Panel/                     <- model without category (allowed? Q-043)
    3dbutler.json
    case.stl
```

Terms:
- **Model directory:** contains a sidecar file. All files of the model lie
  directly in it; there are no sub-directories per file type (user decision, Q-024).
- **Category / subcategory:** the first and second directory level above a
  model directory. They classify the model and are the main navigation
  (SPEC-017). No deeper levels.

Groups are deferred to SPEC-014.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| LIB-01 | The system shall store all models below one library root directory configured in the settings (SPEC-011). | Must |
| LIB-02 | The system shall store each model in its own model directory, located at `<root>/<category>/<subcategory>/`, `<root>/<category>/` or (subject to Q-043) directly in `<root>/` (SPEC-017). | Must |
| LIB-03 | Groups of models. | Moved to SPEC-014 (implemented) |
| LIB-04 | The system shall store a model's metadata in a visible, human-readable sidecar file `3dbutler.json` inside the model directory (Q-028). The sidecar is the source of truth. A directory is a model directory if and only if it contains a sidecar file. | Must |
| LIB-05 | The system shall name a model directory after the model's title. Naming rule (Q-032, confirmed): the title as typed; only characters invalid on macOS, Windows or Linux (`/ \ : * ? " < > |` and control characters) are replaced by `-`; leading/trailing spaces and dots are removed; names reserved on Windows (e.g. `CON`, `NUL`) get a trailing `_`. Collisions in the same folder are resolved by appending ` (2)`, ` (3)`, ... | Must |
| LIB-06 | The system shall be able to (re)build its index by scanning the library root for sidecar files, so that the library can be moved or restored from backup. | Must |
| LIB-07 | Directories with model files but without a sidecar are found by the on-demand discovery (ADD-01). | Must |
| LIB-08 | Moving models between groups. | Moved to SPEC-035 (implemented) |
| LIB-09 | The system shall keep caches (thumbnails, index database, ignore list) outside the library root, in the application's data directory, so that the library contains only user data. | Must |
| LIB-10 | The system shall tolerate changes made to the library outside 3D Butler (files added, renamed, deleted, directories moved) and reflect them after a rescan, without data loss. The model's UUID in the sidecar keeps its identity across such moves. | Must |
| LIB-11 | When the library root is not reachable (e.g. external drive unplugged), the system shall show a clear message and not modify any data. Creating a missing library directory happens only when the user saves it in the settings (SET-15), never automatically at start (Q-068). | Must |
| LIB-12 | Apart from the sidecar file, the system shall not add, rename or move anything in the library unless the user triggers it explicitly. | Must |
| LIB-13 | A model directory shall not contain another model directory. Nested candidates or models found on disk are reported as conflicts for the user to resolve (Q-033, option B); a rescan does not adopt or change them (SPEC-004 ADD-02, ADD-07). A folder without a record inside a model is no candidate; its files belong to the model (SPEC-059 SUB-01). Nested folders are asked about (SPEC-050 CLN-01). | Must |
| LIB-14 | When the title of a model is changed, the system shall rename its model directory accordingly (LIB-05) and rename the model's files, because file names matter in CAD and slicer (decision Q-006, Q-040). All files of the model are renamed, including other files (Q-049); hidden files and the sidecar are not. Rules, applied per file (Q-042, Q-051, Q-053, Q-055, Q-096): **CAD and printable files of a single-part model (SPEC-027 PRT-11):** renamed by rules 1 and 2 below, rule 0 does not apply and no part names are created. **CAD and printable files of other models:** (0) if every CAD and printable file of the model has a part name (SPEC-027), the file is renamed to `<title> - <part name>.<extension>`; (1) otherwise, if it is the only file of its type (extension, case-insensitive), it is renamed to `<title>.<extension>`, and its old name (without extension) becomes its part name if it has none and the old name differs from the old title; (2) otherwise, if its name starts with the old title, that part is replaced by the new title; otherwise it keeps its name. **Other files:** the part name is the file's part name or, if it has none, its old name without extension, minus a leading old title and separators (` `, `-`, `_`); this is stored as part name. The file is renamed to `<title> - <part name>.<extension>`, or `<title>.<extension>` if the part name is empty. Exception for a single-part model (Q-131): if the file is the only other file of its extension (case-insensitive) and that part name has more than one word (it contains a space, `-`, `_` or `.`), the file is renamed to `<title>.<extension>` and has no part name afterwards (a stored one is dropped); single-word names such as `README` keep the rule above. **For all files:** extensions keep their original spelling; file names follow the naming rule of LIB-05 (invalid characters replaced, e.g. `\|` in `.webloc` names). | Must |
| LIB-14a | Before renaming, the system shall show a preview of all old and new file names and warn when CAD files are affected, since CAD documents may reference other files by name (Q-047). | Must |
| LIB-15 | The system shall move a model directory when its category or subcategory is changed (CAT-04), creating the target directories as needed. | Must |
| LIB-19 | The system shall delete directories below the library root that become empty through a rename, move or delete performed by 3D Butler (Q-040). Directories that were already empty are only reported (ADD-07). | Must |
| LIB-16 | Renaming and moving shall be safe: if the target already exists, nothing is changed and the user is told why; if the operation fails midway (e.g. a file is locked by the slicer), the original state is kept or restored and the user is informed. | Must |
| LIB-17 | The system shall show each model's category and subcategory (e.g. `Home / Kitchen`). | Must |
| LIB-18 | The system shall ignore hidden files and directories (names starting with `.`, e.g. `.DS_Store`) and operating system metadata files everywhere. | Must |

## Acceptance criteria

- **AC-1** (LIB-01, LIB-02, LIB-04): Given a configured library root, when a new model "Cable Clip" is created in category `Home`, then the directory `<root>/Home/Cable Clip/` exists and contains `3dbutler.json` (naming subject to Q-032).
- **AC-2** (LIB-05): Given `<root>/Home/Cable Clip/` already exists, when another model "Cable Clip" is created in `Home`, then its directory is named `Cable Clip (2)`.
- **AC-3** (LIB-05): Given the title `Box: 10/15`, when the directory is created, then its name contains no `:` or `/`.
- **AC-4** (LIB-06): Given a library copied to a new location, when the library root is changed to that location and a rescan is triggered, then all models appear with their metadata.
- **AC-5** (LIB-02, LIB-17): Given `<root>/Home/Kitchen/Lid rack/3dbutler.json`, when the library is scanned, then "Lid rack" is a model with category "Home" and subcategory "Kitchen".
- **AC-6** (LIB-14): Given model "Lid rack", when its title is changed to "Pot Lid Rack", then the directory is `<root>/Home/Kitchen/Pot Lid Rack/`, all files are inside (renamed per Q-042), and the details page still works under the same address.
- **AC-7** (LIB-15, LIB-19): Given model "Lid rack" is the only model in `Home/Kitchen`, when its subcategory is changed to the new "Storage", then `<root>/Home/Storage/Lid rack/` exists with all files and `<root>/Home/Kitchen/` no longer exists.
- **AC-13** (LIB-14): Given model "Pen Tray" with `Tray.3mf`, `Pen Tray - left.stl`, `Pen Tray - right.stl`, `bracket.stl`, when the title is changed to "Desk Tray", then the files are `Desk Tray.3mf`, `Desk Tray - left.stl`, `Desk Tray - right.stl`, `bracket.stl`.
- **AC-14** (LIB-14, single-part): Given model "Clip" with `clip_v2.FCStd` and `info.pdf`, when the title is changed to "Cable Clip", then the files are `Cable Clip.FCStd` (no part name, Q-096) and `Cable Clip - info.pdf` (part name "info", Q-097). (Changed 2026-12-14: before PRT-11 the FCStd file got the part name "clip_v2".)
- **AC-19** (LIB-14 rule 1, PRT-10): Given model "Clip" with `clip_v2.FCStd`, `a.stl`, `b.stl`, when the title is changed to "Cable Clip", then `clip_v2.FCStd` becomes `Cable Clip.FCStd` with part name "clip_v2", and `a.stl`, `b.stl` keep their names; given instead `clip.FCStd`, it becomes `Cable Clip.FCStd` without part name (old name equals the old title, case ignored, D-2).
- **AC-20** (LIB-14a, D-1): Given a title change that renames files, when the user saves, then the edit page shows the preview with folder and file names old and new and nothing is changed yet; when the user saves again without changes, the rename is carried out; when the user changes the title or a part name before saving again, a new preview is shown instead.
- **AC-21** (LIB-16, D-5): Given renaming one of the files fails, then all files, the sidecar and the folder are as before and the message names the reason.
- **AC-22** (D-4, D-5): Given model "clip" with `clip.stl`, when the title is changed to "Clip", then folder and file are renamed to `Clip` and `Clip.stl` (change of case only).
- **AC-23** (LIB-14, other files, Q-131): Given single-part model "Gear Set" with `gear.stl`, `gear set for lucky_droid 7 by maker _ Printables.com.webloc`, `README.txt`, `a long name.pdf` and `b long name.pdf`, when the title is changed to "Gear Kit", then the files are `Gear Kit.stl`, `Gear Kit.webloc` (no part name), `Gear Kit - README.txt` (part name "README"), `Gear Kit - a long name.pdf` and `Gear Kit - b long name.pdf` (two PDFs share the extension); the same model with the title unchanged and tidied (SPEC-034) gives the same names with "Gear Set". Given `Gear Set - gear set for lucky_droid 7 by maker _ Printables.com.webloc` with that long part name stored from an earlier rename, then it becomes `Gear Set.webloc` and the part name is dropped.
- **AC-18** (LIB-14, other files): Given model "Pen Tray" with `LICENSE.txt`, `README.txt` and `Pen Tray.pdf`, when the title is changed to "Desk Tray", then the files are `Desk Tray - LICENSE.txt`, `Desk Tray - README.txt` and `Desk Tray.pdf`.
- **AC-16** (LIB-14, rule 0): Given model "Pen Tray" with `a.stl` (part "left"), `b.stl` (part "right"), `c.FCStd` (part "left"), when the title is changed to "Desk Tray", then the files are `Desk Tray - left.stl`, `Desk Tray - right.stl`, `Desk Tray - left.FCStd`.
- **AC-17** (LIB-14, LIB-16): Given two files that would get the same new name (e.g. two STLs with part "left"), when the rename is previewed, then the conflict is shown and the rename cannot be saved until it is resolved.
- **AC-15** (LIB-14a): Given a rename affecting an `.FCStd` file, when the preview is shown, then it contains a warning about possible references in CAD documents.
- **AC-12** (LIB-13): Given `<root>/Home/Shelf/` with `a.stl` and a sub-directory `Variant/` with `b.stl`, when the user rescans the library, then both are reported as a conflict and neither is adopted.
- **AC-8** (LIB-16): Given `<root>/Home/Storage/Lid rack/` already exists, when another "Lid rack" is moved there, then nothing is changed and a message names the conflict.
- **AC-9** (LIB-10): Given a model directory is moved with Finder to another subcategory, when the library is rescanned, then the model appears at the new location with unchanged metadata and keywords.
- **AC-10** (LIB-11): Given the library root does not exist, when the application starts, then it shows an error naming the path and offers to change the setting.
- **AC-11** (LIB-12): Given a library with models, when the application is started, browsed and closed without edits, then no file in the library has changed.

## Decisions for build step 2i (confirmed by the user 2026-12-15)

- **D-1, flow (DET-05a, LIB-14a):** Since step 25b the title is edited in place and the preview is a dialog (SPEC-063 INE-08, AC-5, AC-6); what is previewed and carried out is unchanged. Before: the title is edited on the edit page with the other fields. If saving would change the name of the folder or of any file, the edit page is shown again with a preview: folder name old and new, then every file with old and new name (unchanged ones marked), the CAD warning and any conflicts; the button reads "Rename and save". Without conflicts, a second "Rename and save" button directly below the table saves the same, so that the user need not scroll to the end of the form (user, 2026-12-21; for groups as well). Saving again carries out exactly the previewed rename. If the title, a part name or the files on disk change in between, a new preview is shown instead. A title change that changes no name is saved directly. Leaving the page after a preview asks about unsaved changes (DET-13).
- **D-2, matching the old title (rules 1 and 2, other files):** a file name "starts with the old title" or "equals the old title" ignoring case, with the old title either as typed or after the naming rule of LIB-05 (files named by 3D Butler use the latter).
- **D-3, rule 2 creates no part name:** a file renamed by rule 2 keeps the distinguishing rest of its name (`Pen Tray - left.stl` -> `Desk Tray - left.stl`), so no part name is stored. PRT-10 is carried out by rule 1 and the rule for other files.
- **D-4, conflicts (LIB-16, AC-17):** the rename is refused, with the conflicts shown in the preview, when two files would get the same name (case ignored), when a new file name equals the name of something in the folder that is not renamed (a hidden file, a sub-folder, the sidecar), or when a folder with the new folder name already exists next to the model folder (case ignored). A change of case only is not a conflict.
- **D-5, order and safety (LIB-16):** first the files are renamed in two passes (all to temporary names, then to the new names; this also allows swapping names and changes of case only), then the sidecar is written, then the folder is renamed. If a step fails, the steps already done are undone in reverse order and the reason is shown. If undoing fails too, the message names the files that could not be restored.
- **D-6, sidecar (PRT-02):** `file_info` entries and the thumbnail file (`preview_file`) follow their files to the new names. Orphaned part names stay unchanged.

## Out of scope

- Groups (SPEC-014)
- Multiple library roots at the same time (decided, Q-005)
- Version control of model files

## Open questions

- Q-005: answered: one library root.
- Q-032, Q-033, Q-040: answered, see open-questions.md.
- Q-042, Q-047: answered, see LIB-14, LIB-14a.
- Q-049, Q-051: answered, see LIB-14.
- Q-053, Q-055: answered, see LIB-14.
- Q-131: change approved and built in step 5e (2026-12-16) (LIB-14 exception for other files of single-part models, AC-23).
