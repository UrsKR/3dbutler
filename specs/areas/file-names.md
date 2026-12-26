# File and part names

- Status: Draft
- Replaces: SPEC-027, SPEC-034, SPEC-045; the parts of SPEC-001 and SPEC-059 that `id-map.md` assigns to this area
- Related: library, records and deleting (LIB-05, LIB-16); groups; file types; details pages and editing

## Purpose

File names matter in CAD programs and slicers, so the files of a model are named after it. A part name says what a file
is ("left bracket"), whatever the file is called. It survives renaming, and new file names are made from it.

## Terms

- **Part name:** optional text per file, kept in the record. Files without one stand for the whole model.
- **Model file:** a CAD file or printable file. All others are **other files** (area "File types").
- **Type of a file:** its extension, ignoring case.
- **Single-part model:** a model in which no type of model file occurs twice, e.g. one STL and one 3MF file (PRT-11).
- **Tidying:** giving the files the names they would get if the model were given its title now.

## Requirements

### Part names

| ID | Requirement | Priority |
|----|-------------|----------|
| PRT-01 | Every file of a model, and every own file of a group, can have a part name. It is entered in "Edit files". Spaces at the start and end are left out, several in a row become one; an empty field removes the part name. | Must |
| PRT-04 | Several files can have the same part name, e.g. the CAD file and the printable file of a part. | Must |
| PRT-09 | Two files of the same type directly in the model folder cannot have the same part name, since they would get the same file name. Part names that differ only in case or in characters not allowed in file names (LIB-05) count as the same. This and a part name that gives no file name (e.g. only dots) are shown while typing; saving is refused as a whole. Files in sub-folders may share a part name. | Must |
| PRT-11 | A single-part model has no part names: they are neither shown nor asked for. Those in the record are kept and appear again when the model is no longer single-part. A model with model files in sub-folders is never single-part on the pages, nor is a group. | Must |
| SUB-03 | A file in a sub-folder gets the name of the sub-folder as part name, with the whole path for deeper ones ("Supported / Large"). This happens once: when the model is added, or at the first rescan that finds the file. It can be changed or cleared like any other and is not filled in again. The date of the last change of the model stays. | Must |
| PRT-02 | Part names stay with their files when 3D Butler renames them. | Must |
| PRT-05 | If a file with a part name was renamed or deleted with another program, its part name is shown as orphaned after the next rescan. In "Edit files" the user can keep it, drop it or assign it to a file that has none. | Should |

### Part names on the pages

| ID | Requirement | Priority |
|----|-------------|----------|
| PRT-03 | The file list of a model shows the part names in the column "Part". If there are any, it can be grouped by part instead of by type: in alphabetical order, ignoring case, and last the files without part name. The choice is not remembered. | Must |
| PNF-01 | If every model file has a part name, and none occurs twice for the same type, the list shows part names in place of file names, for other files too if they have one. This happens by itself; there is no setting. | Must |
| PNF-02 | On the page of a group, this is decided for each member on its own, and for the group's own files. | Must |
| PNF-03 | The file name then appears as tooltip. "Edit files" always shows file names. | Must |
| PNF-04 | The column "Part" is then left out. | Must |
| PNF-05 | The texts at the 3D view use the part name, too, where the list does. | Must |

### Renaming with the title

| ID | Requirement | Priority |
|----|-------------|----------|
| LIB-14 | When the title of a model is changed, its folder and the files directly in it are renamed by the rules below. Files in sub-folders, hidden files and records keep their names. The same applies to a group and its own files; members keep their names. | Must |
| LIB-14a | Before that, all old and new names are shown, with a warning if CAD files are among them, since CAD documents can refer to other files by name. Exactly what was shown is carried out; if the files have changed since, the new names are shown first. If no name changes, the title is saved at once. | Must |
| PRT-08 | "Edit files" says whether all model files directly in the folder have a part name, and so how they will be named. The text follows the input. | Should |

| | Files | New name | Part name |
|-|-------|----------|-----------|
| 1 | Model files of a single-part model | `<title>.<extension>` | unchanged |
| 2 | Model files, if all of them have a part name | `<title> - <part name>.<extension>` | unchanged |
| 3 | Otherwise: a model file that is the only one of its type | `<title>.<extension>` | the old file name, if it has none and the old name is not the old title |
| 4 | Otherwise: a model file whose name starts with the old title | the old title in it is replaced | unchanged |
| 5 | All other model files | unchanged | unchanged |
| 6 | Other files | `<title> - <part name>.<extension>` | if it has none: the old file name without the old title at its start; if nothing is left, the file becomes `<title>.<extension>` |
| 7 | Exception to 6: in a single-part model, an other file that is the only one of its type and whose part name has more than one word | `<title>.<extension>` | removed |

- For these rules, only the files directly in the folder decide whether a model is single-part and whether all model files
  have a part name.
- Case is ignored when a name is compared with the old title. Extensions keep their spelling. All names follow LIB-05.
- The renaming is refused, and the reason is shown with the names, if two files would get the same name, if a new name
  belongs to something in the folder that is not renamed, or if a folder of the new name exists already. Changing only
  upper and lower case is possible.
