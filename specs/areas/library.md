# Library, records and deleting

- Status: Implemented (approved by the user 2026-12-26; its corrections are in version 1.4.0)
- Replaces: SPEC-001, SPEC-002, SPEC-029, SPEC-059, except what `id-map.md` assigns to other areas
- Related: categories, groups, file and part names, adding and importing, sorting out folders, settings

## Purpose

All models lie as plain files in one folder of the user's choice. What 3D Butler knows about them lies next to them, in
readable files. So the collection can be used, moved and backed up without 3D Butler.

## Terms

```
<library folder>/
  Home/                      level of a category
    Kitchen/                 level of a category
      Lid rack/              model folder
        3dbutler.json        record
        Lid rack.stl
        Supported/           sub-folder of the model
          Lid rack.stl
    Shelf system/            group folder
      3dbutler-group.json    group record
      Bracket/               model folder of a member
```

- **Record:** the file `3dbutler.json` with what the user and 3D Butler noted about a model. A group has a group record,
  `3dbutler-group.json` (area "Groups").
- **Rescan:** reading the whole library again, started by the user with the button in the top bar.

## Requirements

### The library folder

| ID | Requirement | Priority |
|----|-------------|----------|
| LIB-01 | All models lie in one library folder, which is chosen in the settings. | Must |
| LIB-02 | Every model has a folder of its own, directly in the library folder, in a level of a category or in a group folder. | Must |
| SUB-01 | A model consists of the files in its folder and in all sub-folders, at any depth. Sub-folders with a record or group record of their own do not belong to it. | Must |
| LIB-13 | A model folder contains no other model or group. If one is found, the inner one is not shown, and the user is asked or told about it (area "Sorting out folders"). | Must |
| LIB-18 | Hidden files and folders (names starting with ".") and system files (`.DS_Store`, `Thumbs.db`, `desktop.ini`) are ignored everywhere. | Must |
| LIB-06 | 3D Butler needs nothing but the library folder to know all models: it can be moved, copied or restored from a backup. | Must |
| LIB-10 | Changes made with other programs (files added, renamed or deleted, folders moved) are taken over at the next rescan. A model is recognised by the ID in its record, wherever its folder is. | Must |
| LIB-11 | If the library folder cannot be reached or read, at the start or later, e.g. because a drive is not connected, 3D Butler says so on every page that needs it, offers to try again or to change the setting, and changes nothing. It never creates a missing library folder by itself. | Must |

### What 3D Butler writes

| ID | Requirement | Priority |
|----|-------------|----------|
| LIB-12 | Starting, looking around and closing change nothing in the library. Files are only added, renamed, moved or deleted when the user asks for it. A rescan writes no more than records for new models, part names for files in sub-folders, and removes empty groups. On the first start, an empty library folder gets a sample model (area "Guidance"). | Must |
| LIB-04 | In the library, 3D Butler keeps its own data in three kinds of visible, readable files: records, group records and `3dbutler-ignore.json`, which notes what the user wants ignored or kept separate (area "What a folder is"). They are the only source of this data. | Must |
| LIB-09 | Thumbnails and other data that can be made again are kept outside the library. | Must |
| LIB-05 | A folder or file named after a title gets the title as typed. Characters that are not allowed on macOS, Windows or Linux (`/ \ : * ? " < > \|` and control characters) become "-", spaces and dots at the start and end are left out, and names reserved on Windows (e.g. `CON`) get a "_" at the end. If the folder for a new model or group exists already, " (2)", " (3)" and so on is added. | Must |
| LIB-16 | Renaming and moving happen completely or not at all. If something of that name is already at the target (ignoring case), nothing is changed. If a step fails, the steps before it are undone. The user is told the reason. | Must |
| LIB-19 | Folders that become empty through a move, rename or deletion in 3D Butler are deleted, upwards as far as they are empty, but never the library folder. A folder that holds only system files counts as empty; any other file keeps it. If this fails, the action still counts as done, and the folder is reported as empty at the next rescan. | Must |

### The record of a model

| Field | Meaning |
|-------|---------|
| `schema_version` | Version of the format, now 1 |
| `id` | Unique ID; never changes |
| `title` | Name of the model; required |
| `description` | Free text |
| `keywords` | List of keywords |
| `source_urls` | Links to where the model comes from |
| `creator_name`, `license` | As entered by the user |
| `preview_file` | The file chosen for the thumbnail; none means automatic |
| `file_info` | Per file: its part name |
| `created_at`, `updated_at` | Set by 3D Butler |

Files are named by their path in the model folder, with "/" on every system (`Supported/Lid rack.stl`). The category is
not in the record (CAT-03).

| ID | Requirement | Priority |
|----|-------------|----------|
| MOD-01 | The record holds the fields above. | Must |
| MOD-02 | A model always has a title; an empty one is refused. Wherever a title or a creator is entered, or a title is proposed or taken over when adding and importing, spaces at the start and end are left out and several in a row become one. Titles in existing records stay until they are edited. | Must |
| MOD-03 | The ID is set when the record is made and never changes. | Must |
| MOD-05 | A record is replaced as a whole, so that a crash or a full disk never leaves a damaged one. | Must |
| MOD-06 | A record written by a newer version with another format is not read or changed; the user is told. | Must |
| MOD-07 | Fields that 3D Butler does not know are kept unchanged. | Should |
| MOD-09 | If a record was changed since the user opened it for editing, e.g. in another window or by hand, nothing is saved and the user is asked to load the page again. | Must |
| MOD-11 | A record that cannot be read, or that has a value of the wrong kind in a field, is reported with the reason and left as it is. All other models stay usable. | Must |

