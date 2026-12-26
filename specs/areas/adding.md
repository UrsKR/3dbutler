# Adding and importing

- Status: Implemented (approved by the user 2026-12-26; the corrections of Q-424 to Q-432 are in version 1.4.3)
- Replaces: SPEC-004, the import of SPEC-050, stages 23b and 23c of SPEC-061, and parts of SPEC-014, SPEC-035, SPEC-048,
  SPEC-059 and SPEC-063 (see `id-map.md`)
- Related: library, records and deleting (LIB-05, LIB-12, LIB-16); groups (MEM-05); keywords (KEY-04a); file types;
  sorting out folders (what is unclear, the answers in the library, the list of problems)

## Purpose

There are three ways into the library: "Add model" copies single files, "Add folder" copies a folder with one or many
models, and a rescan takes in folders that the user has put into the library with the file manager.

## Terms

- **Clear folder:** a folder of which 3D Butler can tell what it is: a model, or a level of a category with models below it.
- **Unclear folder:** a folder that could be one model, several models or a group. What makes a folder unclear is defined in
  area "Sorting out folders".
- **Details:** what a record of 3D Butler (`3dbutler.json` or `3dbutler-group.json`) says about a model or group.

## Requirements

### Folders put into the library by the user

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-01 | When the user presses "Rescan library", every new clear folder with model files becomes a model. This happens at no other time: not at the start and not in the background. Answers and fixes in area "Sorting out folders" adopt folders only in the folder they are about (FIX-05). | Must |
| ADD-03 | The only thing written is a record in the folder. Its title is the name of the folder without spaces at the start and end. Nothing is moved or renamed. | Must |
| ADD-08 | The new model gets the keyword "auto-adopted", so that models without details can be found and completed. | Must |
| ADD-09 | Afterwards, 3D Butler says how many models were adopted, with a link that shows only these, how many folders could not be adopted, and how many are unclear. If there is nothing to say, no message appears. | Must |
| SUB-09 | The message also names present models that gained model files in a new sub-folder. This is said once. | Must |

### For "Add model" and "Add folder"

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-11 | The files are copied; the originals are never changed. The user gives a title and a category, and the new folder is named by LIB-05. Levels of the category that do not exist yet are created. | Must |
| ADD-45 | A model or group is added completely or not at all. If something fails, nothing of it stays in the library, no new level of a category either. While it is copied, it is in a hidden folder in the library folder, so that a rescan does not see it. If 3D Butler is quit meanwhile, this folder is removed at the next rescan or when the next model or group is added. | Must |
| DLG-33 | If the folder will get another name than the title, a hint below the title says so and why, while the title and category are typed: "The folder will be called “Lid rack (2)”, because “Lid rack” already exists." | Must |
| ADD-49 | Files copied by "Add folder" keep their date, so that "Modified" says when a file was made. With "Add model", it is the date of adding, since the browser does not send the other one. | Should |
| ADD-13 | A new model needs at least one model file. Other files are copied, too; hidden files and system files are left out. | Must |
| ADD-06 | The web addresses in link files (`.webloc`, `.url` and `.desktop`) directly in the folder or among the chosen files become source links. The link files stay. If the files of a folder become several models, each of them gets the source links. This also applies to folders found by a rescan. | Must |
| DLG-23 | Opened from the page of a group, both add a member of this group. The group is shown in place of the category and cannot be changed. What would not become a single model is refused. | Must |
| DLG-24 | If something is refused or fails, the reason is shown and everything that was entered stays, the chosen files included. | Must |
| ADD-47 | Afterwards, the page of the new model is shown. | Must |

### Add model

| ID | Requirement | Priority |
|----|-------------|----------|
| DLG-20 | "Add" > "Add model" opens a dialog. First come the files, then title and category. Keywords, source links and description are in the closed section "More details". | Must |
| DLG-21 | The title is proposed from the name of the first model file, without its extension, until the user types one. | Must |
| DLG-25 | Files can be chosen or dropped anywhere on the dialog. They replace those chosen before. If there are several, the first ten are named. | Must |
| DLG-26 | A dropped folder without sub-folders counts as its files, and its name is proposed as the title. Refused with a hint to "Add folder" are a folder with sub-folders or with details, several folders, and a folder together with files. Files of 3D Butler itself (`3dbutler.json`, `3dbutler-group.json`, `3dbutler-ignore.json`) are refused with this hint, too, when they are chosen. | Must |
| ADD-12 | A source link that is no `http` or `https` address is refused and named. | Should |
| DLG-37 | A link leads to "Add folder"; a group is kept. | Should |

