# Adding and importing

- Status: Implemented (approved by the user 2026-12-26; the corrections of Q-424 to Q-432 are in version 1.4.3, the warning about
  models that are there already in 1.4.16, ZIP archives in 1.5.2, details from the files of a download in 1.5.6, the
  category from the PDF of Printables in 1.5.7, downloads from Thingiverse with their folders in 1.5.8)
- Replaces: SPEC-004, the import of SPEC-050, stages 23b and 23c of SPEC-061, and parts of SPEC-014, SPEC-035, SPEC-048,
  SPEC-059 and SPEC-063; SPEC-064; SPEC-065; SPEC-019; SPEC-076; SPEC-077
- Based on: what a folder is (`folder-kinds.md`)
- Related: details pages and licenses (DET-02, DET-06, LCS-05); library, records and deleting (LIB-05, LIB-12, LIB-16); groups (MEM-05);
  keywords (KEY-04a); file types;
  sorting out folders (SPL-02, the list of problems)

## Purpose

There are three ways into the library: "Add model" copies single files, "Add folder / archive" copies a folder or a
ZIP archive with one or many models, and a rescan takes in folders that the user has put into the library with the file manager.

What a clear and an unclear folder is, what the answers mean and what happens to the details is defined in area "What a
folder is"; its terms are used here.

## Requirements

### Folders put into the library by the user

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-01 | When the user presses "Rescan library", every new clear folder with model files becomes a model. This happens at no other time: not at the start and not in the background. Answers and fixes in area "Sorting out folders" adopt folders only in the folder they are about (FIX-05). | Must |
| ADD-03 | The only thing written is a record in the folder. Its title is the name of the folder without spaces at the start and end. Nothing is moved or renamed. | Must |
| ADD-09 | Afterwards, 3D Butler says how many models were adopted, with a link that shows only these, how many folders could not be adopted, and how many are unclear. If there is nothing to say, no message appears. | Must |
| SUB-09 | The message also names present models that gained model files in a new sub-folder. This is said once. | Must |

### For "Add model" and "Add folder / archive"

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-11 | The files are copied; the originals are never changed. The user gives a title and a category, and the new folder is named by LIB-05. Levels of the category that do not exist yet are created. | Must |
| ADD-45 | A model or group is added completely or not at all. If something fails, nothing of it stays in the library, no new level of a category either. While it is copied, it is in a hidden folder in the library folder, so that a rescan does not see it. If 3D Butler is quit meanwhile, this folder is removed at the next rescan or when the next model or group is added. | Must |
| DLG-33 | If the folder will get another name than the title, a hint below the title says so and why, while the title and category are typed: "The folder will be called “Lid rack (2)”, because “Lid rack” already exists." | Must |
| ADD-49 | Files copied by "Add folder / archive" keep their date, so that "Modified" says when a file was made. With "Add model", it is the date of adding, since the browser does not send the other one. | Should |
| ADD-13 | A new model needs at least one model file. Other files are copied, too; hidden files and system files are left out. | Must |
| ADD-06 | The web addresses in link files (`.webloc`, `.url` and `.desktop`) directly in the folder or among the chosen files become source links. The link files stay. If the files of a folder become several models, each of them gets the source links. This also applies to folders in the library that become models by a rescan or an answer. | Must |
| DLG-23 | Opened from the page of a group, both add a member of this group. The group is shown in place of the category and cannot be changed. What would not become a single model is refused. | Must |
| DLG-24 | If something is refused or fails, the reason is shown and everything that was entered stays, the chosen files included. | Must |
| ADD-47 | Afterwards, the page of the new model is shown. | Must |
| ADD-61 | Up to 20,000 files can be chosen in "Add model", and up to 20,000 folders in a list, if the system lets 3D Butler open that many files at once. | Must |

### Add model

| ID | Requirement | Priority |
|----|-------------|----------|
| DLG-20 | "Add" > "Add model" opens a dialog. It asks for the files, the title and the category, and for nothing else. | Must |
| DLG-21 | The title is proposed from the name of the first model file, without its extension, or from the files of a download (RDM-11), until the user types one. | Must |
| DLG-25 | Files can be chosen or dropped anywhere on the dialog. They replace those chosen before. If there are several, the first ten are named. | Must |
| DLG-26 | A dropped folder without sub-folders counts as its files, and its name is proposed as the title. Refused with a hint to "Add folder / archive" are a folder with sub-folders or with details, several folders, and a folder together with files. Files of 3D Butler itself (`3dbutler.json`, `3dbutler-group.json`, `3dbutler-ignore.json`) are refused with this hint, too, when they are chosen. | Must |
| DLG-37 | A link leads to "Add folder / archive"; a group is kept. | Should |

### Add folder

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-40 | "Add" > "Add folder / archive" opens a dialog that first asks only for the folder or ZIP archive (ADD-62). It is chosen in the folder browser, or its path is typed or pasted; quotes around it are left out. Nothing is copied before the user confirms the next step. | Must |
| ADD-48 | What follows depends on the folder: a single model (DLG-31), an unclear folder (CLN-18), or a folder that holds several folders with models (ADD-21). | Must |
| ADD-46 | Refused with the reason are: a folder that does not exist or cannot be read, one without model files at any depth, the library folder, a folder in it, and a folder that contains it. | Must |
| DLG-31 | For a single model, the dialog shows title and category, the files in a closed section, and what will not be taken over. | Must |
| DEP-12 | The title is proposed from the name of the folder, or from the files of a download (RDM-11, TDL-03). The category is proposed from the folders above it (otherwise PCA-05), up to the home folder, the top of a disk, or a folder named Documents, Downloads, Desktop, Models, Model, Library, 3D, 3D Models, 3D Printing, STL or Prints (ignoring case). Both can be changed. | Must |
| SUB-08 | Sub-folders are copied with their files, at any depth. | Must |
| CLN-16 | What is ignored in the source (CLN-06) is not copied, and "Not imported" names it. | Must |