- The choice of the thumbnail follows the file. If a step fails, LIB-16 applies.

### Tidying

| ID | Requirement | Priority |
|----|-------------|----------|
| TDY-01 | "Edit files" offers "Tidy file names" if a model is single-part or all its model files have a part name, and at least one name would change. The same applies to a group and its own files. | Must |
| TDY-02 | It renames the files, and the folder if its name differs from the title, by the rules of LIB-14 with the present title. | Must |
| TDY-03 | Before that, the names are shown as in LIB-14a. | Must |
| TDY-04 | In the file list of a model, every file directly in the folder whose tidy name differs from its name has the action "Tidy name". For a file with a part name in a model that is not single-part, this is always `<title> - <part name>.<extension>`, even if other files have no part name. | Must |
| TDY-05 | It asks first, naming the old and new name, with the warning for CAD files. Only this file is renamed; if there is one of that name already, nothing is changed. | Must |

G-code files have an exception, GCO-09 (area "File types").

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-NAM-01 | PRT-01, PRT-04, PRT-03 | Given `left.FCStd`, `left.stl` and `right.stl`, when the user enters "left" for the first two, then the list shows "left" for both; grouped by part, there is one group "left", then "Without part name". |
| AC-NAM-02 | PRT-09 | Given `left.stl` with the part name "left", when "Left" is entered for `old.stl`, then both are marked while typing, and saving changes nothing. Two STL files in `Supported/` can both have the part name "Supported". |
| AC-NAM-03 | PRT-11 | These are single-part: `clip.stl`; `clip.stl` and `clip.3MF`; `clip.FCStd`, `clip.stl` and `info.pdf`. These are not: `a.stl` and `b.STL`; `a.FCStd` and `b.FCStd`; `box.3mf` and `Lid/lid.stl`, whose page shows the part "Lid". |
| AC-NAM-04 | PRT-11 | Given a single-part model with part names in its record, then no page shows them, and saving "Edit files" leaves them unchanged. |
| AC-NAM-05 | SUB-03 | Given `Dragon/` with `STL/dragon.stl` and `Supported/Large/dragon.stl`, when it becomes a model, then the part names are "STL" and "Supported / Large". When the second is cleared, it is still empty after a rescan. |
| AC-NAM-06 | SUB-03 | Given a file is added to `Supported/` with the file manager, when the library is rescanned, then its part name is "Supported"; the other part names and the date of the last change are the same. |
| AC-NAM-07 | PRT-05 | Given `bracket.stl` with the part name "bracket" is renamed to `bracket_v2.stl` with the file manager, when the library is rescanned, then "bracket" is shown as orphaned. When it is assigned to `bracket_v2.stl`, that file has it and nothing is orphaned; when it is dropped, it is gone. |
| AC-NAM-08 | PNF-01, PNF-03, PNF-04 | Given `bracket_final2.stl` and `bracket.FCStd` (both "bracket"), `shelf.stl` ("shelf"), `manual.pdf` ("manual") and `README.md`, then the list shows "bracket" twice, "shelf", "manual" and `README.md`, without the column "Part"; the tooltip of the first is `bracket_final2.stl`. When `hook.stl` without part name is added, all file names and the column are back. |
| AC-NAM-09 | PNF-01 | Given two STL files in `Supported/`, both with the part name "Supported", then the list shows file names. |
| AC-NAM-10 | PNF-02 | Given a group with one member whose files all have part names and one whose files have not, then only the first shows part names. Own files `frame.stl` ("frame") and `lid.stl` ("lid") show theirs. |
| AC-NAM-11 | PNF-05 | Given AC-NAM-08, when `bracket_final2.stl` is previewed, then the view is labelled "bracket", and its action reads "Use bracket as thumbnail". |
| AC-NAM-12 | LIB-14 | Given "Lid rack", when it is renamed to "Pot Lid Rack", then its folder is `Pot Lid Rack/`, with all files in it, and the address of its page is the same. |
| AC-NAM-13 | LIB-14 (1, 6, 7) | Given "Gear Set" with `gear.stl`, `gear set for lucky_droid 7.webloc`, `README.txt`, `a long name.pdf` and `b long name.pdf`, when it is renamed to "Gear Kit", then the files are `Gear Kit.stl`, `Gear Kit.webloc`, `Gear Kit - README.txt`, `Gear Kit - a long name.pdf` and `Gear Kit - b long name.pdf`. |
| AC-NAM-14 | LIB-14 (2) | Given "Pen Tray" with `a.stl` ("left"), `b.stl` ("right") and `c.FCStd` ("left"), when it is renamed to "Desk Tray", then the files are `Desk Tray - left.stl`, `Desk Tray - right.stl` and `Desk Tray - left.FCStd`. |
| AC-NAM-15 | LIB-14 (3, 4, 5) | Given "Pen Tray" with `Tray.3mf`, `Pen Tray - left.stl`, `Pen Tray - right.stl` and `bracket.stl`, when it is renamed to "Desk Tray", then the files are `Desk Tray.3mf` (part name "Tray"), `Desk Tray - left.stl`, `Desk Tray - right.stl` and `bracket.stl`. |
| AC-NAM-16 | LIB-14 (6) | Given "Pen Tray" with `LICENSE.txt` and `Pen Tray.pdf`, when it is renamed to "Desk Tray", then the files are `Desk Tray - LICENSE.txt` and `Desk Tray.pdf`. |
| AC-NAM-17 | LIB-14 | Given "Knight" with `knight.stl` and `Supported/knight.stl`, when it is renamed to "Paladin", then the files are `Paladin.stl` and `Supported/knight.stl`. |
| AC-NAM-18 | LIB-14 | Given "clip" with `clip.stl`, when it is renamed to "Clip", then folder and file are `Clip/` and `Clip.stl`. |
| AC-NAM-19 | LIB-14a | Given a new title that renames an `.FCStd` file, then the names are shown with the warning, and nothing is changed until the user confirms. Given a file is added in the meantime, then confirming shows the new names instead. |
| AC-NAM-20 | LIB-14, LIB-16 | Given two files would get the same name, then the names are shown with the reason, and the renaming cannot be confirmed. Given renaming one of the files fails, then folder, files and record are as before, and the message names the reason. |
| AC-NAM-21 | PRT-08 | Given `a.FCStd` with a part name and `a.stl`, `b.stl` without, then "Edit files" says that 2 have none yet; once both are typed, it says that all have one. |
| AC-NAM-22 | TDY-01 to TDY-03, PRT-02 | Given "Pen Tray" with `left.FCStd`, `left.stl` ("left"), `tray v2.stl` ("tray") and `readme.pdf`, when it is tidied, then the files are `Pen Tray - left.FCStd`, `Pen Tray - left.stl`, `Pen Tray - tray.stl` and `Pen Tray - readme.pdf`, with their part names. When the user cancels, nothing is changed. |
| AC-NAM-23 | TDY-01 | Given two STL files, one of them without part name, then "Tidy file names" is not offered; nor is it if all names are tidy. |
| AC-NAM-24 | TDY-04, TDY-05 | Given "Shelf" with `bracket_final2.stl` ("bracket", the chosen thumbnail) and `shelf.stl`, when the first is tidied in its row, then it is `Shelf - bracket.stl` and still the thumbnail, and `shelf.stl` is unchanged. A file whose name is tidy has no such action. |
| AC-NAM-25 | TDY-05 | Given `Shelf - Bracket.stl` and `b2.stl` ("bracket"), when `b2.stl` is tidied, then nothing is changed and the message names the reason. |

