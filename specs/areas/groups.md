# Groups

- Status: Draft
- Replaces: SPEC-014, SPEC-035, SPEC-043, except what `id-map.md` assigns to other areas
- Related: library, records and deleting; categories; file and part names; adding and importing; previews and thumbnails;
  overview; details pages and editing

## Purpose

Some models belong together: the parts of a project, a model and its add-ons, or a set of variants. In a group they stay
models of their own, but the overview shows them as one entry.

## Terms

```
Home/Shelf system/               group folder
  3dbutler-group.json            group record
  frame.3mf                      own file of the group
  Bracket/                       model folder of a member
    3dbutler.json                record of the member
    Bracket.stl
```

- **Group:** a folder with a group record.
- **Member:** a model whose folder lies directly in the group folder. Nothing else makes it a member.
- **Own files:** the files directly in the group folder, except the group record.

## Requirements

### What a group is

| ID | Requirement | Priority |
|----|-------------|----------|
| GRP-01 | A group consists of its members and, if there are any, own files. A group folder can be wherever a model folder can be, except in a group or model. It is not a level of a category (CAT-01); the members have the category of the group. | Must |
| GRP-20 | A member is an ordinary model: it has its own record with title, creator, license, source links and keywords, and its own page. | Must |
| GRP-09 | The group record holds `schema_version`, `id`, `title`, `description`, `preview_file` (the file chosen for the thumbnail, also one of a member), `file_info` (part names of the own files), `created_at` and `updated_at`, as in the record of a model. It says nothing about the members. MOD-02 to MOD-11 apply to it, too. While it cannot be read, the members are shown as models on their own. | Must |
| GRP-10 | Which models are members is decided by their place, at every rescan. A model folder moved into the group folder with the file manager becomes a member, and one moved out becomes a model on its own. A new folder with model files in a group folder becomes a member like any new model. | Must |
| GRP-12 | A group in a group or in a model is reported as a problem and not shown as a group; the models in it are shown as models on their own. A sub-folder of a group folder with other files only is reported, too; its files are not shown. The rest of the group is shown. | Must |
| GRP-26 | A group with neither members nor other content is removed, with the levels of the category that become empty (LIB-19): right after its last member or own file is moved or deleted in 3D Butler, otherwise at the next rescan, and the user is told. A group that has no members but other content stays and is reported as "Group without members". Such content can be own files, but also a member that was forgotten (TRS-05). | Must |

### Showing groups

| ID | Requirement | Priority |
|----|-------------|----------|
| GRP-04 | The overview shows a group as one card with the number of its members, which leads to its page, and no cards for the members. The card shows the keywords of the members. Search and filters find the group if it or one of its members matches. For sorting, the latest change of the group or a member counts. A group counts as one in all numbers of the overview; on the Keywords page, the members count. | Must |
| GRP-13 | The page of a group shows its title, category, description and own files, and the keywords of its members. Below, every member follows in alphabetical order, with a link to its page and with its files. Keywords, creator, license and source links are edited on the pages of the members. | Must |
| GRP-15 | The page of a member is that of a model. The top bar leads to its group. | Must |

### Forming and changing groups

| ID | Requirement | Priority |
|----|-------------|----------|
| MEM-08 | The page of a model has "Add to a group", for a member "Change group". Both ways, MEM-01 and MEM-02, are always shown there; if there is no other group, MEM-02 is disabled and the reason is given. The page of a group has no such action. | Must |
| MEM-01 | A model can start a new group, for which the user gives a title, proposed is that of the model. The group folder takes the place of the model folder, and the model is its first member, otherwise unchanged. If the model is a member, the new group is created next to its present one, which it leaves. There are no new groups without members. | Must |
| MEM-02 | A model can be moved into an existing group. Its folder is moved unchanged. | Must |
| MEM-03 | A member can be moved into another group or out of its group. It leaves the group when a category is chosen for it on its page (area "Categories"). | Must |
| MEM-05 | The page of a group has "Add model to this group". New models and imported folders are then created as members (area "Adding and importing"). | Must |
| MEM-06 | If the target has something of the same name (ignoring case), the move is refused and nothing is changed. The same applies to the folder of a new group. | Must |
| GRP-17 | When the category of a group is changed, its folder is moved with all members. The addresses of all pages stay the same. | Must |
| GRP-24 | If the chosen thumbnail of a group is a file of a member, it follows when the member or the file is renamed. | Must |
| MEM-07 | If the member leaves the group, the thumbnail is automatic again. | Should |