### ZIP archives

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-31 | "Add folder / archive" also takes a ZIP archive. Everything then goes on as if the user had unpacked it and chosen the folder: a single model, an unclear folder or a list of several folders, with the same questions and warnings. | Must |
| ADD-62 | The dialog asks for a "Folder or ZIP archive". For this, the folder browser (SET-09) also shows ZIP files; where a library folder is chosen, it does not. | Must |
| ADD-63 | If everything in the archive lies in one folder, this folder counts as the chosen one. Otherwise, the archive counts as a folder with its name, without `.zip`. | Must |
| ADD-64 | The category is proposed from the folders above the archive, as in DEP-12. An archive that lies in the library can be chosen, too; then it is the category of the model or group it belongs to. | Must |
| ADD-65 | The archive stays where it is, unchanged. It is not copied into the library. | Must |
| ADD-66 | The archive is unpacked outside the library, and this copy is deleted after the import, when another folder or archive is chosen, and when 3D Butler is started. While it is unpacked, the dialog says so. | Must |
| ADD-67 | An archive is refused with the reason if it is damaged, has a password, is packed in a way 3D Butler cannot read, or needs more room than there is. The message about the room names how much is needed and how much is free. Nothing is left behind. | Must |
| ADD-68 | Nothing is ever written outside the folder for unpacking, whatever names the archive holds. Characters that are not allowed are replaced as in LIB-05. If two files would get the same name, ignoring case, the second one gets a number as in FIL-05a. | Must |
| ADD-69 | The unpacked files keep their date from the archive (ADD-49). What ZIP-07 names is left out. | Should |
| ADD-70 | If only ZIP archives are chosen in "Add model", or dropped there, this is refused with a hint and a link to "Add folder / archive". Together with a model file, an archive is copied as it is, as before. An archive can also still be added to a model that is there already (FIL-05). | Must |
| ADD-71 | If an archive has more than 500 MB when unpacked, the dialog asks first, also if there is enough room. It names the size, the free room, and that the room is needed only until the import is finished. The buttons are "Cancel" and "Unpack". | Must |

### Unclear folders

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-18 | If the chosen folder is unclear, the dialog asks "What is this folder?" and says why, with the possible answers of CLN-10. | Must |
| CLN-15 | With "Several unrelated models", the files are divided as proposed "By name" (SPL-02), without a page to change it. The dialog or list says beforehand which models there will be and which files belong to none and are not imported. | Must |
| DLG-39 | Once, above the choices, the page says: "None of this is final. Models can be split or combined later." | Must |

### Several folders at once

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-21 | If the chosen folder holds several folders with models, at any depth, a page lists them with their category and number of files. Each can be deselected. The list also names what is not imported, with the reason, including folders that cannot be read. | Must |
| DEP-11 | The category of each is its path inside the chosen folder (for a folder without one: PCA-06). Under "Options", one category can be given for all. | Must |
| CLN-14 | Unclear folders have a selection field with their answers. So do folders with several differently named model files, which can be one model or several. "Import selected folders" takes the folders that are ticked and answered. Then the list appears again with the others, and with those that failed and why, until nothing is left. "Do not import" takes a folder off the list. This is remembered until 3D Butler is closed or another folder is chosen. | Must |
| GRP-28 | If all listed folders lie directly in the chosen one, they can be imported as one group instead. Its title and category are proposed as in DEP-12, and files directly in the chosen folder belong to the group. | Must |
| ADD-28 | The folders are copied one after another. A page shows how many are done and which one is being copied. It can be left and opened again. The import cannot be cancelled, and there is only one at a time. "Quit 3D Butler" in the top bar asks "An import is running. Quit anyway?" | Must |
| ADD-24 | If a folder fails, the others are imported nevertheless. If the library cannot be reached any more, the import stops and says how many folders were not imported; they stay in the list. At the end, the page lists what was imported and where, what failed and why, and what was not imported or not taken over. | Must |
| ADD-60 | With 1,000 models in the library, the list of 500 folders appears within 3 seconds on a usual computer. | Should |

### Models that are there already

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-26 | A new model seems to be in the library already if at least one of ADD-51 to ADD-53 applies to a model there. Members of groups count, too. | Must |
| ADD-51 | **Same file:** at least one CAD or printable file has the same name, ignoring case, and the same size in both. Sub-folders do not matter. Other files, e.g. pictures or a license, do not count. It does not matter how many files either of them has: one file in common is enough. | Must |
| ADD-52 | **Same source link:** at least one source link leads to the same address. Differences in `http` or `https`, "www.", capital letters in the host, a slash at the end and everything from "#" on are ignored; what follows "?" counts. The addresses in the link files that are added count as source links (ADD-06), so the same `.webloc` file is found by its address. | Must |
| ADD-53 | **Same title,** ignoring case, in any category. | Must |
| ADD-54 | If the new folder becomes a group, its title is compared with those of the groups in the library, and each of its members and its own files as described above. If it becomes several models, each of them is compared. | Must |
| ADD-55 | "Add model" and "Add folder / archive" ask before anything is copied. The question names the model that is there, its category and what is the same, e.g. "This model seems to be in the library already: “Lid rack” in Home / Kitchen (same file: lid.stl)." If there are several, the first five are named, those with the same file first, and then how many more there are. If a folder becomes several models or a group, the question says that at least one of them is there. | Must |
| ADD-56 | The buttons are "Cancel" and "Add anyway". "Cancel" leads back to the dialog with everything that was entered, the chosen files included. "Add anyway" adds the model as usual. | Must |
| ADD-57 | The name of each model in the question is a link to its page. The link opens in a new tab, or from the window in the default browser, so that nothing entered is lost. A short note or an icon next to it says so, also for screen readers. | Must |
| ADD-58 | The list of several folders says the same in the row of the folder, with the link. Such a row is not ticked at first. The user ticks it to import it anyway; no further question follows. If the folder can become different things, each of them is compared. | Must |

