# File types

- Status: Implemented (approved by the user 2026-12-26; its corrections are in version 1.4.0; the contents of ZIP archives in 1.5.3)
- Replaces: SPEC-003, SPEC-012, SPEC-018, SPEC-020, SPEC-021, SPEC-022, SPEC-023, SPEC-025, SPEC-047, except what other areas took over
- Related: library, records and deleting (SUB-01); file and part names; previews and thumbnails; overview; details pages
  and editing

## Purpose

A model consists of CAD files that can be edited, printable files made from them, and other files such as instructions or
licenses. 3D Butler knows which is which, shows what it can and hands every file to the program made for it.

## Terms

- **Model file:** a CAD file or a printable file.
- **Other file:** any file whose type is not in the table below, e.g. PDF or ZIP.
- **Archive:** an other file of the type ZIP, 7z or RAR.
- **Image:** an other file of the type JPG, JPEG, PNG or WebP.

## Requirements

### Types

| Kind | Extension | Name of the format | Short name | What the pages show of it |
|------|-----------|--------------------|------------|---------------------------|
| CAD | `.FCStd` | FreeCAD document | FCStd | picture saved by FreeCAD |
| CAD | `.scad` | OpenSCAD source | SCAD | nothing |
| CAD | `.f3d` | Autodesk Fusion archive | F3D | picture saved by Fusion |
| CAD | `.f3z` | Autodesk Fusion archive with references | F3Z | nothing |
| CAD | `.step`, `.stp` | STEP CAD exchange | STEP | nothing |
| Printable | `.3mf` | 3D Manufacturing Format | 3MF | 3D view, in the unit given in the file |
| Printable | `.stl` | Stereolithography | STL | 3D view, in millimetres |
| Printable | `.obj` | Wavefront OBJ | OBJ | 3D view, in millimetres, without materials |
| Printable | `.gcode` | G-code | G-code | picture saved by the slicer, print details |
| Printable | `.bgcode` | Binary G-code | G-code | nothing |
| Other | `.jpg`, `.jpeg`, `.png`, `.webp` | the extension | - | the image |
| Other | `.zip` | the extension | - | the files in it (ZIP-01) |
| Other | all others | the extension | - | nothing |

| ID | Requirement | Priority |
|----|-------------|----------|
| FIL-02 | The kind of a file depends only on its extension, ignoring case, as in the table. The filter of the overview offers each short name once, then "Image files" for all types of images together, then "Archives" (ZIP-09), then "Other files" for the rest. | Must |
| OTH-05 | A folder becomes a model only if it has a model file. A folder with other files only does not. | Must |
| FIL-04 | The file list shows name, format, size and date of the last change of every file. | Must |
| OTH-04 | 3D Butler never changes the content of a file. ZIP files in the library are only unpacked when the user says so (area "Sorting out folders", ZIP-10 to ZIP-20); the archive itself stays as it is or is deleted (ZIP-18). | Must |

### Opening

| ID | Requirement | Priority |
|----|-------------|----------|
| FIL-10 | Every file can be opened in the program that the system has set for its type. If there is none, or it cannot be started, a message says so. | Must |
| FIL-11 | Programs and scripts are not opened, so that a downloaded model cannot start a program through 3D Butler. They have no action "Open", and are refused if it is asked for in another way. Only the extension counts:<br>Windows: `.bat`, `.cmd`, `.com`, `.cpl`, `.exe`, `.hta`, `.js`, `.jse`, `.lnk`, `.msc`, `.msi`, `.msix`, `.msp`, `.pif`, `.ps1`, `.reg`, `.scr`, `.vbe`, `.vbs`, `.wsf`, `.wsh`;<br>macOS: `.action`, `.app`, `.applescript`, `.command`, `.dmg`, `.mpkg`, `.pkg`, `.scpt`, `.terminal`, `.tool`, `.workflow`;<br>Linux: `.appimage`, `.deb`, `.desktop`, `.flatpakref`, `.rpm`, `.run`, `.snap`;<br>several systems: `.bash`, `.csh`, `.fish`, `.jar`, `.jnlp`, `.ksh`, `.pl`, `.py`, `.pyc`, `.pyw`, `.rb`, `.sh`, `.zsh`. | Must |
| FIL-09 | The folder of a model or group can be shown in the file manager of the system. | Must |

### Adding files

| ID | Requirement | Priority |
|----|-------------|----------|
| FIL-05 | Files of any type can be added to a model or group. They are copied into its folder; the originals stay as they are. | Must |
| FIL-05a | Nothing is overwritten: if there is something of that name already, ignoring case, the new file gets a number, e.g. `clip (2).stl`. Characters are replaced as in LIB-05. Hidden files, system files and files of 3D Butler itself (`3dbutler.json`, `3dbutler-group.json`, `3dbutler-ignore.json`) are left out, and a message names them. If copying one file fails, none is added, and the reason is shown. | Must |

### Pictures and print details

