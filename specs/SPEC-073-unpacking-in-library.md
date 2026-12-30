# SPEC-073: Unpacking ZIP archives in the library

- Status: In Review; roadmap step 27c (user, 2026-12-30). Q-526 and Q-527 are open
- Owner: (user)
- Based on: what a folder is (`areas/folder-kinds.md`)
- Related: areas "Sorting out folders" (CLN-01 to CLN-08, ADD-50, FIX-01, FIX-04, FIX-05), "Adding and importing" (ADD-63, ADD-67 to ADD-69), "File types" (OTH-05, ZIP-05, ZIP-07),
  "Library, records and deleting" (LIB-12, LIB-16, TRS-01)

## Purpose

Some folders in a library only hold ZIP archives, e.g. one for each figure of a set. They are no models (OTH-05), so 3D Butler only
reports them as folders with other files. They should become what they would be if each archive were a folder, e.g. a group. Every
model needs a folder of its own for its record, so the archives have to be unpacked first. The same goes for single archives that lie next to
models.

## User story

As a maker whose library has folders full of downloaded archives, I want 3D Butler to unpack them and ask me what they are, so that I need
not unpack each one by hand.

## Terms

- **Folder of archives:** a folder without a record that is no part of a model, has no model files at any depth, and has at least one ZIP
  archive directly in it that 3D Butler can unpack and that holds a model file. Other files in it do not matter.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| ZIP-10 | A folder of archives is unclear. It is counted, listed and asked about like the others (CLN-01, CLN-02), and is no longer reported as a folder with other files only. | Must |
| ZIP-11 | Its page says that the folder only has ZIP archives. A table names each with the number of its files and the room it needs when unpacked. Below it is the room needed in total and the free room. | Must |
| ZIP-12 | **One archive:** its content goes directly into the folder, so that the folder becomes the model. The button is "Unpack". If the content is unclear, 3D Butler asks what the folder is right afterwards; if it holds several folders with models, the folder becomes a level of a category. The page says beforehand which of these will happen. | Must |
| ZIP-13 | **Several archives:** each row of the table has a tick, set at first. Only the ticked archives are unpacked, so it can also be a single one; the others stay as they are. Each unpacked one gets a folder of its own in the folder, named as in ADD-63. The page offers the answers of CLN-10, with nothing preselected, and carries out the chosen one after unpacking. "A group" is only offered if every ticked archive then has model files directly in its folder. Without a tick, nothing can be confirmed except ZIP-14. | Must |
| ZIP-14 | "Ignore and don't ask again" (CLN-06) is offered as well. Nothing is unpacked before the user confirms an answer. | Must |
| ZIP-15 | Unpacking and the answer happen completely or not at all (CLN-08). If something fails or there is too little room, nothing in the folder has changed, and the reason is shown. While the archives are unpacked, the page says so. | Must |
| ZIP-16 | An archive that is damaged, has a password, cannot be read or has no model file stays as it is, and the page names it with the reason. | Must |
| ZIP-17 | ADD-68, ADD-69 and ZIP-07 hold here, too. If there is a file or folder of the same name already, the new one gets a number. | Must |
| ZIP-18 | The user can choose "Delete the unpacked archives for good". This is not ticked at first. The archives are deleted last, and only those that were unpacked; if this fails, the message names those that are still there. Archives that stay are other files. | Must |
| ZIP-19 | **Archives next to models:** for ZIP archives that are reported as files that belong to no model (ADD-50), in a level of a category or in the library folder, the list of problems offers "Unpack archive", or e.g. "Unpack 2 archives". The question before that names the archives and the new folders, the room needed and the free room, and has the choice of ZIP-18. If there are several, each has a tick as in ZIP-13. Each archive gets a folder of its own, as in ZIP-13, which becomes a model, or is asked about if it is unclear (FIX-05). ZIP-15 to ZIP-17 hold here, too. | Must |

## Acceptance criteria

- **AC-1** (ZIP-10, ZIP-14): Given `Set/` with `Knight.zip` and `Dragon.zip`, each with an STL file, when the library is rescanned, then the overview
  says that 3D Butler is not sure about 1 folder, `Set` is not among the problems, and nothing in it has changed.
- **AC-2** (ZIP-13): When "A group" is chosen for `Set/`, then the group "Set" has the members "Knight" and "Dragon" with their files. When "Several
  unrelated models" is chosen, then they are two models in the category Set; with "One model", "Set" has the parts "Knight" and "Dragon".