### Details in the source

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-17 | If the folder of a model has a record, the new model takes over its title, description, creator, license, keywords, source links, part names, chosen thumbnail and unknown fields; its source links then come only from the record. It gets an ID of its own. A folder with a group record is imported as a group in the same way. | Must |
| CLN-23 | If the answer combines or divides details, the rules of area "What a folder is" apply (CLN-07, CLN-31, SPL-07). Nobody is asked where models that become one differ in description, creator or license: this detail is left empty. | Must |
| CLN-24 | The user is told before the import which folders bring details along, and before and after it which details are not taken over. If a record cannot be read, the folder is imported without its details. | Must |

### Details from the files of a download

| ID | Requirement | Priority |
|----|-------------|----------|
| RDM-01 | 3D Butler finds creator, source link, license and the first sentence in the files that Thingiverse, Printables and MakerWorld put into a download, if they have the form described in the technical notes. | Must |
| RDM-02 | When a model is added or adopted, its empty fields are filled with what was found, without asking. This applies wherever link files are read as well (ADD-06). | Must |
| RDM-03 | Models that have a record already are left as they are: neither a start nor a rescan fills their fields, nor does adding files to them. | Must |
| RDM-04 | The description is the first full sentence, followed by a new line with "(from README.txt)", with the name of the file. A sentence ends with ".", "!" or "?" or with the summary. If there is none, the description stays empty. | Must |
| RDM-05 | What the user or a record has entered is never overwritten. | Must |
| RDM-06 | If files of a model contradict each other, e.g. two 3MF files of different creators, this field stays empty. | Must |
| RDM-07 | A link is only used if it is a complete `http` or `https` address (DET-06), a license only if 3D Butler recognizes it (LCS-05), except for that of a 3MF file from MakerWorld (RDM-13). A file that cannot be read or has another form is no problem; nothing is found in it. | Must |
| RDM-08 | The files themselves are never changed. | Must |
| RDM-09 | The source link of a 3MF file from MakerWorld is `https://makerworld.com`, since the file does not name the page of the model. | Must |
| RDM-10 | A source link that was found counts when a new model is compared with the library (ADD-52). An address that only names a website, such as `https://makerworld.com`, never counts; otherwise, all models from there would seem to be the same. | Must |
| RDM-11 | When files with a PDF of Printables or a 3MF file of MakerWorld are added or imported, the title in this file is the proposed title, in place of the name of the folder or model file. The title field shows it, and the user can change it. This applies to "Add model", to "Add folder / archive" and to each folder in its list. The title in a record (CLN-17) or typed by the user stays; if such files contradict each other, the proposal is as without them. | Must |
| RDM-12 | If the folder of a model is called `files` (ignoring case), the `README.txt` and `LICENSE.txt` of Thingiverse directly beside this folder count as well, since this is how a download from there looks. If several models are made of `files`, they count for each, also for one made of a sub-folder of it. | Must |
| RDM-13 | The license of a 3MF file from MakerWorld is taken over as it is written there, also if 3D Butler does not recognize it; it is then shown as text (LCS-01). A Creative Commons license without "CC", e.g. `BY-NC-SA`, becomes "CC BY-NC-SA". | Must |
| RDM-14 | Headings in the description of MakerWorld do not count as part of a sentence, unless there is nothing else. | Must |

### Category from the PDF of Printables

| ID | Requirement | Priority |
|----|-------------|----------|
| PCA-01 | 3D Butler reads the category from a PDF of Printables. If there is none, or several PDFs contradict each other, the PDF proposes nothing. | Must |
| PCA-02 | Categories of the library come first, ignoring case, in the spelling of the library: if the whole path exists, it is proposed. Otherwise, if exactly one category at any depth has the name of the last level, this one is proposed with its whole path. | Must |
| PCA-03 | For a single model, the path in the PDF is proposed if PCA-02 finds nothing. As for any path, the line below the field says which levels are new (DEP-13). If this path cannot be used, e.g. because a model is called "Household", nothing is proposed. | Must |
| PCA-04 | "Add model" and "Add folder / archive" show the proposal in the category field. What the user types there stays, also an emptied field. If the model is added to a group, there is no category (DLG-23). | Must |
| PCA-05 | In "Add folder / archive", the folders above the download or archive come first (DEP-12, ADD-64); the PDF is only used if they propose nothing. | Must |
| PCA-06 | In the list of several folders, the PDF is only used for a folder without a category from its path (DEP-11), and only to propose a category of the library (PCA-02). Otherwise, the category stays empty. One category given for all still applies to all. If the folder becomes several models or a group, the proposal applies to all of it. | Must |
| PCA-07 | Folders that are in the library already keep their place: neither a start nor a rescan uses the category in a PDF. | Must |

### Downloads from Thingiverse with their folders

What such a download is, is defined in area "What a folder is" (TDL-01).

