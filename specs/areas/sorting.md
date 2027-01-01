# Sorting out folders

- Status: Implemented (approved by the user 2026-12-26; the corrections of Q-433 to Q-439 are in version 1.4.4; unpacking ZIP archives in 1.5.4)
- Replaces: SPEC-041, SPEC-060, SPEC-073, ADD-07 of SPEC-004, and the questions of SPEC-050 about the library
- Based on: what a folder is (`folder-kinds.md`)
- Related: library, records and deleting (LIB-05, LIB-13, LIB-16, LIB-18); adding and importing (ADD-01, ADD-63, ADD-67 to ADD-69);
  file types (OTH-05, ZIP-05 to ZIP-07);
  groups (GRP-10, GRP-32); file and part names; keywords

## Purpose

People need 3D Butler most when their collection is unsorted. A rescan takes in the folders that are clear. 3D Butler asks
about those it cannot be sure of, reports what is wrong, and helps to split and combine models. It moves files only with
the consent of the user.

What a clear and an unclear folder is, what the answers mean and what happens to the details is defined in area "What a
folder is"; its terms are used here.

## Requirements

### The question "What is this folder?"

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-01 | A rescan leaves unclear folders as they are. The overview and the message after a rescan say how many there are, with a link to the questions. | Must |
| CLN-02 | The questions are asked one folder at a time. The page shows the folder, its files and sub-folders, why 3D Butler asks, and its place in the whole, e.g. "Folder 3 of 14". It offers "Show folder", "Later", which goes on to the next folder, and "Stop". What was not answered is asked again next time. | Must |
| CLN-03 | The answers are those of CLN-10, and "Ignore and don't ask again" (CLN-06). Each says what it does on the disk, and nothing happens before the user confirms one. No file is moved, except with "Several unrelated models": if there are model files directly in the folder, the page for splitting follows (SPL-02). Sub-folders stay where they are. | Must |
| CLN-20 | If details would be lost (CLN-07), another page names them first and asks for confirmation. | Must |
| CLN-12 | For models named after kinds of files, the question is "Do these belong together?", and the answers are "One model", which leads to the page for combining (CLN-28), "A group of related models" and "Keep them separate". Until it is answered, the models stay in the library. With "Keep them separate", nothing changes, and this is not asked again. | Must |
| CLN-08 | An answer is carried out completely or not at all, as in LIB-16. If the folder was changed after the page was opened, nothing is done, and the folder is shown again. | Must |

### Combining models

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-13 | The overview offers "Combine into one model" if it shows a level of a category, without any other filter, that holds nothing but models, at least two, directly in it. All of them are combined. | Should |
| CLN-28 | A page shows the result (CLN-31) before anything changes. Where the models differ in description, creator or license, the user chooses. No file is moved: the records of the models are replaced by one in the folder. | Must |

### Splitting a model