### Deleting

| ID | Requirement | Priority |
|----|-------------|----------|
| TRS-01 | A file of a model can be deleted, after a question that names it. Records cannot be deleted this way. Its part name goes with it; if it was the chosen thumbnail, the choice is automatic again. | Must |
| TRS-01b | If the file cannot be deleted, e.g. because another program uses it, nothing is changed and the reason is shown. | Must |
| TRS-02 | A model can be deleted with its folder and everything in it. The question before that names the model and its folder and says how many files of the model will be gone for good, and how many other files that 3D Butler does not show, e.g. ignored ones; hidden files, system files and records are not counted. Other models and groups in the folder are named. The question for a group does the same. | Must |
| TRS-05 | Instead, a model can be forgotten: its folder is ignored from then on, and nothing is deleted. It can be brought back in the settings, with everything in its record. | Must |
| TRS-02b | Afterwards, the overview is shown with a message that names the model. | Must |
| TRS-04 | If a folder cannot be deleted completely, the message lists the files that are left. What is already deleted cannot be restored. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-LIB-01 | LIB-01, LIB-02, LIB-04 | When a new model "Cable Clip" is added in the category Home, then `Home/Cable Clip/` holds its files and `3dbutler.json`. |
| AC-LIB-02 | LIB-05 | Given `Home/Cable Clip/`, when another "Cable Clip" is added in Home, then its folder is `Home/Cable Clip (2)/`. For the title `Box: 10/15`, the folder is `Box- 10-15`. |
| AC-LIB-03 | LIB-06 | Given a copy of the library in another place, when it is chosen as library folder, then all models are there with their details. |
| AC-LIB-04 | LIB-10 | Given a model folder is moved with the file manager, when the library is rescanned, then the model has the new category, and its details and the address of its page are unchanged. |
| AC-LIB-05 | LIB-11 | Given the library folder does not exist, when 3D Butler is started, then it names the folder and offers to try again or to change the setting; no folder is created. Given it disappears while 3D Butler is running, then the overview, a model page and a rescan give the same message; when it is back, "Try again" shows the models. |
| AC-LIB-06 | LIB-12 | Given a library with models, when 3D Butler is started, used without changes and closed, then no file in the library has changed. |
| AC-LIB-07 | LIB-16 | Given `Home/Storage/Lid rack/`, when another "Lid rack" is to be moved there, then nothing is changed and the message names the reason. |
| AC-LIB-08 | SUB-01, LIB-18 | Given `Dragon/` with a record, `dragon.stl`, `Base/Large/base.stl` and `.old/x.stl`, then the model has the files `dragon.stl` and `Base/Large/base.stl`. |
| AC-LIB-09 | LIB-19 | Given `Base/base.stl` is the only file in the sub-folder of a model, when it is deleted, then `Base/` is gone and the model folder stays. |
| AC-LIB-10 | MOD-02 | When the title is emptied and saved, then it is refused with a message. |
| AC-LIB-11 | MOD-05 | Given writing a record fails midway, then the record is as before. |
| AC-LIB-12 | MOD-07 | Given a record with the unknown field `"foo": 1`, when the model is edited, then the field is still there. |
| AC-LIB-13 | MOD-09 | Given a field is open for editing and the record is changed in another window, when the user saves, then the other change is kept and the user is told to load the page again. |
| AC-LIB-14 | MOD-06, MOD-11 | Given one record with the format version 99 one that is no valid JSON and one with a number among the keywords, then all three are reported with the reason, their files are unchanged, and the overview shows all other models. |
| AC-LIB-15 | TRS-01 | Given model "Shelf" with `old.stl` (part "old", chosen thumbnail) and `new.stl`, when `old.stl` is deleted, then the file and its part name are gone and the thumbnail is automatic. When the question is cancelled, nothing changes. |
| AC-LIB-16 | TRS-01b | Given deleting a file fails, then the file and the record are unchanged and the message names the reason. |
| AC-LIB-17 | TRS-02, TRS-02b, LIB-19 | Given "Lid rack" is the only model in `Home/Kitchen/`, when it is deleted, then the overview names it as deleted and `Home/Kitchen/` is gone. When the question is cancelled, nothing changes. |
| AC-LIB-20 | TRS-02 | Given "Shelf" with 2 files, an ignored file, an ignored folder with one file, and an inner folder with the model "Long variant" and 2 files, then the question says "2 files of this model and 4 other files that 3D Butler does not show" and names "Long variant". Without such content, it says nothing about other files. |
| AC-LIB-18 | TRS-05 | Given "Lid rack" with keywords, when it is forgotten, then all its files are still there, and it is not shown after a rescan either. After "Ask again" in the settings it is back with its keywords. |
| AC-LIB-19 | TRS-04 | Given one file of a model cannot be deleted, then the message names that file and the folder. |

## Decisions

- **The folders are the truth:** the library was a hand-made collection first and must stay one. 3D Butler keeps no
  database that could contradict it.
- **Deleting is for good,** not into the system's trash: that would need an additional package, and some drives have no
  trash. The question before it is the only safeguard.
- **One library** at a time.

## Out of scope

- Old versions of model files.
- Keeping several computers in step.

## Open questions

None. Q-398 to Q-400 were answered by the user (2026-12-26); see `specs/open-questions.md`.