| ID | Requirement | Priority |
|----|-------------|----------|
| TDL-02 | "Add folder / archive" shows it as a single model, also as a ZIP archive, and as one row in the list of several folders. "Several unrelated models" is still offered if its model files allow it. | Must |
| TDL-03 | The title in the README is proposed as its title. Without a README, it is the name of the folder, as for any other. | Must |
| TDL-04 | When it is imported, the content of `files` goes directly into the folder of the new model, and the README and license file next to it. Sub-folders in `files` stay sub-folders. If two files have the same name, the second one gets a number. | Must |
| TDL-05 | The pictures go into the sub-folder `images` of the new model. | Must |
| TDL-06 | If it becomes several models, each gets the details from the texts (RDM-12), also one made of a sub-folder of `files`. `files` is no level of their category. Pictures and texts are not imported then, and the list says so. | Must |
| TDL-07 | A download that lies in the library becomes one model where it is, at a rescan or after unpacking, and is titled by its folder (ADD-03). Nothing is moved or renamed. Before a single archive is unpacked into its folder (ZIP-12), the page says that the folder becomes a model. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-ADD-01 | ADD-01, ADD-03, ADD-09 | Given the new folder `hook/` with `hook.stl` in the library, when the user presses "Rescan library", then it has a record with the title "hook" and the keyword "auto-adopted", `hook.stl` is unchanged, and the page says that 1 model was adopted, with a link to it. |
| AC-ADD-02 | ADD-01 | Given a new folder in the library, when 3D Butler is started, pages are opened or a model is added, then the folder has no record. |
| AC-ADD-03 | ADD-06 | Given `hook/` also has a `.webloc` file with an `https` address, when it is adopted or added, then the address is a source link and the file is still there. |
| AC-ADD-04 | SUB-09 | Given the model "Knight" with a record, when `Base/base.stl` is put into its folder and the library is rescanned, then the message names "Knight"; after the next rescan it does not. |
| AC-ADD-05 | ADD-11, ADD-47, DLG-20 | When the user enters "Cable Clip" in "Add model" and chooses `clip.stl`, then `Cable Clip/` holds a copy and a record, the original is unchanged, and the page of "Cable Clip" is shown. |
| AC-ADD-06 | ADD-13, DLG-24 | Given only `readme.pdf` is chosen, when the model is to be added, then it is refused, and the file, title and category are still there. |
| AC-ADD-07 | DLG-21 | When `readme.txt` and `cable_clip.stl` are chosen, then the title is "cable_clip". A title that the user has typed stays. |
| AC-ADD-08 | DLG-25, DLG-26 | When `cable_clip.stl` is dropped on the dialog, then it is chosen. When the folder "Cable set" with `clip.stl`, `readme.txt` and a hidden file is dropped, then the two files are chosen and the title is "Cable set". With a sub-folder, it is refused with the hint. |
| AC-ADD-10 | ADD-40, DLG-31, ADD-11 | Given `Home/Kitchen/Lid rack/` in Downloads with `lid.stl`, `lid.FCStd` and `photo.jpg`, when it is chosen in "Add folder / archive", then the dialog proposes "Lid rack" in Home / Kitchen. When the user confirms, then `Home/Kitchen/Lid rack/` holds the three files and a record. When the user cancels instead, nothing is changed. |
| AC-ADD-11 | DLG-33 | Given `Home/Lid rack/`, when "Lid rack" is to be added in Home, then the hint names "Lid rack (2)". When the title is changed to "Lid holder", the hint disappears. |
| AC-ADD-12 | DEP-12 | The proposed category for `Lid rack/` is Printables / Home / Kitchen in `Downloads/Printables/Home/Kitchen/`, Home / Kitchen in `Documents/3D Models/Home/Kitchen/`, and empty directly in `Downloads/`. |
| AC-ADD-13 | SUB-08, ADD-13 | Given `Lamp/` with `lamp.stl`, `images/photo.jpg` and a hidden folder, when it is added, then the first two are copied and the hidden folder is not. |
| AC-ADD-14 | ADD-46 | A path that does not exist, a folder in the library, a folder that contains the library and a folder with only `readme.pdf` are each refused with their own reason; the path stays in the field. |
| AC-ADD-15 | ADD-45 | Given copying fails after the first file, then nothing new is in the library, and the reason is shown. |
| AC-ADD-16 | DLG-23, DLG-37 | Given "Add model" is opened from the group "Shelf", then "Shelf" is shown in place of the category, and the new model is a member. This also holds after following the link "Add folder / archive". A folder with several models is refused there. |
| AC-ADD-17 | ADD-48, CLN-18 | Given `Box/` with `box.3mf` and `Lid/lid.stl` is chosen, then the dialog asks "What is this folder?" with nothing preselected, and adds nothing without an answer. |
| AC-ADD-19 | CLN-15 | Given `Set/` with `a.stl`, `b.stl`, `notes.txt` and `Base/base.stl`, when it is imported as several models, then `Set/` has the models "a", "b" and "Base", and `notes.txt` is named as not imported, before and after. |
| AC-ADD-20 | ADD-21, DEP-11 | Given a chosen folder with `Home/Slatwall/Hook/` and `A/B/C/Deep/`, then the list shows "Hook" in Home / Slatwall and "Deep" in A / B / C. With "Workshop" as category for all, both are in Workshop. |
| AC-ADD-21 | CLN-14, DLG-39 | Given a list of four folders, when one is answered "Several unrelated models", one "Do not import", one has no answer and one is not ticked, then the first is imported, and the list appears again with the last two. The hint that nothing is final appears once. |
| AC-ADD-22 | GRP-28 | Given `Shelf/` with three folders with models and `frame.stl`, when it is imported as one group, then the group "Shelf" has three members and the own file `frame.stl`. |
| AC-ADD-23 | ADD-24 | Given one of three folders has a file that cannot be read, then the other two are imported with the keyword "auto-adopted", nothing of the third is in the library, and the page names it and the reason. |
| AC-ADD-24 | ADD-28 | Given an import is running, when "Add folder / archive" is opened, then its progress is shown. |
| AC-ADD-25 | CLN-16 | Given an ignored folder and an ignored file in the source, then neither is copied, and both are named. |
| AC-ADD-26 | CLN-17, CLN-30 | Given a folder whose record has a title, creator, keywords, a part name and a chosen thumbnail, when it is imported from the list, then the new model has them all, an ID of its own, today's date as "Added" and no "auto-adopted". The source is unchanged. |
| AC-ADD-27 | CLN-23, CLN-24 | Given `Dragon/` with the models "STL" and "Supported" by different creators, when it is imported as one model, then the creator is empty, and the page says before and after that the creator differs. Given a record that cannot be read, then the model has no details, and the page says so. |
| AC-ADD-28 | ADD-45 | Given a list is being imported, when the library is rescanned while a file is copied, then the model being copied is not shown yet, and afterwards every model is shown once. |
| AC-ADD-29 | ADD-45 | Given an interrupted import has left its hidden folder, then it is removed by a rescan and when a model is added; other hidden folders stay. |
| AC-ADD-30 | ADD-28 | Given an import is running, when the user presses "Quit 3D Butler" on a page opened before, then the question is "An import is running. Quit anyway?"; afterwards it is "Quit 3D Butler?" again. |
| AC-ADD-31 | ADD-24, ADD-28 | Given the library folder disappears while the first of three folders is copied, then the import stops, and the page says that 3 folders were not imported. When the library is there again, they can be imported. |
| AC-ADD-32 | DLG-26, DLG-24 | Given `clip.stl` and `3dbutler-ignore.json` are chosen in "Add model", then this is refused with the name of the file and the hint to "Add folder / archive". |
| AC-ADD-33 | DLG-24, ADD-45 | Given a full disk or a title of 300 characters, when a model is added, then the reason is shown, what was entered stays, and nothing is in the library. |
| AC-ADD-34 | ADD-21 | Given a folder in the source cannot be read, then it is named under "Not imported", before and after the import. |
| AC-ADD-35 | ADD-06, CLN-15 | Given `Set/` with `a.stl`, `b.stl`, `page.url` and `Base/base.stl`, when it is imported as several models, then "a" and "b" have the source link and "Base" does not. |
| AC-ADD-36 | ADD-49 | Given files from 2001, when they are added with "Add folder / archive", then their copies are from 2001, too. |
| AC-ADD-37 | ADD-40 | Given the path of a folder in double or single quotes, then the folder is found. |
| AC-ADD-38 | MOD-02, ADD-03 | Given the folder "Lid  rack" with two spaces, when it is imported, then title and folder of the new model are "Lid rack"; the same goes for a title typed in "Add model", for a list and for a group with its members. If it is in the library already and is adopted, it is called "Lid  rack", and nothing is renamed. |
| AC-ADD-39 | ADD-60 | Given 1,000 models in the library and 500 folders with models in the source, when the source is chosen in "Add folder / archive", then the list is there within 3 seconds. |
| AC-ADD-40 | ADD-61 | Given a list of 1,100 ticked folders, when "Import selected folders" is chosen, then all of them are imported. Given 1,100 chosen files in "Add model", then all of them are in the new model. |
| AC-ADD-41 | ADD-61 | Given a system that lets programs open 256 files at once unless they ask for more, as macOS does, when 300 files of over 1 MB each are added with "Add model", then all of them are in the new model. |