| ID | Requirement | Priority |
|----|-------------|----------|
| SPL-01 | The page of a model has "Split into models" if at least two models can be proposed (SPL-02). It is not offered for a member of a group, which cannot hold models (LIB-13). | Must |
| SPL-02 | A page proposes the models and their files, for the files directly in the folder. **By name:** files with the same name without extension belong together, and so does a file whose name continues that of another after a space, `_`, `-`, `.` or `(`. **By first word:** files whose names start with the same word belong together. Case is ignored. Other files go to the model whose name they share. "By name" comes first, and the user can switch. | Must |
| SPL-03 | The user can rename the models, combine selected ones, and move every file to another model or a new one. A name that is taken or cannot be the name of a folder is refused. Each model needs a model file. | Must |
| SPL-04 | The user chooses what happens to the folder. **Category:** it becomes a level with the new models. **Group:** it becomes a group with the new models as members, and what belongs to no model is its own; it takes over the details that a group can have (CLN-07). **Dissolve:** the models move up into the parent folder, and the folder is deleted. Preselected is the category. For an unclear folder, "group" is not offered, since it is an answer of its own. | Must |
| SPL-05 | Each new model gets a folder of its name (LIB-05). Its files are moved there and keep their names. Sub-folders stay, or move up as well when the folder is dissolved; those with model files become models at once, or are asked about if they are unclear. The details are taken over as in SPL-07. | Must |
| SPL-10 | Files that belong to no model are listed, and the user decides for each, or for all at once. With "category": leave it in the folder (preselected), copy it to every model, ignore it, or delete it for good; a model file can only be ignored. With "dissolve": copy it to every model (preselected) or delete it; every model file must belong to a model. | Must |
| SPL-14 | Dissolving is not offered if the folder has a sub-folder without model files, something ignored or hidden, or a sub-folder whose name is taken in the parent folder. The page says why. | Must |
| SPL-08 | Splitting happens completely or not at all, as in LIB-16. If a file was changed after the page was opened, nothing is done, and a new proposal is shown. Files are deleted last; if this fails, the message names those that are still there. | Must |
| SPL-09 | Afterwards, the overview shows the level with the new models, or the page of the new group is shown. For an unclear folder, the next question follows. | Must |

### Ignoring

| ID | Requirement | Priority |
|----|-------------|----------|
| CLN-33 | What is ignored (CLN-06) is neither shown, adopted nor reported. | Must |
| CLN-29 | The settings list the ignored files and folders, and the folders whose models are kept separate. "Ask again" takes an entry back. The message after ignoring says where to find the list. Without entries, there is no such section. | Must |

### Problems

| ID | Requirement | Priority |
|----|-------------|----------|
| ADD-07 | Whenever the library is read, 3D Butler reports what is wrong or cannot be shown, and changes nothing. The overview lists this below "… problems found while reading the library", grouped by reason. The list is open after a rescan and otherwise closed. | Must |
| ADD-50 | Reported are: folders that cannot be read, also one in a model, which is shown without these files; folders that are not adopted, since they have model files of their own next to models with a record, or lie in such a folder; a model that is not shown, since it lies in a folder with an unreadable record; a group in a group or model (GRP-12); folders in which no record could be written; records that cannot be read (MOD-11); a copy with the same ID as another model, which is not shown; groups without members; files that belong to no model; folders with other files only, unless ZIP-10 applies; empty folders; and names of folders that are not possible on all systems (LIB-05). | Must |
| FIX-06 | Each problem has "Show folder", which opens the folder in the file manager. | Must |
| FIX-01 | "Create model folder", or e.g. "Create 2 model folders", is offered for model files that lie in the library folder, or in a folder that already holds models. Files that belong together as in "By name" (SPL-02) are moved into a new folder of that name, which becomes a model. If there is one of this name, the new one gets a number. This happens completely or not at all, as in LIB-16. | Must |
| FIX-02 | "Delete folder" is offered for an empty folder. It is only deleted if there are no files in it except hidden files and system files, and no folders, not even hidden ones; otherwise the user is told why not. It is deleted for good. | Must |
| FIX-03 | "Delete all empty folders" does this for all of them, and names those that were not deleted. | Should |
| FIX-04 | Before FIX-01 to FIX-03, the user is asked, and the question names the new folders with their files, or the folders to delete. | Must |
| FIX-05 | Afterwards, the library is read again, and the list shows what is left. After a fix, an answer or "Ask again", new clear folders are adopted only in the folder it was about, or only the new folders themselves if that was the library folder. | Must |

### Unpacking ZIP archives

A **folder of archives** is a folder without a record that is no part of a model, has no model files at any depth, and has at least one ZIP
archive directly in it that 3D Butler can unpack and that holds a model file. Other files in it do not matter.