- **AC-3** (ZIP-12): Given `Hook/` with only `download-123.zip`, in which there is `Hook v2/hook.stl`, when "Unpack" is chosen, then "Hook" is a model
  with `hook.stl` directly in its folder.
- **AC-4** (ZIP-12): Given the single archive holds `box.3mf` and `Lid/lid.stl`, then the page says that a question will follow, and after unpacking,
  "What is this folder?" is asked.
- **AC-5** (ZIP-13): Given one of several archives holds `A/a.stl` and `B/b.stl`, then "A group" is not offered.
- **AC-6** (ZIP-16): Given `Set/` also has a damaged archive and `photos.zip` without a model file, then both are named with their reason, and they are
  still there afterwards. Given a folder has only such archives, then it is reported as a folder with other files only, as before.
- **AC-7** (ZIP-15): Given the disk is full while the second archive is unpacked, then `Set/` is as before, and the reason is shown.
- **AC-8** (ZIP-15): Given an archive was replaced after the page was opened, then nothing is done, and the folder is shown again.
- **AC-9** (ZIP-17): Given `Set/` has `Knight.zip` and a folder `Knight/` with a PDF file, then the archive is unpacked into `Knight (2)/`.
- **AC-10** (ZIP-11): The page names the archives, the number of their files, the room they need and the free room.
- **AC-11** (ZIP-18): Given `Set/` also has a damaged archive, when "Delete the unpacked archives for good" is ticked and "A group" is chosen, then
  `Knight.zip` and `Dragon.zip` are gone, and the damaged one is still there. Without the tick, all are still there.
- **AC-12** (ZIP-13, ZIP-18): Given only `Knight.zip` is ticked, when "Several unrelated models" is chosen, then "Knight" is a model in the
  category Set, and `Dragon.zip` is still there, also if "Delete the unpacked archives for good" was ticked. The list of problems then offers to unpack
  `Dragon.zip` (ZIP-19). When "A group" is chosen instead, then "Knight" is the only member, and `Dragon.zip` is a file of the group.
- **AC-13** (ZIP-19): Given the category Figures with the model "Knight", `Dragon.zip` and `notes.txt`, then the list of problems offers "Unpack
  archive". When this is confirmed, then "Dragon" is a model in Figures, "Knight" is unchanged, and `notes.txt` is still reported. When it is
  cancelled, nothing has changed. The same goes for `Dragon.zip` directly in the library folder.

## Technical notes

- What is in an archive is known from its list of files (ZIP-06), so a rescan does not become noticeably slower, and the answers can be
  worked out before anything is unpacked.
- The archives are unpacked into a hidden folder in the library folder, as in ADD-45, and moved into place at the end. So a rescan does not see
  half-unpacked models.

## Out of scope

- A button "Unpack" on the page of a model or group (Q-524, user, 2026-12-30): see UNP-01 in `deferred.md`.
- Choosing a folder of archives in "Add folder / archive" (Q-523). It is refused as one without model files, as before.
- Archives in archives, and 7z and RAR files.

## Decisions

- **The archives stay unless the user says otherwise** (Q-525, user, 2026-12-30), since 3D Butler has no trash: what it deletes is gone for
  good.
- **Archives next to models are unpacked from the list of problems** (Q-526). Nobody should have to look for a folder of their own library
  in "Add folder / archive".

## Open questions

| ID | Question | Proposal |
|----|----------|----------|
| Q-526 | ZIP archives next to models, i.e. in a folder that is a level of a category already, or directly in the library folder: how are they unpacked? | From the list of problems, where they are reported already, as with "Create model folder" (FIX-01): see ZIP-19. The first proposal, "Add folder / archive", was turned down (user, 2026-12-30): people would have to browse into their own library. |
| Q-527 | Archives that were not chosen stay in the folder. If it became a group or a model, they are in the file table of its page. Can they be unpacked there later? | Yes, with "Unpack" in the row of the archive, after a question as in ZIP-19. In a model, the content goes into a sub-folder with the name of the archive, as parts. In a group, it goes into a folder of its own that becomes a member, or is asked about if it is unclear. This brings back the button that was put aside (Q-524, UNP-01), since "Open" unpacks only on macOS. |