In the following, the library has the model "Lid rack" in Home / Kitchen with `lid.stl`, `lid.FCStd`, `photo.jpg` and the source
link `https://www.printables.com/model/1`.

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-ADD-42 | ADD-51, ADD-55 | Given a folder "Pot holder" with `extra.stl` and the same `lid.stl`, when it is to be added, then the question names "Lid rack", Home / Kitchen and `lid.stl`, and nothing has been copied. With a `lid.stl` of another size, or with only `photo.jpg` the same, there is no question. Given a model there with the single file `hook.stl`, when a folder with five files, one of them the same `hook.stl`, is to be added, then the question names that model. |
| AC-ADD-43 | ADD-52 | Given `new.stl` and a `.webloc` file with the address of "Lid rack", when they are chosen in "Add model", then the question names the same source link. The same goes for `http://printables.com/model/1/#files`, but not for `https://www.printables.com/model/1?x=2`. |
| AC-ADD-44 | ADD-53 | Given `new.stl` with the title "lid RACK", when it is to be added in Workshop, then the question names the same title. The same goes for Home / Kitchen. |
| AC-ADD-45 | ADD-56 | Given the question in "Add model", when "Cancel" is chosen, then the files, the title and the category are still there and the library is unchanged. When "Add anyway" is chosen, then the model is added. |
| AC-ADD-46 | ADD-57 | When the link in the question is followed, then the page of "Lid rack" opens in a new tab, as the note or icon next to the link says, and the dialog still has everything that was entered. |
| AC-ADD-47 | ADD-58 | Given a list with the folders "Lid rack" and "Hook", then the row of "Lid rack" says that it seems to be in the library and is not ticked, and "Hook" is ticked. When "Import selected folders" is chosen, then only "Hook" is imported. When "Lid rack" is ticked, it is imported without a question. |
| AC-ADD-48 | ADD-26, ADD-54 | Given "Lid rack" is a member of the group "Shelf", then it is found all the same. Given a folder that becomes a group with a member "Lid rack", then the question names "Lid rack". |
| AC-ADD-49 | ADD-55 | Given seven models with the same source link, then the question names five and says "and 2 more". |
| AC-ADD-50 | ADD-26 | Given a new model that shares nothing with those in the library, then it is added without a question. |