### Add folder

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-40 | "Add" > "Add folder" opens a dialog that first asks only for the folder. It is chosen in the folder browser, or its path is typed or pasted; quotes around it are left out. Nothing is copied before the user confirms the next step. | Must |
| ADD-48 | What follows depends on the folder: a single model (DLG-31), an unclear folder (CLN-18), or a folder that holds several folders with models (ADD-21). | Must |
| ADD-46 | Refused with the reason are: a folder that does not exist or cannot be read, one without model files at any depth, the library folder, a folder in it, and a folder that contains it. | Must |
| DLG-31 | For a single model, the dialog shows title and category, the files in a closed section, and what will not be taken over. | Must |
| DEP-12 | The title is proposed from the name of the folder. The category is proposed from the folders above it, up to the home folder, the top of a disk, or a folder named Documents, Downloads, Desktop, Models, Model, Library, 3D, 3D Models, 3D Printing, STL or Prints (ignoring case). Both can be changed. | Must |
| SUB-08 | Sub-folders are copied with their files, at any depth. | Must |
| CLN-16 | Files and folders that are ignored in the source are not copied, and "Not imported" names them. | Must |

### Unclear folders

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-18 | If the chosen folder is unclear, the dialog asks "What is this folder?" and says why, with those of the answers of CLN-10 that are possible. | Must |
| CLN-10 | **One model:** everything in the folder becomes one model, with the sub-folders as parts. **Several unrelated models:** see CLN-15. **A group of related models:** the sub-folders with model files directly in them become the members, and the files directly in the folder its own files. **Do not import** is only offered in the list. | Must |
| CLN-04 | An answer is preselected, except for a folder with model files of its own next to sub-folders with model files. Without an answer, nothing is imported. | Must |
| CLN-15 | With "Several unrelated models", the files directly in the folder are divided by their names, as proposed for splitting a model (area "Sorting out folders"), and clear sub-folders become models as they are. The folder itself becomes a level of the category. Unclear sub-folders are asked about afterwards. The page says beforehand which models there will be and which files belong to none and are not imported. | Must |
| DLG-39 | Once, above the choices, the page says: "None of this is final. Models can be split or combined later." | Must |

### Several folders at once

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-21 | If the chosen folder holds several folders with models, at any depth, a page lists them with their category and number of files. Each can be deselected. The list also names what is not imported, with the reason, including folders that cannot be read. | Must |
| DEP-11 | The category of each is its path inside the chosen folder. Under "Options", one category can be given for all. | Must |
| CLN-14 | Unclear folders have a selection field with their answers. So do folders with several differently named model files, which can be one model or several. "Import selected folders" takes the folders that are ticked and answered. Then the list appears again with the others, and with those that failed and why, until nothing is left. "Do not import" takes a folder off the list. This is remembered until 3D Butler is closed or another folder is chosen. | Must |
| GRP-28 | If all listed folders lie directly in the chosen one, they can be imported as one group instead. Its title and category are proposed as in DEP-12, and files directly in the chosen folder belong to the group. | Must |
| ADD-28 | The folders are copied one after another. A page shows how many are done and which one is being copied. It can be left and opened again. The import cannot be cancelled, and there is only one at a time. "Quit 3D Butler" in the top bar asks "An import is running. Quit anyway?" | Must |
| ADD-24 | If a folder fails, the others are imported nevertheless. If the library cannot be reached any more, the import stops and says how many folders were not imported; they stay in the list. At the end, the page lists what was imported and where, what failed and why, and what was not imported or not taken over. | Must |
| ADD-27 | Models added from the list, as several models or as members of a group get the keyword "auto-adopted", unless they bring details along. A folder added as a single model does not get it. | Must |