| ID | Requirement | Priority |
|----|-------------|----------|
| ZIP-10 | A folder of archives is unclear. It is counted, listed and asked about like the others (CLN-01, CLN-02), and is no longer reported as a folder with other files only. | Must |
| ZIP-11 | Its page says that the folder only has ZIP archives. A table names each with the number of its files and the room it needs when unpacked. Below it is the room needed in total and the free room. | Must |
| ZIP-12 | **One archive:** its content goes directly into the folder, so that the folder becomes the model. The button is "Unpack". If the content is unclear, 3D Butler asks what the folder is right afterwards; if it holds several folders with models, the folder becomes a level of a category, except for a download from Thingiverse, which becomes one model (TDL-07). The page says beforehand which of these will happen. This is meant if the folder has no other ZIP file. | Must |
| ZIP-13 | **Several archives:** each row of the table has a tick, set at first. Only the ticked archives are unpacked, so it can also be a single one; the others stay as they are. Each unpacked one gets a folder of its own in the folder, named as in ADD-63. The page offers the answers of CLN-10, in a group only "One model" (CLN-26), with nothing preselected, and carries out the chosen one after unpacking. "A group" is only offered if every ticked archive then has model files directly in its folder or is a download from Thingiverse (TDL-01). Without a tick, nothing can be confirmed except ZIP-14. | Must |
| ZIP-14 | "Ignore and don't ask again" (CLN-06) is offered as well. Nothing is unpacked before the user confirms an answer. | Must |
| ZIP-15 | Unpacking and the answer happen completely or not at all (CLN-08). If something fails or there is too little room, nothing in the folder has changed, and the reason is shown. While the archives are unpacked, the page says so. | Must |
| ZIP-16 | An archive that is damaged, has a password, cannot be read or has no model file stays as it is, and the page names it with the reason. | Must |
| ZIP-17 | ADD-68, ADD-69 and ZIP-07 hold here, too. If there is a file or folder of the same name already, the new one gets a number. Files of 3D Butler itself in an archive are left out, so that no model appears twice. | Must |
| ZIP-18 | The user can choose "Delete the unpacked archives for good". This is not ticked at first. The archives are deleted last, and only those that were unpacked; if this fails, the message names those that are still there. Archives that stay are other files, or ignored (ZIP-21). | Must |
| ZIP-19 | **Archives next to models:** for ZIP archives that are reported as files that belong to no model (ADD-50), in a level of a category or in the library folder, the list of problems offers "Unpack archive", or e.g. "Unpack 2 archives". If the folder also has loose model files next to its models, these come first (FIX-01), since nothing in it is adopted before. The question before that names the archives and the new folders, the room needed and the free room, and has the choice of ZIP-18. If there are several, each has a tick as in ZIP-13. Each archive gets a folder of its own, as in ZIP-13, which becomes a model, or is asked about if it is unclear (FIX-05). ZIP-15 to ZIP-17 hold here, too. | Must |
| ZIP-20 | **Archives of a model or group:** on their page, the row of a ZIP archive that can be unpacked has "Unpack", after a question as in ZIP-19. In a model, the content goes into a sub-folder named as in ZIP-13, as parts. In a group, an own archive gets such a folder, too, which becomes a member, always as one model (CLN-26); an archive of a member is unpacked in this member. ZIP-15 to ZIP-18 hold here, too. Afterwards, the page is shown again. | Must |
| ZIP-21 | An unpacked archive that stays in a level of a category or in the library folder is ignored from then on (CLN-06), since there is nothing left to do with it. The page says so before, and the message afterwards says where to change it (CLN-29). In the folder of a model or group, it stays one of its files. | Must |
| ZIP-22 | For ZIP archives that belong to no model, the list of problems also offers "Ignore archive", or e.g. "Ignore 2 archives", after a question that names them (FIX-04). This includes those that cannot be unpacked. They are ignored as files (CLN-06). | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-SRT-01 | CLN-01 | Given the four new folders of AC-FLD-01, when the library is rescanned, then "Lamp" and "Bundle" are adopted, and the overview says that 3D Butler is not sure about 2 folders. |
| AC-SRT-03 | CLN-02 | Given two unclear folders, when the user chooses "Later" and then "Stop", then nothing has changed, and both are asked about again. |
| AC-SRT-04 | CLN-03 | Given `Box/` of AC-FLD-04, when "One model" or "A group" is confirmed, then no file has moved, and there is one record in the folder. |
| AC-SRT-06 | CLN-03, SPL-05, SPL-09 | Given `Set/` with `a.stl`, `b.stl` and `Base/base.stl`, when "Several unrelated models" is chosen, then the page for splitting shows "a" and "b", and nothing has moved. After confirmation, "a", "b" and "Base" are models in the category Set. |
| AC-SRT-07 | CLN-20 | Given the models of AC-FLD-05, when "One model" is chosen, then the confirmation names "Lid"; when "A group" is chosen, it names the creator. |
| AC-SRT-08 | CLN-12, CLN-28 | Given `Dragon/` of AC-FLD-06, when "One model" and creator A are chosen, then "Dragon" is one model with creator A, and no file has moved. After "Keep them separate", nothing is asked again. |
| AC-SRT-09 | CLN-13 | Given the category Dragon with two models, then "Combine into one model" is offered. With a loose file in the folder, a group in it or a chosen keyword, it is not. |
| AC-SRT-10 | CLN-08 | Given writing the group record fails, then all records are as before, and the reason is shown. Given a file was added after the page was opened, then nothing is done, and the folder is shown again. |
| AC-SRT-11 | SPL-01, SPL-02 | Given "Bundle" with `goblin`, `goblin_supported`, `orc_body`, `orc_arm`, `knight` and `wizard` (`.stl`), then "By name" proposes goblin with 2 files, knight, orc_arm, orc_body and wizard, and "By first word" goblin, knight, orc and wizard. For a model with one name in two formats, and for a member of a group, "Split into models" is not offered. |
| AC-SRT-12 | SPL-03 | When orc_arm and orc_body are combined and named "Orc", then there is one model "Orc" with both files. A name that is used twice is refused. |
| AC-SRT-13 | SPL-04, SPL-05 | Given "Bundle" in Minis with a creator, when it is split into a category, then `Minis/Bundle/goblin/` holds both goblin files, "goblin" has this creator, and there is no model "Bundle". As a group, the group "Bundle" has the new models as members and `readme.txt` as its own file. |
| AC-SRT-14 | SPL-10, CLN-33 | Given `license.txt` is copied to every model, `offer.pdf` deleted and `notes.txt` ignored, then each model has `license.txt`, `offer.pdf` is gone, and `notes.txt` is still in the folder and not reported. |
| AC-SRT-15 | SPL-04, SPL-10 | Given `Minis/Bundle/` with `cat.stl`, `dog.stl` and `readme.txt`, when it is dissolved, then `Minis/cat/` and `Minis/dog/` are models with `readme.txt` each, and `Minis/Bundle/` is gone. Given `Minis/cat/` exists, then nothing is changed, and the message says so. |
| AC-SRT-16 | SPL-14 | Given "Bundle" has the sub-folder `images/` without model files, then dissolving is not offered, and the page names it. |
| AC-SRT-17 | SPL-08 | Given a file cannot be moved, then all files are in their old place, the record is unchanged, and the message names the file. |
| AC-SRT-18 | CLN-33, CLN-29 | Given an unclear folder is ignored, when the library is rescanned, then it is not mentioned any more. After "Ask again" in the settings, it is asked about. |
| AC-SRT-19 | ADD-07, ADD-50 | Given `Figures/` with the model "Knight", the loose `dragon.stl` and the new folder `Orc/orc.stl`, when the library is rescanned, then `Figures` and `Figures/Orc` are listed as not adopted, each with its reason, and nothing is changed. |
| AC-SRT-20 | FIX-06 | When "Show folder" is chosen for a problem, then the file manager opens this folder. If the folder is gone, this is not offered. |
| AC-SRT-21 | FIX-01, FIX-04, FIX-05 | Given `Dragon.stl`, `dragon.3mf`, `Dragon.txt`, `Castle.stl` and `notes.txt` in the library folder and an existing folder `Castle/`, when "Create 2 model folders" is confirmed, then `Dragon/` holds the three Dragon files, `Castle (2)/` holds `Castle.stl`, both are models, `Castle/` is unchanged, and `notes.txt` is still listed. |
| AC-SRT-22 | FIX-02, FIX-03 | Given three empty folders, one with a system file and one with a hidden folder, when "Delete all empty folders" is confirmed, then two are gone, and the message names the third. |
| AC-SRT-23 | FIX-04 | When the question before one of these actions is cancelled, then nothing is changed. |
| AC-SRT-24 | FIX-01 | Given the second of two files cannot be moved, then both are in their old place, there is no new folder, and the message names the file. |
| AC-SRT-25 | ADD-50 | Given `Lamp/images/` in a model and `Secret/` cannot be read, then all pages work, "Lamp" has its other files, and both folders are listed below "Cannot be read" with the reason. |
| AC-SRT-26 | FIX-01 | Given `goblin.stl`, `goblin_supported.stl` and `orc.stl` in the library folder, then "Create 2 model folders" is offered, and the question names both. |
| AC-SRT-27 | SPL-05 | Given "Bundle" of AC-FLD-07, when it is split, then "cat", "dog" and "Sub" are shown at once, without a rescan. |
| AC-SRT-30 | FIX-05 | Given the new folder `New/` with a model file, when an empty folder is deleted, a model folder is created, or a question about another folder is answered, then `New/` has no record; after "Rescan library", it has one. |
| AC-SRT-31 | ADD-50 | Given a record that cannot be read and a copied model folder, then the headings are "Details cannot be read" and "Not shown: a copy with the same ID as another model". |
| AC-SRT-32 | ZIP-10, ZIP-14 | Given `Set/` with `Knight.zip` and `Dragon.zip`, each with an STL file, when the library is rescanned, then the overview says that 3D Butler is not sure about 1 folder, `Set` is not among the problems, and nothing in it has changed. |
| AC-SRT-33 | ZIP-13 | When "A group" is chosen for `Set/`, then the group "Set" has the members "Knight" and "Dragon" with their files. When "Several unrelated models" is chosen, then they are two models in the category Set; with "One model", "Set" has the parts "Knight" and "Dragon". |
| AC-SRT-34 | ZIP-12 | Given `Hook/` with only `download-123.zip`, in which there is `Hook v2/hook.stl`, when "Unpack" is chosen, then "Hook" is a model with `hook.stl` directly in its folder. |
| AC-SRT-35 | ZIP-12 | Given the single archive holds `box.3mf` and `Lid/lid.stl`, then the page says that a question will follow, and after unpacking, "What is this folder?" is asked. |
| AC-SRT-36 | ZIP-13 | Given one of several archives holds `A/a.stl` and `B/b.stl`, then "A group" is not offered. |
| AC-SRT-37 | ZIP-16 | Given `Set/` also has a damaged archive and `photos.zip` without a model file, then both are named with their reason, and they are still there afterwards. Given a folder has only such archives, then it is reported as a folder with other files only, as before. |
| AC-SRT-38 | ZIP-15 | Given the disk is full while the second archive is unpacked, then `Set/` is as before, and the reason is shown. |
| AC-SRT-39 | ZIP-15 | Given an archive was replaced after the page was opened, then nothing is done, and the folder is shown again. |
| AC-SRT-40 | ZIP-17 | Given `Set/` has `Knight.zip` and a folder `Knight/` with a PDF file, then the archive is unpacked into `Knight (2)/`. |
| AC-SRT-41 | ZIP-11 | The page names the archives, the number of their files, the room they need and the free room. |
| AC-SRT-42 | ZIP-18 | Given `Set/` also has a damaged archive, when "Delete the unpacked archives for good" is ticked and "A group" is chosen, then `Knight.zip` and `Dragon.zip` are gone, and the damaged one is still there. Without the tick, all are still there. |
| AC-SRT-43 | ZIP-13, ZIP-18 | Given only `Knight.zip` is ticked, when "Several unrelated models" is chosen, then "Knight" is a model in the category Set, and `Dragon.zip` is still there, also if "Delete the unpacked archives for good" was ticked. The list of problems then offers to unpack `Dragon.zip` (ZIP-19). When "A group" is chosen instead, then "Knight" is the only member, and `Dragon.zip` is a file of the group. |
| AC-SRT-44 | ZIP-19 | Given the category Figures with the model "Knight", `Dragon.zip` and `notes.txt`, then the list of problems offers "Unpack archive". When this is confirmed, then "Dragon" is a model in Figures, "Knight" is unchanged, and `notes.txt` is still reported. When it is cancelled, nothing has changed. The same goes for `Dragon.zip` directly in the library folder. |
| AC-SRT-45 | ZIP-20 | Given the model "Hook" with `hook.stl` and `more.zip`, in which there is `peg.stl`, when "Unpack" is confirmed in the row of the archive, then "Hook" also has `more/peg.stl` with the part name "more", and its record is otherwise unchanged. Given the group of AC-SRT-43, when `Dragon.zip` is unpacked, then "Dragon" is a member, too. A damaged archive has no "Unpack". |
| AC-SRT-46 | ZIP-21 | Given the category of AC-SRT-44, when `Dragon.zip` is unpacked and stays, then it is no longer among the problems, and the settings list it as ignored. After "Ask again" there, it is offered again. The same goes for the archives of "Several unrelated models", but not for one that was not ticked. An archive that stays in a model or group is still in its file table. |
| AC-SRT-47 | ZIP-22 | Given a category with `Dragon.zip`, a damaged archive and `notes.txt`, when "Ignore 2 archives" is confirmed, then both archives are still there and no longer reported, and `notes.txt` still is. |