ZIP archives:

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-ADD-51 | ADD-31, ADD-63, ADD-64, ADD-65 | Given `Home/Hook.zip` in Downloads with `hook.stl` and `photo.jpg`, when it is chosen in "Add folder / archive", then the dialog proposes "Hook" in Home. When the user confirms, then the library has the model "Hook" with these two files and no archive, and `Hook.zip` is unchanged. |
| AC-ADD-52 | ADD-63 | Given `download-123.zip` with only the folder `Hook/`, then the title is "Hook". |
| AC-ADD-53 | ADD-31 | Given an archive with `Knight/` and `Dragon/`, each with an STL file, then both are listed as for a folder. Given one with `box.3mf` and `Lid/lid.stl`, then the dialog asks "What is this folder?". |
| AC-ADD-54 | ADD-31, ADD-55 | Given the library has "Hook" with the same `hook.stl`, then the usual question comes before it is added. |
| AC-ADD-55 | ADD-62 | When "Choose ..." is used in "Add folder / archive", then ZIP files are shown and can be chosen. Where the library folder is chosen, they are not shown. |
| AC-ADD-56 | ADD-66 | After an import, after another folder was chosen, and after quitting in between and starting again, nothing unpacked is left. |
| AC-ADD-57 | ADD-67 | Given a damaged archive, one with a password and one that needs more room than there is, then each is refused with its own reason, the path stays in the field, and nothing unpacked is left. |
| AC-ADD-58 | ADD-68 | Given an archive with `../../evil.stl`, `a:b.stl`, `part.stl` and `Part.stl`, then nothing is written outside the folder for unpacking, and the last three become `a-b.stl`, `part.stl` and `Part (2).stl`. |
| AC-ADD-59 | ADD-69 | Given files from 2001 in the archive, then those in the library are from 2001, too. |
| AC-ADD-60 | ADD-64, ADD-65 | Given `more.zip` in the model "Hook" in Home / Kitchen, when it is chosen in "Add folder / archive", then Home / Kitchen is proposed, and afterwards `more.zip` is still in "Hook". |
| AC-ADD-61 | ADD-70 | Given only `Hook.zip` is chosen in "Add model", then it is refused with a link to "Add folder / archive". With `hook.stl`, both are copied. When `Hook.zip` is added in "Edit files" of a model, then it is copied as it is. |
| AC-ADD-62 | ADD-71 | Given an archive with 600 MB when unpacked, when it is chosen, then nothing is unpacked, and the dialog names this size and the free room. After "Unpack", everything goes on as usual; after "Cancel", nothing is left. An archive with 400 MB is unpacked at once. |

Details from the files of a download:

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-ADD-63 | RDM-01, RDM-02, RDM-04 | Given "Pen Tray" with `README.txt` "Pen Tray by Maker Max on Thingiverse: https://www.thingiverse.com/thing:1", "Summary:", "A tray for pens. It has two parts." and `LICENSE.txt` "... licensed under Creative Commons - Attribution", when it is added, then creator, source link and license are filled, and the description is "A tray for pens." and, on a new line, "(from README.txt)". |
| AC-ADD-64 | RDM-01 | Given a PDF of Printables, also with another name, then creator, link of the model and "CC BY-NC-SA 4.0" are found. |
| AC-ADD-65 | RDM-01, RDM-09 | Given a 3MF file of MakerWorld, then creator and license are found, and the source link is `https://makerworld.com`. Given a 3MF file without the entries of MakerWorld, then nothing is found. |
| AC-ADD-66 | RDM-02, RDM-05 | Given a folder with such a PDF, when it is added with "Add model", with "Add folder / archive" or by a rescan, then the fields are filled. Given the folder has a record with the creator "Max", then this stays. |
| AC-ADD-67 | RDM-01 | Given the title "Tray by the window", then the creator is what follows the last " by ". |
| AC-ADD-68 | RDM-06 | Given two 3MF files of MakerWorld with different creators and the same license, then the creator stays empty, and the license is filled. |
| AC-ADD-69 | RDM-07 | Given another PDF, a damaged PDF, a README with other text or the link `javascript:alert(1)`, then nothing is found there, and the model is added as usual. |
| AC-ADD-70 | RDM-03 | Given a model of the library with empty fields and a PDF of Printables, when 3D Butler is started, the library is rescanned or a file is added to the model, then its record is unchanged. |
| AC-ADD-71 | RDM-10 | Given a model from MakerWorld in the library, when another one from there is added, then there is no question whether it is in the library already. Given a model with the link of a PDF of Printables in the library, when a folder with the same PDF is added, then the question names it. |
| AC-ADD-72 | RDM-11 | Given a folder `77-pen-tray_model_files` with `tray.stl` and a PDF of Printables with the title "Pen Tray (with a Lid)", when it is chosen in "Add folder / archive", also as a ZIP archive, or its files are chosen or dropped in "Add model", then the title field shows "Pen Tray (with a Lid)", and the model gets this title. In the list, the row has it as well. A title that the user has typed stays, and so does that of a record. |
| AC-ADD-73 | RDM-12 | Given a folder "Pen Tray" with `README.txt`, `LICENSE.txt`, `images/` and `files/tray.stl`, when it is imported, also as a ZIP archive or as several models, or is adopted by a rescan, then the model has the creator, source link, license and description of these files. Given the folder is called `parts` instead of `files`, then it has none of them. |
| AC-ADD-74 | RDM-11, RDM-13, RDM-14 | Given a 3MF file of MakerWorld with the title "Pen Tray V2", the license "MakerWorld Exclusive License" and a description with the heading "About" and the text "A tray for pens.", when it is chosen in "Add model" or its folder in "Add folder / archive", then the title field shows "Pen Tray V2", and the model gets this license and the description "A tray for pens." Given the license `BY-NC-SA`, then it gets "CC BY-NC-SA". |