| ID | Requirement | Priority |
|----|-------------|----------|
| FCP-03 | FreeCAD, Fusion and slicers can save a picture in their files. 3D Butler reads it from the file whenever it is needed and stores it nowhere in the library. A picture that is damaged, no PNG or larger than 2 MB counts as none. Of several pictures in a G-code file, the largest one is used. | Must |
| GCO-02 | For every `.gcode` file, the page has a block "Print details" with what the slicer wrote into the file: print time, filament in grams and its material, printer, layer height, nozzle and slicer. What is missing is left out; a file with none of it has no block. Nothing is computed. On the page of a model, the blocks stand below the files; on the page of a group, below the members, for the group's own files and those of the members, which are named with their folder. In both cases, only "More information" follows. | Should |
| GCO-07 | The row of the file in the file list has a link to this block. | Should |

When these pictures are shown, and which one becomes the thumbnail, is part of the area "Previews and thumbnails".

### ZIP archives

They can also be added like folders (area "Adding and importing", ADD-31) and unpacked in the library (area "Sorting out folders", ZIP-10 to
ZIP-22). This section is about looking into them.

| ID | Requirement | Priority |
|----|-------------|----------|
| ZIP-01 | In the file list of a model or group, the row of a ZIP file has a button with the number of files in it. It opens and closes a list of these files with path, format and size, sorted by path. At first, it is closed, unless one of its files is in the view. | Must |
| ZIP-02 | 3D files and images in the list have "Preview", which shows them in the view as if they were in the folder. The limit of 300 MB (PRV-07) holds for the size of the unpacked file. There are no other actions for single files in an archive. | Must |
| ZIP-05 | If an archive is damaged or cannot be read, its row says so instead of the number, and the page works all the same. If files in it have a password, they are listed without "Preview", and the list says why. The same goes for files that are packed in a way 3D Butler cannot read. | Must |
| ZIP-06 | However large an archive is, its list appears without reading the whole file. | Must |
| ZIP-07 | Hidden files, system files (LIB-18) and the folder `__MACOSX`, in which macOS keeps its own data, are neither listed nor counted. | Should |
| ZIP-08 | For this, nothing is written into the library, and the archive is not changed (OTH-04). | Must |
| ZIP-09 | The filter of the overview offers "Archives" after "Image files", for models and groups with a file of the type ZIP, 7z or RAR. These no longer count as "Other files" there (FIL-02). | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-TYP-01 | FIL-02 | Given `a.FCStd`, `b.3MF`, `c.stl`, `d.obj`, `e.scad`, `f.f3d`, `g.f3z`, `h.STP`, `i.gcode`, `j.bgcode` and `k.pdf`, then b, c, d, i and j are printable files, `k.pdf` is an other file, and the rest are CAD files. |
| AC-TYP-02 | FIL-02 | Given models with `a.step`, `b.stp`, `c.stl` and `c.stl` with `photo.jpg`, when the overview is filtered by "STEP", then it shows the first two; by "Image files", the last one; by "Other files", none. |
| AC-TYP-03 | OTH-05 | Given a new folder with only one model file, of any type in the table, when the library is rescanned, then it is a model. A folder with only `notes.txt` is not. |
| AC-TYP-04 | OTH-04 | Given `parts.zip` in a model, when the model is edited, then the file is unchanged and nothing has been unpacked. |
| AC-TYP-05 | FIL-10 | When the user opens `box.f3d` or `info.pdf`, then the system is asked to open this file. |
| AC-TYP-06 | FIL-11 | Given `setup.command` in a model, then its row has no "Open"; asking for it directly is refused with a message. |
| AC-TYP-07 | FIL-09 | When the user chooses "Show folder in file manager", then the system is asked to show the folder of the model. Single files have no such action. |
| AC-TYP-08 | FIL-05, FIL-05a | Given `clip.stl`, when another `clip.stl` and `a:b.pdf` are added, then the model has `clip.stl` (unchanged), `clip (2).stl` and `a-b.pdf`. |
| AC-TYP-09 | FIL-05a | Given copying the second of two files fails, then neither is in the folder, and the message names the reason. |
| AC-TYP-10 | FCP-03 | Given a model with only one FCStd, F3D or G-code file that holds a picture, then its card shows the picture. Given the file is damaged or holds none, then the card shows the placeholder, and all pages work. |
| AC-TYP-11 | FCP-03 | Given a G-code file with a picture of 96 x 96 and one of 300 x 300, then the larger one is shown. |
| AC-TYP-12 | GCO-02, GCO-07 | Given `clip.gcode` with the comments of the slicer, then the page shows "Print details: clip.gcode" with "9m 12s", "5.00 g PLA", "Example Printer MK1", "0.2 mm" and "0.4 mm", and the row of the file links there. Given a file without such comments, there is no block and no link. |
| AC-TYP-13 | GCO-02, GCO-07 | Given a group with its own `frame.gcode` and the member "Clip" with `clip.gcode`, both with such comments, then its page shows "Print details: frame.gcode" and "Print details: Clip/clip.gcode" below the members, and both rows link there. |
| AC-TYP-14 | FIL-10 | Given no program is set up for F3Z files, when the user opens `box.f3z`, then the page says that it could not be opened, and why. |
| AC-TYP-15 | FIL-05a | When `new.stl` and `.notes` are added, then `new.stl` is in the model, and the message names `.notes` as not added. The same goes for `3dbutler-group.json`. |
| AC-TYP-16 | ZIP-01, ZIP-08 | Given a model with `rewards.zip`, in which there are `Knight/knight.stl` and `Knight/README.txt`, then its row says "2 files". When this is chosen, then both are listed with their sizes. The folder of the model is unchanged. |
| AC-TYP-17 | ZIP-02 | When "Preview" of `Knight/knight.stl` is chosen, then the view shows it with its name and dimensions. `Knight/README.txt` has no "Preview". |
| AC-TYP-18 | ZIP-02 | Given an STL file of 400 MB in the archive, then it is loaded only with "Show preview". |
| AC-TYP-19 | ZIP-05 | Given an archive that breaks off in the middle, then its row says that it cannot be read. Given one with a password, then its files are listed without "Preview", and the list says that they have a password. |
| AC-TYP-20 | ZIP-06 | Given an archive of more than 4 GB with 3,000 files, then its list is there within a second on a usual computer. |
| AC-TYP-21 | ZIP-07 | Given an archive with `a.stl`, `.DS_Store` and `__MACOSX/._a.stl`, then its row says "1 file". |
| AC-TYP-22 | ZIP-09 | Given models with `rewards.zip`, `parts.rar` and `notes.pdf` next to their STL files, when the overview is filtered by "Archives", then it shows the first two; by "Other files", the last one. |