### Details in the source

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-17 | If the folder of a model has a record, the new model takes over its title, description, creator, license, keywords, source links, part names, chosen thumbnail and unknown fields; its source links then come only from the record. It gets an ID of its own, and it counts as added now. A folder with a group record is imported as a group in the same way. | Must |
| CLN-23 | If several records are combined or a model becomes a group, the details follow the rules for the library (area "Sorting out folders"); if a folder with a record becomes several models, its sub-folders without one get its details, too. Where models that become one differ in description, creator or license, this detail is left empty. | Must |
| CLN-24 | The user is told before the import which folders bring details along, and before and after it which details are not taken over. If a record cannot be read, the folder is imported without its details. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-ADD-01 | ADD-01, ADD-03, ADD-08, ADD-09 | Given the new folder `hook/` with `hook.stl` in the library, when the user presses "Rescan library", then it has a record with the title "hook" and the keyword "auto-adopted", `hook.stl` is unchanged, and the page says that 1 model was adopted, with a link to it. |
| AC-ADD-02 | ADD-01 | Given a new folder in the library, when 3D Butler is started, pages are opened or a model is added, then the folder has no record. |
| AC-ADD-03 | ADD-06 | Given `hook/` also has a `.webloc` file with an `https` address, when it is adopted or added, then the address is a source link and the file is still there. |
| AC-ADD-04 | SUB-09 | Given the model "Knight" with a record, when `Base/base.stl` is put into its folder and the library is rescanned, then the message names "Knight"; after the next rescan it does not. |
| AC-ADD-05 | ADD-11, ADD-47, DLG-20 | When the user enters "Cable Clip" in "Add model" and chooses `clip.stl`, then `Cable Clip/` holds a copy and a record, the original is unchanged, and the page of "Cable Clip" is shown. |
| AC-ADD-06 | ADD-13, DLG-24 | Given only `readme.pdf` is chosen, when the model is to be added, then it is refused, and the file, title and category are still there. |
| AC-ADD-07 | DLG-21 | When `readme.txt` and `cable_clip.stl` are chosen, then the title is "cable_clip". A title that the user has typed stays. |
| AC-ADD-08 | DLG-25, DLG-26 | When `cable_clip.stl` is dropped on the dialog, then it is chosen. When the folder "Cable set" with `clip.stl`, `readme.txt` and a hidden file is dropped, then the two files are chosen and the title is "Cable set". With a sub-folder, it is refused with the hint. |
| AC-ADD-09 | ADD-12 | Given the source link `ftp://example.org/x`, then the model is refused, and the message names the link. |
| AC-ADD-10 | ADD-40, DLG-31, ADD-11 | Given `Home/Kitchen/Lid rack/` in Downloads with `lid.stl`, `lid.FCStd` and `photo.jpg`, when it is chosen in "Add folder", then the dialog proposes "Lid rack" in Home / Kitchen. When the user confirms, then `Home/Kitchen/Lid rack/` holds the three files and a record. When the user cancels instead, nothing is changed. |
| AC-ADD-11 | DLG-33 | Given `Home/Lid rack/`, when "Lid rack" is to be added in Home, then the hint names "Lid rack (2)". When the title is changed to "Lid holder", the hint disappears. |
| AC-ADD-12 | DEP-12 | The proposed category for `Lid rack/` is Printables / Home / Kitchen in `Downloads/Printables/Home/Kitchen/`, Home / Kitchen in `Documents/3D Models/Home/Kitchen/`, and empty directly in `Downloads/`. |
| AC-ADD-13 | SUB-08, ADD-13 | Given `Lamp/` with `lamp.stl`, `images/photo.jpg` and a hidden folder, when it is added, then the first two are copied and the hidden folder is not. |
| AC-ADD-14 | ADD-46 | A path that does not exist, a folder in the library, a folder that contains the library and a folder with only `readme.pdf` are each refused with their own reason; the path stays in the field. |
| AC-ADD-15 | ADD-45 | Given copying fails after the first file, then nothing new is in the library, and the reason is shown. |
| AC-ADD-16 | DLG-23, DLG-37 | Given "Add model" is opened from the group "Shelf", then "Shelf" is shown in place of the category, and the new model is a member. This also holds after following the link "Add folder". A folder with several models is refused there. |
| AC-ADD-17 | ADD-48, CLN-18, CLN-04 | Given `Box/` with `box.3mf` and `Lid/lid.stl` is chosen, then the dialog asks "What is this folder?" with nothing preselected, and adds nothing without an answer. |
| AC-ADD-18 | CLN-10 | Given `Box/`, then "One model" gives the model "Box" with the part "Lid", and "A group of related models" the group "Box" with the member "Lid" and the own file `box.3mf`. |
| AC-ADD-19 | CLN-15 | Given `Set/` with `a.stl`, `b.stl`, `notes.txt` and `Base/base.stl`, when it is imported as several models, then `Set/` has the models "a", "b" and "Base", and `notes.txt` is named as not imported, before and after. |
| AC-ADD-20 | ADD-21, DEP-11 | Given a chosen folder with `Home/Slatwall/Hook/` and `A/B/C/Deep/`, then the list shows "Hook" in Home / Slatwall and "Deep" in A / B / C. With "Workshop" as category for all, both are in Workshop. |
| AC-ADD-21 | CLN-14, DLG-39 | Given a list of four folders, when one is answered "Several unrelated models", one "Do not import", one has no answer and one is not ticked, then the first is imported, and the list appears again with the last two. The hint that nothing is final appears once. |
| AC-ADD-22 | GRP-28 | Given `Shelf/` with three folders with models and `frame.stl`, when it is imported as one group, then the group "Shelf" has three members and the own file `frame.stl`. |
| AC-ADD-23 | ADD-24, ADD-27 | Given one of three folders has a file that cannot be read, then the other two are imported with the keyword "auto-adopted", nothing of the third is in the library, and the page names it and the reason. |
| AC-ADD-24 | ADD-28 | Given an import is running, when "Add folder" is opened, then its progress is shown. |
| AC-ADD-25 | CLN-16 | Given an ignored folder and an ignored file in the source, then neither is copied, and both are named. |
| AC-ADD-26 | CLN-17, ADD-27 | Given a folder whose record has a title, creator, keywords, a part name and a chosen thumbnail, when it is imported from the list, then the new model has them all, an ID of its own, today's date as "Added" and no "auto-adopted". The source is unchanged. |
| AC-ADD-27 | CLN-23, CLN-24 | Given `Dragon/` with the models "STL" and "Supported" by different creators, when it is imported as one model, then the creator is empty, and the page says before and after that the creator differs. Given a record that cannot be read, then the model has no details, and the page says so. |
| AC-ADD-28 | ADD-45 | Given a list is being imported, when the library is rescanned while a file is copied, then the model being copied is not shown yet, and afterwards every model is shown once. |
| AC-ADD-29 | ADD-45 | Given an interrupted import has left its hidden folder, then it is removed by a rescan and when a model is added; other hidden folders stay. |
| AC-ADD-30 | ADD-28 | Given an import is running, when the user presses "Quit 3D Butler" on a page opened before, then the question is "An import is running. Quit anyway?"; afterwards it is "Quit 3D Butler?" again. |
| AC-ADD-31 | ADD-24, ADD-28 | Given the library folder disappears while the first of three folders is copied, then the import stops, and the page says that 3 folders were not imported. When the library is there again, they can be imported. |
| AC-ADD-32 | DLG-26, DLG-24 | Given `clip.stl` and `3dbutler-ignore.json` are chosen in "Add model", then this is refused with the name of the file and the hint to "Add folder". |
| AC-ADD-33 | DLG-24, ADD-45 | Given a full disk or a title of 300 characters, when a model is added, then the reason is shown, what was entered stays, and nothing is in the library. |
| AC-ADD-34 | ADD-21 | Given a folder in the source cannot be read, then it is named under "Not imported", before and after the import. |
| AC-ADD-35 | ADD-06, CLN-15 | Given `Set/` with `a.stl`, `b.stl`, `page.url` and `Base/base.stl`, when it is imported as several models, then "a" and "b" have the source link and "Base" does not. |
| AC-ADD-36 | ADD-49 | Given files from 2001, when they are added with "Add folder", then their copies are from 2001, too. |
| AC-ADD-37 | ADD-40 | Given the path of a folder in double or single quotes, then the folder is found. |

## Decisions

- **Adding always copies.** The user decides what happens to the originals.
- **Only the rescan button adopts folders,** so that nothing is written while the user is still sorting files.
- **The label is an ordinary keyword:** it can be filtered, removed for one model or for all (KEY-10), and works without
  3D Butler.
- **A single folder is not labelled,** since the user has just entered its title and category.
- **"Add folder" does not offer to split a clear folder with several model files.** In the list it does, where opening
  every model afterwards would take long.
- **Quitting from the Dock and closing the window do not ask** during an import, as they never do; no half-copied model
  stays in the library.
- **No folder can be dropped on "Add folder":** the browser hands over the files, but not the path.

## Out of scope

- Warning about models that are in the library already (ADD-26, roadmap step 26).
- ZIP files (ADD-31, roadmap step 27).
- Dropping files elsewhere on the window (ADD-30, not for the moment).
- Moving instead of copying, watching folders, importing from the internet.

## Open questions

None. Q-424 to Q-432 were answered by the user (2026-12-26); see `specs/open-questions.md`.