## Decisions

- **Old file names become part names** (3 and 6), so that renaming loses no information. In a single-part model there is
  nothing to tell apart, so nothing is noted.
- **Exception 7** is for link files from model sites, whose long names say no more than the title.
- **Rule 4 notes no part name:** the file name keeps what distinguishes the file.
- **All part names or none** (2, PNF-01): a mixture of part names and file names would be hard to read.
- **Files in sub-folders keep their names:** the folder already says what they are.
- **The search finds neither file names nor part names.**

## Out of scope

- Giving a single file a freely typed name.
- More details per part than a name.
- Part names taken from file names by a pattern: SPEC-058 (deferred).

## Open questions

| ID | Found | Proposal |
|----|-------|----------|
| Q-401 | The old title is also replaced within a word: in the model "Pen", renamed to "Desk", `Pencil.stl` becomes `Deskcil.stl`, and `Pencil case.pdf` becomes `Desk - cil case.pdf`. Tidying does the latter even without a new title. | A name only starts with the title if the title is followed by the end of the name or by something other than a letter or digit. |
| Q-402 | A second model "Cable Clip" in the same category has the folder `Cable Clip (2)`. For it, "Tidy file names" is always offered but always refused, because it wants to rename the folder to `Cable Clip`, which exists. | A numbered folder keeps its name while the name without number is taken. A new title whose folder exists is still refused. |
| Q-403 | Tidying separates a G-code file from its model file: `clip.stl` becomes `Desk clip.stl`, `clip.gcode` stays, and only a second tidying renames it. A new title separates them in models with several parts. With a part name, the row offers "Tidy name" although GCO-09 rules it out. | A G-code file named like a model file is always renamed together with it, and never alone. |
| Q-404 | Exception 7 deletes a part name the user can see: a model with `box.3mf`, `Lid/lid.stl` and `manual.pdf` ("assembly guide") shows part names, but renaming it makes `manual.pdf` `Case.pdf` and removes "assembly guide". | The exception only applies to models that are single-part on their page, too. |
| Q-405 | If a file is renamed to the name of an orphaned part name, it silently gets that part name, or the orphaned one is lost. | The orphaned part name is dropped in both cases: its file name now belongs to another file. |
| Q-406 | If a sub-folder is renamed with the file manager, its files get the new part name, but every old one is shown as orphaned, e.g. "Supported" 30 times. | Orphaned part names that are just the name of the sub-folder are dropped at the rescan. |