## Decisions

- **Light touch:** every file keeps its name and stays below the folder it was in. Only "Dissolve" moves files up, when the
  user chooses it.
- **Every folder is answered by itself.** One answer for many folders was dropped: a mistake would be too costly.
- **The archives stay unless the user says otherwise** (Q-525, user, 2026-12-30), since 3D Butler has no trash: what it deletes is gone for
  good.
- **Archives next to models are unpacked from the list of problems** (Q-526). Nobody should have to look for a folder of their own library
  in "Add folder / archive".
- **A tick per archive, not a button** (user, 2026-12-30), where the user also says what the folder is: one confirmation covers both.
- **"Unpack" in the file table** (Q-527, user, 2026-12-30), since "Open" hands the archive to the program of the system. On macOS, this unpacks it
  next to the archive; on Windows, it shows the content, and "Extract All" is one step more; on Linux, it depends on the desktop (to verify).
- **Unpacked archives are ignored, others can be** (Q-528, user, 2026-12-30). Otherwise the list of problems would offer them again and again.
- **Everything is unpacked into a hidden folder in the library first**, as in ADD-45, and moved into place at the end, so that a rescan
  never sees half of a model.

## Out of scope

- The same questions while importing: area "Adding and importing".
- Files in sub-folders when splitting; splitting a member of a group.
- Choosing a folder of archives in "Add folder / archive" (Q-523); archives in archives; 7z and RAR files.
- Undoing an answer; moving files between models.

## Open questions

None. Q-433 to Q-439 were answered by the user (2026-12-26); see `specs/open-questions.md`. Those about ZIP archives are
Q-525 to Q-528 (2026-12-30).