Renaming a group: LIB-14. Deleting a group: TRS-02.

### Own files

| ID | Requirement | Priority |
|----|-------------|----------|
| GRP-16 | "Edit files" on the page of a group is for its own files: adding, deleting, part names and "Tidy file names". The files of members are edited on their pages. | Must |
| GRP-32 | If the group has own model files, "Edit files" offers "Move own model files into member folders". Files with the same name, except for the extension and ignoring case, become one new member that is named after them; if there is a folder of this name already, the new one gets a number (LIB-05). Other files of the same name go along. Present members are never changed. | Must |
| GRP-33 | If only one member is created this way, the link files of the group go along and become its source links. All other files stay with the group. | Must |
| GRP-34 | Part names go along to the record of the new member. If one of the files is the chosen thumbnail of the group, it stays chosen. | Must |
| GRP-35 | Before that, the new members with their files and the files that stay are shown, and the user confirms or cancels. | Must |
| GRP-36 | If a file cannot be moved, the action stops there, and a message says what was done and what was not. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-GRP-01 | GRP-01, GRP-04 | Given the group "Droid7" in Toys / Miniatures with three members, then the overview shows one card "Droid7" with "3 members" in Toys / Miniatures and none for the members; "All models" counts 1. |
| AC-GRP-02 | GRP-04 | Given its member "Fitted Torso" with the keyword "robot", when the user searches for "torso" or filters by "robot", then the card "Droid7" is shown once. |
| AC-GRP-03 | GRP-04 | Given a member is changed, when the overview is sorted by date of change, then the group is first. |
| AC-GRP-04 | GRP-13, GRP-20 | Given "Droid7" with `droid7.3mf` and the members "Core" and "Gear Set", then its page lists `droid7.3mf`, then "Core" and "Gear Set" with their files and links to their pages. The creator of "Core" is only shown on the page of "Core". |
| AC-GRP-05 | GRP-13 | Given members with the keywords "wall" and "gift", then the page of the group shows both; they cannot be edited there. |
| AC-GRP-06 | GRP-10 | Given the folder of the member "Cloud" is moved from the group folder into the category Home, when the library is rescanned, then "Cloud" has a card of its own and the group has one member less. Moved back, it is a member again. |
| AC-GRP-07 | GRP-12 | Given a group folder in a group folder, when the library is rescanned, then the inner one is reported, and the outer group is shown with its members. The models of the inner one have cards of their own. |
| AC-GRP-08 | GRP-26 | Given a group with one member and no own files, when the member is deleted or moved to a category, then the group is gone and the page says so. Given the member was moved out with the file manager, then the next rescan removes the group and names it. |
| AC-GRP-09 | GRP-26 | Given a group with `droid7.3mf`, when its last member is deleted, then the group stays and is reported as "Group without members". When its last own file is deleted as well, it is gone. |
| AC-GRP-10 | GRP-15, LIB-14 | Given the member "Core", when it is renamed to "Core parts", then its folder is `Droid7/Core parts/`, and it is still a member. |
| AC-GRP-11 | LIB-14 | Given "Shelf" with `Shelf.stl` and two members, when it is renamed to "Slatwall Shelf", then its folder and own file are renamed, and folders and files of the members are not. |
| AC-GRP-12 | GRP-17 | When "Shelf" is moved to Workshop, then all its members are there too, and the addresses of their pages are the same. |
| AC-GRP-13 | GRP-17, MEM-06 | Given the target has a folder "shelf", then moving "Shelf" there is refused with the reason, and nothing is changed. |
| AC-GRP-14 | MEM-01 | Given "Lid rack" in Home / Kitchen, when it starts the group "Kitchen helpers", then `Home/Kitchen/Kitchen helpers/Lid rack/` holds its unchanged files and record. With the title "Lid rack", the group folder is `Home/Kitchen/Lid rack/` and the model folder `Home/Kitchen/Lid rack/Lid rack/`. |
| AC-GRP-15 | MEM-01, MEM-03 | Given the member "Cloud" of "Shelf" in Home, when it starts the group "Sky", then `Home/Sky/Cloud/` exists, and "Shelf" has one member less. |
| AC-GRP-16 | MEM-02, MEM-06 | Given "Hook" and the group "Shelf", when "Hook" is moved into "Shelf", then it is a member, and its page leads to "Shelf". Given `Shelf/hook/` exists, then nothing is moved and the message names it. |
| AC-GRP-17 | MEM-03 | Given the member "Cloud", when the category Workshop is chosen on its page, then its folder is `Workshop/Cloud/` and it is no longer a member. |
| AC-GRP-18 | MEM-05 | Given the page of "Shelf", when the user adds the model "Bin" there, then `Shelf/Bin/` holds its files and it is a member. |
| AC-GRP-19 | MEM-08 | Given a library without groups, then "Add to a group" shows "Move into existing group" disabled, with "There is no other group yet." |
| AC-GRP-20 | GRP-24, MEM-07 | Given `Cloud/cloud.stl` is the chosen thumbnail of "Shelf", when "Cloud" is renamed to "Cloud shelf", then the same file is still chosen. When it leaves the group, the thumbnail is automatic. |
| AC-GRP-21 | GRP-16 | Given a group with `frame.stl`, then "Edit files" lists only this file; a file added there is in the group folder. |
| AC-GRP-22 | GRP-32 to GRP-34 | Given a group with `droid7.3mf` (chosen thumbnail), `droid7.stl` ("body"), `droid7.txt`, `base.stl`, `notes.txt` and the member `base/`, when its model files are moved, then `droid7/` holds the first three files, with the part name and still as thumbnail, `base (2)/` holds `base.stl`, `base/` is unchanged, and `notes.txt` stays. |
| AC-GRP-23 | GRP-33 | Given a group with `tester.scad` and `site.webloc`, when its model files are moved, then both are in `tester/`, and the link is a source link of the new member. |
| AC-GRP-24 | GRP-32, GRP-35 | When the user cancels, then nothing is changed. Given a group without own model files, then the action is not offered. |