## What is known about the formats

- **FCStd** is a ZIP archive; the picture is `thumbnails/Thumbnail.png`. Whether FreeCAD saves it depends on its settings.
- **F3D** is a ZIP archive; the picture is the first entry that ends in `/Previews/small.png`. Checked with one file.
- **F3Z** may hold a picture as well; no file was available to check.
- **STL and OBJ** give no unit. Files are shown as millimetres with Z upwards, as slicers do.
- **G-code:** the slicer writes its data as comments at the start and end of the file. Only the first 2 MB and the last
  1 MB are read. Checked with Creality Print 7.3. PrusaSlicer, OrcaSlicer and Bambu Studio are expected to write the same
  comments, Cura others (to verify). Of the materials, only those with filament used are named.
- **Binary G-code** has pictures and details as well (to verify); no file was available to check.
- **ZIP** archives end with a list of their files. Checked with Python's `zipfile` and an archive of 5.4 GB with 3,002 files: reading the
  list took 0.01 seconds and 0.2 MB; reading one small file took 52 bytes. `zipfile` never gives more than the size stated in the
  archive, and reports an error if the content does not fit.
- **A file in an archive** has an address as if the archive were a folder, e.g. `rewards.zip/Knight/knight.stl`. It is checked first and then
  unpacked while it is sent to the view, so that a damaged one is reported as such. Nothing is stored, also not in the cache.

## Decisions

- **An archive with many models stays one model with a list** (Q-238, user, 2026-12-30). Whoever wants single models imports it (ADD-31).
- **A folder that only has ZIP files** (Q-234, user, 2026-12-30) is no model yet (OTH-05). 3D Butler offers to unpack them there (ZIP-10).
- **Search and filters do not look into archives** (Q-235, user, 2026-12-30). Whoever filters by "STL" wants files that can be opened. The search
  does not find the names of ordinary files either.
- **Files in archives never become the thumbnail.**
- **G-code is a printable file,** although it is made for one printer: it is what gets printed.
- **STEP and OpenSCAD files are not shown,** since that would need a CAD program or a large additional library.
- **Images are other files** that can be shown: they do not make a folder a model.
- **Only the extension decides whether a file is a program,** not its content (user, 2026-12-26).
- **"Show folder" exists once per model,** not per file, so that the file list stays easy to read.
- **Link files** (`.webloc`, `.url`, `.desktop`) are read as source links when a model is added (area "Adding and
  importing"), but not when they are added to an existing model.

## Out of scope

- Changing archives, and opening single files in them with other programs. Unpacking them in the library: area "Sorting out folders".
- The contents of 7z and RAR files (Q-237): Python cannot read them without further libraries.
- Archives inside archives; pictures stored in CAD and G-code files inside an archive.
- Converting files, or noting which file was made from which.
- 3D view of STEP, OpenSCAD, FreeCAD and Fusion files; the paths of the nozzle in G-code.
- Sending files to a printer, or choosing the slicer in 3D Butler.
- Contents of README and license files: area "Adding and importing", RDM-01 to RDM-14. Lychee files: SPEC-024
  (deferred).

## Open questions

None. Q-407 to Q-409 (2026-12-26), Q-234 to Q-238 and Q-522 (2026-12-30) were answered by the user; see `specs/open-questions.md`.