Category from the PDF of Printables; in all of them, the PDF names "Household > Kitchen", unless stated otherwise:

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-ADD-75 | PCA-02, PCA-04 | Given the category "Home / Kitchen" in the library, when a folder with the PDF lies directly in "Downloads" and is chosen in "Add folder / archive", or its files are chosen in "Add model", then the category field shows "Home / Kitchen". The same goes for "home / KITCHEN". |
| AC-ADD-76 | PCA-02 | Given "Home / Kitchen" and "Household / Kitchen", then "Household / Kitchen" is proposed. |
| AC-ADD-77 | PCA-02, PCA-03 | Given "Home / Kitchen" and "Garden / Kitchen", or no category "Kitchen", then "Household / Kitchen" is proposed, and the line below the field names the levels that are new. |
| AC-ADD-78 | PCA-05 | Given the folder `Garage/Shelves/pot-lid-holder` with the PDF, then "Garage / Shelves" is proposed, also if "Home / Kitchen" exists. |
| AC-ADD-79 | PCA-04 | Given a category that the user has typed or emptied, when the preview is shown again or other files are chosen, then it stays. |
| AC-ADD-80 | PCA-06 | Given a list with a folder with the PDF directly in the chosen one, then its category is "Home / Kitchen" if the library has this, and empty if it has no category "Kitchen". Given the same folder in `Garage/`, then it is "Garage". |
| AC-ADD-81 | PCA-01 | Given a PDF without a category, or two PDFs with different ones, then the proposal is as without a PDF. |
| AC-ADD-82 | PCA-07 | Given a folder with the PDF at the top level of the library, when it is adopted by a rescan, then it stays where it is, without a category. |

Downloads from Thingiverse with their folders; all start from the folder `Pen Tray - 123` with `README.txt` (title "Pen Tray"), `LICENSE.txt`,
`files/tray.stl`, `files/lid.stl` and `images/1.jpg`:

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-ADD-83 | TDL-01 to TDL-05 | When it is chosen in "Add folder / archive", also as a ZIP archive, then a single model with the title "Pen Tray" is shown. When it is imported, then the folder of the model has `tray.stl`, `lid.stl`, `README.txt`, `LICENSE.txt` and `images/1.jpg`, and no folder `files`. Creator, source link, license and description are filled (RDM-01), and the source is unchanged. |
| AC-ADD-84 | TDL-02 | When the folder above it is chosen, then the list has one row for it, without a category made of its name. |
| AC-ADD-85 | TDL-03 | Given there is no `README.txt`, then the title is "Pen Tray - 123". |
| AC-ADD-86 | TDL-06 | When it is imported as several models, then "tray" and "lid" have the creator and license, and the row names what is not imported. |
| AC-ADD-87 | TDL-07 | Given it lies in the library, when it is rescanned, then there is one model "Pen Tray - 123" with all files where they were, and no problem is reported for its folders. |
| AC-ADD-88 | TDL-04 | Given `files/README.txt` as well, then both are imported, and one of them has a number in its name. |
| AC-ADD-89 | TDL-06 | Given `files/Lids/round.stl` as well, when it is imported as several models, then "Lids" has the creator, too, and lies in the same category as "tray". |
| AC-ADD-90 | TDL-07 | Given a folder in the library with only the ZIP archive of the download, then the page says that the folder becomes a model, and after "Unpack" it is one. |
| AC-ADD-91 | TDL-01 | Given two such downloads in one folder, when this is imported as one group, then both are members, without a folder `files`. Given two archives of such downloads in a folder in the library, then it can become a group of both (ZIP-13). |

## Technical notes

- An archive is unpacked into the folder for data that can be made again (LIB-09). From then on, the code for folders does the work.
  While it is imported, an archive therefore needs its room twice: once there and once in the library.
- The title and the category cannot be read from the path of the unpacked copy, only from that of the archive.
- Whether an archive has model files, a password or too much in it is known from its list of files, before anything is unpacked.
- 500 MB take about two seconds to unpack on a current computer (measured: 285 MB per second). Below that, a question would only be
  in the way.
- Python's `extractall` keeps all files inside the target folder (checked with `../` and absolute paths), but it neither keeps dates nor
  replaces characters. So the files are written one by one.
- Characters in a category of Printables that are not possible in a folder name are replaced as in any title (LIB-05). A "/" in a name does not
  become another level.
- PDFs are read with the library pypdf (BSD license, only Python). Files from outside are not trusted: only files up to a fixed size are
  read, and every error counts as "nothing found" (RDM-07).
- When a folder becomes several models, a README, license file or PDF counts for each of them, as a link file does (ADD-06), and a 3MF
  file only for its own model.
- If a folder brings a record along, this counts instead of its files, as it does for link files (CLN-17).
- What is found depends on the form that the websites use today. If they change it, nothing is found any more, but nothing wrong is entered.

### What the files of a download look like

Seen in several downloads of each website (2026-12-30):

| Website | File | Creator | Source link | License | First sentence |
|---------|------|---------|-------------|---------|----------------|
| Thingiverse | `README.txt`, `LICENSE.txt` | yes | yes | yes, without version | after "Summary:", often missing |
| Printables | PDF with the title "Printables PDF" | yes | yes, behind "VIEW IN BROWSER" | yes, as a link to the text of the license | below "Summary" |
| MakerWorld | in the 3MF file itself | yes | no, only an internal number | yes | in the description, partly behind an advertisement of the creator |