## Decisions

- **The place decides,** not a note in a record: so groups can be formed with the file manager, and nothing can contradict
  the folders.
- **3D Butler never guesses that a folder is a group.** A folder with model folders in it can just as well be a level of a
  category. Groups come from the user's action or from a group record.
- **No group in a group:** one level is enough and keeps the pages simple.
- **Groups have no keywords, creator, license or links of their own,** since members often come from different sources.
- **Every group starts with a member,** because empty groups are removed.

## Out of scope

- Moving several models into a group at once.
- Making one model of a group again: area "Sorting out folders".
- Marking a folder as a group by hand.

## Open questions

| ID | Found | Proposal |
|----|-------|----------|
| Q-410 | If "Move own model files into member folders" fails midway, it stays half done: some files are moved, and one new folder has files but no record (GRP-36). This contradicts LIB-16, by which moving happens completely or not at all. | Undo everything, as with renaming. The message names the reason. |
| Q-411 | After "Tidy file names", the own files are named `Kit - frame.stl`. Moving them into member folders then gives members called "Kit - frame". | Leave out the title of the group at the start: the new member is "frame". The file names stay; "Tidy file names" adapts them if wanted. |
| Q-412 | The rows of a group's own files have no "Tidy name", although a model's have it (TDY-04). It is only possible for all files at once in "Edit files". | Offer it for the group's own files, too. |
| Q-413 | If the chosen thumbnail of a group belongs to a member that is deleted or forgotten, "More information" still names the missing file, and a new file of that name would silently be chosen. If the member leaves the group, the choice is removed (MEM-07). | Remove the choice in these cases, too. |
| Q-414 | If "Create new group and move into it" is used with a title for which there is a folder already, it is refused (MEM-06). LIB-05 says that the folder of a new group gets a number, as for a new model. | Follow LIB-05: the folder becomes "Shelf (2)", the title stays "Shelf". Moving models and groups to a taken name stays refused. |