- **Thingiverse:** The first line of `README.txt` is `<title> by <creator> on Thingiverse: <link>`. `LICENSE.txt` is
  `This thing was created by Thingiverse user <creator>, and is licensed under <license>`, with the long name, which 3D Butler recognizes (LCS-05).
  Both lie next to two folders, `files` with the model files and `images` with pictures (ZIP archive of 2027-01-01, checked). Where they lie next to the
  model files, the user has probably tidied the download by hand (user, 2027-01-01); they are read there, too.
- **Printables:** The file is called `<number>-<title>-<long code>.pdf`, but is recognized by its title in the file, also after renaming.
  The category is the line below the summary, e.g. `Seasonal designs > Winter & Christmas & New Year's`, always with two levels and never broken into
  two lines in the files at hand (2027-01-01). Creator and title are above "VIEW IN BROWSER". Links lead to the page of the model and to the license, e.g.
  `http://creativecommons.org/licenses/by-nc-sa/4.0/`; for CC0 it is `https://creativecommons.org/share-your-work/public-domain/cc0/`.
- **MakerWorld:** The entries `Title`, `Designer`, `License` and `Description` are in the `metadata` of the 3MF file. They stay when a slicer saves the file.
  A file counts as one of MakerWorld if it names the creator and their account (`DesignerUserId`); slicers write these entries, too, but leave at least one
  of them empty (seen in 98 files, 2026-12-31).
  Its ZIP archives of STL files hold nothing but these (checked by the user, 2026-12-31).

To verify: what `files` of Thingiverse looks like if the creator has uploaded an archive or other files than models, how the PDF of Printables shows other licenses than Creative Commons, and whether every PDF has a category.

## Decisions

- **Adding always copies.** The user decides what happens to the originals.
- **Only the rescan button adopts folders,** so that nothing is written while the user is still sorting files.
- **"Add folder / archive" does not offer to split a clear folder with several model files.** In the list it does, where opening
  every model afterwards would take long.
- **Quitting from the Dock and closing the window do not ask** during an import, as they never do; no half-copied model
  stays in the library.
- **No folder can be dropped on "Add folder / archive":** the browser hands over the files, but not the path.
- **One file in common is enough for the warning,** and so is a link or a title (user, 2026-12-28). A question too many costs a
  click; a missed duplicate costs tidying up later.
- **The contents of files are not compared.** That would take long with large files. A model with other file names, another
  title and no link is therefore not found (ADD-59, see `specs/deferred.md`).
- **An archive is not kept in the library** (Q-490, user, 2026-12-30): it would double the room, and the original is still where it was.
- **An archive is treated like a folder** (Q-491), with no rules of its own. Whoever knows one import knows the other.
- **Only "Add folder / archive" takes archives** (Q-492). There, 3D Butler gets the path; in "Add model", the browser would first have to
  send a copy of an archive that can have several GB.
- **The hint about the name of the folder (DLG-33) stays beside the warning.** It appears while typing; the question comes
  afterwards.

- **"Add model" only asks for files, title and category** (user, 2027-01-01). What the files say is filled in without being shown, as in
  "Add folder / archive"; everything can be changed on the page of the model.
- **Details from files are filled in without asking, but only for new models** (user, 2026-12-31, Q-534). The name of the file at the end of the
  description shows where it comes from.
- **The title in the files of a download becomes the title** (user, 2026-12-31), since folders of Printables have technical names.
- **MakerWorld gets its website as source link** (user, 2026-12-31, Q-538). It says where the model is from and gives the button of the Standard
  Digital File License its initial (LCS-12).
- **Categories of the library come before that in the PDF** (user, 2026-12-31, Q-542). Taken over literally, "Household" would soon stand next to
  "Home". Of five models with such a PDF that were sorted already, this finds the right category for three.
- **In a list, only existing categories are proposed** (user, 2026-12-31, Q-543), since the category of a single row cannot be corrected there.
- **The folders above a download win against the PDF** (user, 2026-12-31, Q-544): a folder was chosen on purpose. A folder such as "New stuff"
  wins as well; this is accepted.

- **A download from Thingiverse is tidied when it is imported** (user, 2027-01-01, Q-546, Q-547): the content of `files` goes directly into the folder of the
  model, as the user did it by hand before, and the pictures into `images`, so that they do not mix with the model files. In the library, nothing is
  moved (Q-548).
- **The title in the README only counts for a download with these folders** (Q-545). Where the README lies next to the model files, the user has probably
  tidied the folder by hand.

## Out of scope

- A table that translates the categories of Printables into those of the user, categories from Thingiverse and MakerWorld (none were seen in
  their files), and changing the category of a single row in the list.
- Models called "files" that were imported from such a download before, and downloads of other websites with folders of their own.
- Showing the whole text of a README; "Open" does this (Q-532). The complete legal text of a license (Q-535), the tags of Printables as keywords.
- Filling the fields of models that are in the library already.
- A warning about folders that a rescan adopts, since they are in the library already (user, 2026-12-28), about duplicates among
  the models of the library or the folders of one list, and when files are added to a model.
- ZIP archives inside a chosen folder or in another archive (Q-523): they are treated as other files. Unpacking those that are in the
  library already: area "Sorting out folders", ZIP-10 to ZIP-22.
- Asking for the password of an archive. Other formats, e.g. 7z and RAR (Q-237).
- Dropping files elsewhere on the window (ADD-30, see `specs/deferred.md`).
- Moving instead of copying, watching folders, importing from the internet.

## Open questions

None. Q-424 to Q-432 (2026-12-26), Q-487 to Q-489 and Q-504 to Q-506 (2026-12-28), Q-490 to Q-492 and Q-522 to Q-524 (2026-12-30), Q-532 to Q-538 and Q-541 to Q-548 (2026-12-30 to 2027-01-01) were answered by the user; see `specs/open-questions.md`.
