# Open questions

Answers are written directly below each question, then moved into the
affected spec. Answered questions stay here for traceability.

## Open

| ID | Spec | Question | Proposal | Answer |
|----|------|----------|----------|--------|
| Q-344 | SPEC-050 | 20e: where are unclear folders answered, and what happens to those without an answer? | In the list: each unclear row has a selection field with the answers. Preselected as in the library (U2 "One model", U1 nothing). Rows without an answer are not imported; the page says so before the import, the result lists them. | In the list, but the answered rows are imported first, then the list is shown again with the rest, so that the user can work through it piece by piece; the hint about splitting and combining later stands once in a clearly visible place, not in every row (user, 2026-12-25). CLN-14, CLN-15 |
| Q-345 | SPEC-050 | 20e: "Several models" for a row: a page to edit the split, as in the library, or the proposal as it is? | The proposal as it is, by file names; the row shows the resulting models before the import. The source is unchanged, and models can be corrected in the library afterwards. | Yes; the page says explicitly while importing that the models can be edited later (user, 2026-12-25). CLN-15 |
| Q-346 | SPEC-050 | 20e: the chosen folder is itself unclear (today U1: always a group; U2: a list of its sub-folders). | The page asks "What is this folder?" as well, with the same answers. | Yes, ask (user, 2026-12-25). CLN-18 |
| Q-347 | SPEC-050 | 20e: records in the source, e.g. a folder from another library: respect ignored folders, take over model details? | Ignored files and folders are not imported. Details are not taken over, as today; a feature of its own if wanted. | Ignored: yes. Taking over details becomes part of step 20 (user, 2026-12-25): step 20f. CLN-16, CLN-17 |
| Q-348 | SPEC-050 | 20f: which "Added" date does a model with a record get? | The date of the import, as for every import. | OK (user, 2026-12-25). CLN-17 |
| Q-349 | SPEC-050 | 20f: does a model whose details are taken over get the keyword "auto-adopted"? | No: the keyword marks models whose details are still missing. | OK (user, 2026-12-25). CLN-17 |
| Q-350 | SPEC-050 | 20f: several models are imported as one, and their description, creator or license differ. In the library a page asks which one to take. | No page during the import: what is the same everywhere is taken over, what differs is left empty, and the result names the model and the details left out. | As proposed (user, 2026-12-25). CLN-17 |
| Q-351 | SPEC-050 | 20f: always take over details, or let the user switch it off? | Always; the list says which folders bring their details along. | Always (user, 2026-12-25). CLN-17 |
| Q-352 | SPEC-060 | UI review of step 20: where does "Split into models" belong? Today a text link in the heading of the files; about two thirds of the models in a tidy collection show it, though it is rarely needed. | An icon next to the group icon below the title, with "Split into models" as its tooltip: both change what the whole model is. | OK (user, 2026-12-25) |
| Q-353 | SPEC-050 | UI review of step 20: the overview's notice "6 folders need an answer. Sort folders": the link stands close to the "Sort" field for the order of the models, and the green colour says that something has succeeded. | "3D Butler is not sure about 6 folders. Tell it what they are", in the yellow of hints. The end page "Sort folders" is renamed accordingly. | OK (user, 2026-12-25) |
| Q-354 | SPEC-060 | UI review of step 20: split page: "Group files: By name / By first word" can be confused with groups of models. | "Propose models: By name / By first word". The sentence about description, keywords etc. is left out for a folder that has no details yet. | OK (user, 2026-12-25) |
| Q-355 | SPEC-050 | UI review of step 20: import list: the settings that are rarely needed (one group, category for all) take more room than the list; after an import, the buttons "To the overview" and "Import another folder" stand between the result and the rest of the list. | The settings go into a section "Options" that is closed at first and open when one is in use; the buttons go below the rest of the list; the introduction becomes two sentences. | OK; "To the overview" moves below the list, "Import another folder" is removed for now (user, 2026-12-25). CLN-19 |
| Q-356 | SPEC-050 | UI review of step 20: the question whether details may be lost has the title "One model?" and the button "One model". | Title "Make Vase one model?", button "Make it one model"; for a group accordingly. | OK (user, 2026-12-25). CLN-20 |
| Q-357 | SPEC-050 | UI review of step 20: folder names in the settings, in the import result and on the split page are shown in very small type. | The size of the surrounding text, everywhere on these pages. | OK (user, 2026-12-25). CLN-21 |
| Q-358 | SPEC-060 | SPL-12: files that belong to no model when the folder is dissolved: they cannot stay in it, and loose in the parent category they would be reported as a problem. | "Copy to every model" (preselected), "Move to" one model, or "Delete for good". "Leave" and "Ignore" are not offered. | OK (user, 2026-12-25). SPL-12 |
| Q-359 | SPEC-060 | SPL-12: sub-folders of the dissolved folder? | Those with model files move to the parent category as models. If there is a sub-folder without model files (e.g. pictures), or an ignored one, dissolving is not offered and the page says why. | OK (user, 2026-12-25). SPL-12 |
| Q-360 | SPEC-061 | Do edit model and edit group become dialogs? | They stay pages, with the shortcuts: many fields and lists of files and part names. | OK (user, 2026-12-25). DLG-11 |
| Q-361 | SPEC-061 | Esc in a dialog with unsaved input: ask first or close? | Ask, but only if something was changed. | Close straight away for now (user, 2026-12-25). DLG-05 |
| Q-362 | SPEC-061 | Does Cmd+Enter confirm deleting as well? | Yes; plain Enter still lands on "Cancel". | OK (user, 2026-12-25). DLG-07, DLG-10 |
| Q-363 | SPEC-061 | 23a: "Delete model" has two buttons, "Delete model and files" and "Remove from 3D Butler only". Which one does Cmd+Enter press? | The two become a choice with "Delete model and files" preselected, and there is one button that is named after the choice. | Cmd+Enter deletes for good. "Remove from 3D Butler only" becomes "Forget this model", which marks the folder as ignored (user, 2026-12-25). DLG-07, DLG-13 |
| Q-364 | SPEC-061 | Is the "import model dialog" to be reviewed "New model" only, or also "Import folder" for a single folder? | "New model" only; "Import folder" was reviewed at the end of step 20. | OK, "New model" only (user, 2026-12-25) |
| Q-365 | SPEC-061 | Files first, with the title proposed from the first model file? | Yes. | OK (user, 2026-12-25). DLG-21 |
| Q-366 | SPEC-061 | Which fields are always visible? | Files, title and category; group, keywords, source links and description under "More details". | Files, title and category; the group is shown only when coming from a group, since a model can be moved into one later (user, 2026-12-25). DLG-22, DLG-23 |
| Q-367 | SPEC-061 | Should dropping files on the dialog be possible (part of ADD-30, deferred)? | Yes, on the dialog only; ADD-30 stays deferred otherwise. Dropping in the own window is still to be verified. | OK (user, 2026-12-25). DLG-25 |
| Q-368 | SPEC-061 | Is anything else in "New model" a nuisance today? | - | No; it should be a dialog, as it is smaller now (user, 2026-12-25). DLG-20 |
| Q-369 | SPEC-061 | 23c: do the main buttons follow the new wording? Today "Create model" in "Add model" and "Import" in "Add folder". | "Add model" and "Add folder". The list keeps "Import selected". | Yes; the menu entries as well (user, 2026-12-25). DLG-27, DLG-38 |
| Q-370 | SPEC-061 | 23c: does choosing a folder in the folder browser continue at once, without another click? | Yes; "Continue" is only needed for a typed or pasted path. | OK, confirmed after trying it (user, 2026-12-25). DLG-30 |
| Q-371 | SPEC-061 | 23c: from the overview, a single folder can be added directly into any group today. Drop that, as in "Add model"? | Yes; the way into a group is its page, or moving the model later. | OK (user, 2026-12-25). DLG-35 |
| Q-372 | SPEC-062 | Member of a group: does the group become the last entry of the trail, in place of "Member of ..." below the title? | Yes; it is the level above the model, and a link to it is navigation. | OK (user, 2026-12-26). TRL-02 |
| Q-373 | SPEC-062 | Where do the icons for grouping and splitting go, when the category line is removed? | Next to the edit icon at the title: all three change the model. | Yes, a little smaller than the edit icon, so that the most frequent action is the most prominent (user, 2026-12-26). TRL-07 |
| Q-374 | SPEC-062 | Does the trail also appear on the pages for editing and splitting? | Not for now; they have "Cancel". | Not shown there (user, 2026-12-26) |
| Q-375 | SPEC-062 | Long paths in a narrow window? | One line; levels are shortened with "...", the full name is the tooltip. | OK (user, 2026-12-26). TRL-03 |
| Q-376 | SPEC-063 | Saving: a small panel with "Save" and "Cancel" as for the category, or saving as soon as the field is left? | The panel: the same keys and buttons everywhere, and nothing is saved by accident. A click outside closes it only if nothing was changed, so that no typed text is lost. | OK (user, 2026-12-26). |
| Q-377 | SPEC-063 | The rest of the edit page: a page of its own, or everything in the file table of the details page? | A page "Edit files" for now, opened with a pen icon at the heading "Files", next to "Add files". It keeps what works; doing it in the table can follow later. | OK (user, 2026-12-26). Editing in the table: roadmap step 30 (user, 2026-12-26). |
| Q-378 | SPEC-063 | Where does "Delete model" / "Delete group" go? It concerns the whole model, not its files. | A trash icon as the last one at the title, red under the pointer; the existing question comes before anything is deleted. | OK (user, 2026-12-26). |
| Q-379 | SPEC-063 | The pen icon at the title? | It goes; the title itself is clicked, like every other field. "Add to a group", "Split into models" and the trash icon stay there. | OK (user, 2026-12-26). |
| Q-380 | SPEC-063 | The description of a model without one? | "Add description" on hover, as for category and keywords, at the place where the description will be. The heading "Description" is clickable, like the labels. | OK (user, 2026-12-26). |
| Q-381 | SPEC-063 | Without JavaScript, these fields could no longer be edited, since the edit page loses them. Accept that? | Yes: the 3D view, the dialogs and adding files need it as well. Values and links stay readable. | OK (user, 2026-12-26). |
| Q-382 | SPEC-063 | The pointer as a pen wherever a click starts editing in place (user's idea, 2026-12-26)? | Yes, only there; links, icons and buttons keep the hand, which is also the fallback. | OK, with a setting "Force system cursor", off by default (user, 2026-12-26). INE-14, INE-15 |
| Q-383 | SPEC-052 | Add the sample model without asking, or with a checkbox? | A checkbox on the first-start page, on at first, only for a new or empty folder. | No checkbox: only into an empty folder, but then without asking (user, 2026-12-26). GDE-07 |
| Q-384 | SPEC-052 | Fields of the sample model? | As in the table of SPEC-052, category "Samples". | Category "3D Printing / Benchmarks" and a shorter description; the rest OK (user, 2026-12-26). GDE-08 |
| Q-385 | SPEC-052 | The explanation of the details page: hints pointing at its parts or a dialog, when does it appear, can existing users call it up? | A small box at the edge of the page, while everything that can be edited by a click is highlighted; once on the first details page a new user opens; for everybody by way of the footer and a button "Show me a model" in the dialog "How your library is organized" (GDE-13 to GDE-15). | OK, also the texts (user, 2026-12-26). GDE-13 to GDE-15 |
| Q-386 | SPEC-063 | "Edit files" as a dialog instead of a page? How do its questions, above all "Move own model files into member folders", fit in without a stack of dialogs? | Yes. Moving and tidying show their preview in the same dialog in place of the files; "Cancel" there leads back to the files, the main button carries it out and closes everything. Deleting a file asks in the row of the file. No second dialog anywhere. | OK, if it works and feels good (user, 2026-12-26). INE-17, INE-18 |
| Q-387 | SPEC-063 | "Edit files" as a dialog: what happens to typed part names on Esc? Dialogs close without asking (DLG-05), the page asks today (DET-13). | Exception for this dialog: with changed part names, the first Esc only says "Part names were changed. Press Esc again to discard them." at the buttons; "Cancel" discards at once. Moving, tidying and deleting say "Save or cancel your changes first." in the same place. | OK (user, 2026-12-26). INE-19 |
| Q-388 | SPEC-063 | The hidden pen icon leaves a gap between the title and its icons. | The pen at the title is always shown, muted like the icons next to it, and turns blue with the title. The labels of the fields keep theirs on hover only. | OK, in the size of the other icons (user, 2026-12-26). INE-20 |
| Q-389 | SPEC-063 | The description of a model stands below the 3D view, that of a group next to it; a model page has much empty space on the left. | The same place for both: on the left below the fields, next to the 3D view. | OK (user, 2026-12-26). INE-21 |
| Q-390 | SPEC-063 | Lines at the end of a details page: "Added files are copied ... Files are deleted on the page Edit files" and the directory, in very small type. | Drop the first, since the icons say it. The directory goes into "More information", in normal size. Folder names in the dialogs for deleting and grouping and on the split page get the normal size as well (as Q-357). | OK (user, 2026-12-26). INE-22 |
| Q-391 | SPEC-063 | On the cards, "Group - 3 members" is a bar across the card, elsewhere a chip. | A chip as wide as its text, everywhere. | OK (user, 2026-12-26). INE-24 |
| Q-392 | SPEC-063 | The dialog "Add to a group" and the Keywords page have too little space between hints, choices and headings. | Normal distances, as in the other dialogs. | OK (user, 2026-12-26). INE-24 |
| Q-393 | SPEC-063 | The Keywords page shows every keyword twice, as a chip and in a field for renaming. | Editing in place there too: a click on the keyword opens a small panel "Rename"; the column with the fields goes. | OK (user, 2026-12-26). INE-25 |
| Q-394 | SPEC-063 | The page of a group repeats the headings Name, Format, Size, Modified for every member. | Only once, above the first table of the members. | OK (user, 2026-12-26). INE-23 |
| Q-395 | areas/categories.md | A model can be moved into an ignored or hidden folder and is then no longer in the library after a rescan. | Refuse both as target. | OK (user, 2026-12-26). CAT-15 |
| Q-396 | areas/categories.md | The search finds "kitchen", but not "Home / Kitchen". | Find the path as it is shown. | OK (user, 2026-12-26). DEP-05 |
| Q-397 | areas/categories.md | Drop the filter addresses from before version 1.1.0 (`sub`, `nosub`, `nocat`) and the separate form field for the subcategory? | Yes, in M2. | OK (user, 2026-12-26). |
| Q-398 | areas/library.md | Deleting a model or group deletes the whole folder, but the question before counts only the files that are shown; other models, ignored files and folders in it go unmentioned. | Count every file except hidden and system ones, and name the other models. | OK, with both numbers named: the files of the model and those not shown (user, 2026-12-26). TRS-02 |
| Q-399 | areas/library.md | If the library folder disappears while 3D Butler is running, the overview still shows all models, a rescan says nothing, and a model page ends in an error. | The same message as at the start. | OK (user, 2026-12-26). LIB-11 |
| Q-400 | areas/library.md | One record with a field of the wrong type makes the overview fail for the whole library. | Report it as a record that cannot be read. | OK (user, 2026-12-26). MOD-11 |
| Q-401 | areas/file-names.md | The old title is also replaced within a word: in the model "Pen", renamed to "Desk", `Pencil.stl` becomes `Deskcil.stl`, and `Pencil case.pdf` becomes `Desk - cil case.pdf`. Tidying does the latter even without a new title. | A name only starts with the title if the title is followed by the end of the name or by something other than a letter or digit. | OK (user, 2026-12-26). LIB-14 |
| Q-402 | areas/file-names.md | A second model "Cable Clip" in the same category has the folder `Cable Clip (2)`. For it, "Tidy file names" is always offered but always refused, because it wants to rename the folder to `Cable Clip`, which exists. | A numbered folder keeps its name while the name without number is taken. A new title whose folder exists is still refused. | OK (user, 2026-12-26). LIB-14, TDY-02 |
| Q-403 | areas/file-names.md | Tidying separates a G-code file from its model file: `clip.stl` becomes `Desk clip.stl`, `clip.gcode` stays, and only a second tidying renames it. A new title separates them in models with several parts. With a part name, the row offers "Tidy name" although GCO-09 rules it out. | A G-code file named like a model file is always renamed together with it, and never alone. | OK (user, 2026-12-26). This replaces the answer to Q-278. GCO-09 |
| Q-404 | areas/file-names.md | Exception 7 deletes a part name the user can see: a model with `box.3mf`, `Lid/lid.stl` and `manual.pdf` ("assembly guide") shows part names, but renaming it makes `manual.pdf` `Case.pdf` and removes "assembly guide". | The exception only applies to models that are single-part on their page, too. | OK (user, 2026-12-26). LIB-14 |
| Q-405 | areas/file-names.md | If a file is renamed to the name of an orphaned part name, it silently gets that part name, or the orphaned one is lost. | The orphaned part name is dropped in both cases: its file name now belongs to another file. | OK (user, 2026-12-26). PRT-05 |
| Q-406 | areas/file-names.md | If a sub-folder is renamed with the file manager, its files get the new part name, but every old one is shown as orphaned, e.g. "Supported" 30 times. | Orphaned part names that are just the name of the sub-folder are dropped at the rescan. | No longer needed: the list of orphaned part names and the options to assign them are removed (user, 2026-12-26). PRT-05 |
| Q-407 | areas/file-types.md | The list in FIL-11 has gaps. "Open" is offered, for example, for `.js`, `.hta` and `.py`, which Windows can run, for `.tool` and `.terminal`, which macOS opens in the Terminal, and for programs without extension. | Add the missing script and program types of the three systems to the list. Also check the first bytes of every file whose type is not in the table of this spec: if it begins with `#!` (script) or with the signature of a macOS, Linux or Windows program, it is not opened either, even without extension. A normal `LICENSE` or PDF still opens. | Add the types, but go by the extension alone; the content of files is not read (user, 2026-12-26). FIL-11 |
| Q-408 | areas/file-types.md | If no program is set for a type, e.g. F3Z without Fusion, "Open" does nothing, without a message (seen on macOS; the same is to be expected on Linux). | Wait up to one second for the answer of the system. If it reports an error, say "No program is set up for <file>, or it could not be started." | OK (user, 2026-12-26). FIL-10 |
| Q-409 | areas/file-types.md | If only hidden or system files are chosen in "Add files", nothing happens, without a message. | Say which files were left out, and why. | OK (user, 2026-12-26). FIL-05a |
| Q-410 | areas/groups.md | If "Move own model files into member folders" fails midway, it stays half done: some files are moved, and one new folder has files but no record (GRP-36). This contradicts LIB-16, by which moving happens completely or not at all. | Undo everything, as with renaming. The message names the reason. | OK (user, 2026-12-26). GRP-36 |
| Q-411 | areas/groups.md | After "Tidy file names", the own files are named `Kit - frame.stl`. Moving them into member folders then gives members called "Kit - frame". | Leave out the title of the group at the start: the new member is "frame". The file names stay; "Tidy file names" adapts them if wanted. | OK (user, 2026-12-26). GRP-32 |
| Q-412 | areas/groups.md | The rows of a group's own files have no "Tidy name", although a model's have it (TDY-04). It is only possible for all files at once in "Edit files". | Offer it for the group's own files, too. | OK (user, 2026-12-26). GRP-16, TDY-04 |
| Q-413 | areas/groups.md | If the chosen thumbnail of a group belongs to a member that is deleted or forgotten, "More information" still names the missing file, and a new file of that name would silently be chosen. If the member leaves the group, the choice is removed (MEM-07). | Remove the choice in these cases, too. | OK (user, 2026-12-26). MEM-07 |
| Q-414 | areas/groups.md | If "Create new group and move into it" is used with a title for which there is a folder already, it is refused (MEM-06). LIB-05 says that the folder of a new group gets a number, as for a new model. | Follow LIB-05: the folder becomes "Shelf (2)", the title stays "Shelf". Moving models and groups to a taken name stays refused. | OK (user, 2026-12-26). MEM-06, LIB-05 |
| Q-415 | areas/groups.md | If only the file of a member that is the chosen thumbnail of the group is deleted, and the member stays, the record of the group still names this file (found while building Q-413). | Remove the choice in this case, too (MEM-07). | OK (user, 2026-12-26). MEM-07 |
| Q-416 | areas/keywords.md | If one record cannot be written or read while a keyword is renamed or removed for all models, the page is only "Internal Server Error". Some models are changed, others are not, and until the next rescan the page shows the old state. | Change all models that can be changed, and name those that could not. Doing it again then covers the rest. If the keyword is on no model any more, renaming says so, as removing does, instead of "in 0 models". | OK (user, 2026-12-26). KEY-11 |
| Q-417 | areas/keywords.md | Renaming "gridfnity" to "GridFinity" while "gridfinity" exists merges the two, but leaves two spellings in the records. This contradicts KEY-04a. | When merging, use the spelling of the existing keyword. To change the spelling everywhere, rename that keyword. | OK (user, 2026-12-26). KEY-07 |
| Q-418 | areas/keywords.md | On the Keywords page a keyword can be renamed to "gift, wall". This is then one keyword with a comma, which cannot be added anywhere else (KEY-02). | Refuse a name with a comma and say why. | OK (user, 2026-12-26). KEY-02, KEY-06 |
| Q-419 | areas/keywords.md | "New model" does not use the spelling of the library: "DESK" is saved although "desk" exists. This contradicts KEY-04a; importing folders does it right. | Use the spelling of the library there, too. | OK (user, 2026-12-26). KEY-04a |
| Q-420 | areas/keywords.md | In the side bar of the overview, the number behind a keyword counts the members of a group one by one. All other numbers there count the group once (GRP-04): "wall 3" shows only two cards. | Count the group once in the side bar. The Keywords page still counts models, as you decided (Q-130). | OK (user, 2026-12-26). KEY-05, GRP-04 |
| Q-421 | areas/keywords.md | A chosen keyword with "ß", e.g. "Straße", is not marked in the side bar, and a click on it does not remove the filter. | Correct this. | OK (user, 2026-12-26). KEY-05 |
| Q-422 | areas/keywords.md | Keywords that were typed into a record by hand are not cleaned: "Desk" and "desk" on one model count as two models, and " a  b " can neither be renamed nor removed on the Keywords page. | Apply KEY-02 and KEY-03 when a record is read. The file itself only changes when the model is changed the next time. | OK (user, 2026-12-26). KEY-03 |
| Q-423 | areas/keywords.md | Esc in the keyword panel saves the typed text. In all other panels, Esc discards it. | Esc discards the text that was not added yet; keywords added before stay. A click elsewhere still adds it. | OK (user, 2026-12-26). KEY-04 |
| Q-424 | areas/adding.md | If the library is rescanned while a list is being imported, a folder that is just being copied is adopted as a new model. Afterwards the overview shows it twice, until the next rescan. | Copy into a hidden folder first and move it to its place when it is complete, with its record. A rescan then sees complete models only. | OK (user, 2026-12-26). ADD-45 |
| Q-425 | areas/adding.md | If 3D Butler is quit during an import of a list, a half-copied folder without record stays in the library. The next rescan adopts it like a complete model. This contradicts ADD-45. | With Q-424, only the hidden folder can stay; it is removed at the next rescan or import. "Quit" asks while an import is running: "An import is running. Quit anyway?" | OK (user, 2026-12-26). ADD-45, ADD-28 |
| Q-426 | areas/adding.md | If the library cannot be reached any more during an import, e.g. because a drive was disconnected, the import stays "running" forever. No other folder can be added until 3D Butler is started again. | Every error ends the folder that is being copied, and a missing library ends the import. The result says why, and what is left can be imported again. | OK (user, 2026-12-26). ADD-24 |
| Q-427 | areas/adding.md | If a file named `3dbutler-group.json` or `3dbutler-ignore.json` is among the files chosen in "Add model" or in "Add files" (FIL-05a), it is copied and acts in the library as if 3D Butler had written it, e.g. hides files. A `3dbutler.json` is overwritten without a word. | "Add model" refuses all three, as for a dropped folder, with the hint to "Add folder". "Add files" leaves them out and names them, as it does with hidden files. | OK (user, 2026-12-26). DLG-26, FIL-05a |
| Q-428 | areas/adding.md | If "Add model" fails while copying, e.g. because the disk is full or the title is too long for a folder name, the page is only "Internal Server Error". "Add folder" gives the reason. | Give the reason in "Add model", too, and keep what was entered (DLG-24). | OK (user, 2026-12-26). DLG-24 |
| Q-429 | areas/adding.md | A folder in the source that may not be read is missing from the list without a word. | Name it under "Not imported" with the reason. | OK (user, 2026-12-26). ADD-21 |
| Q-430 | areas/adding.md | With "Several unrelated models", the source links from link files get lost: the link file belongs to none of the models. If the same folder is in the library, each model gets them. | Give the source links to every model made from the files of this folder, as in the library. | OK (user, 2026-12-26). ADD-06 |
| Q-431 | areas/adding.md | Copies get the date of the import, so that "Modified" in the list of files says when the file was added, not when it was made. | "Add folder" keeps the date of each file. "Add model" and "Add files" cannot, since the browser does not send it with the files. | OK (user, 2026-12-26). ADD-49 |
| Q-432 | areas/adding.md | A pasted path in quotes is refused as not existing. "Copy as path" in Windows puts it in quotes. | Leave out quotes around the path. | OK (user, 2026-12-26). ADD-40 |
| Q-433 | areas/sorting.md | If a sub-folder of a single model may not be read, no page of the library can be shown any more, only "Internal Server Error". A folder in a category that may not be read is missing without a word. | Report both as a problem, "Cannot be read", with the reason. The model is shown with the files that can be read. | OK (user, 2026-12-26). ADD-50 |
| Q-434 | areas/sorting.md | "Create model folder(s)" stops half-way if a file cannot be moved, and leaves what it has done so far. All other actions happen completely or not at all. | Undo the steps before, as in LIB-16. | OK (user, 2026-12-26). FIX-01 |
| Q-435 | areas/sorting.md | "Create model folder(s)" and splitting group files differently: for `goblin.stl` and `goblin_supported.stl`, the first makes two models, the second one. | Use the rule "By name" of SPL-02 for "Create model folder(s)", too. The member folders of groups (GRP-32) keep their rule. | OK (user, 2026-12-26). FIX-01 |
| Q-436 | areas/sorting.md | When a model with sub-folders with model files is split, these files are not shown anywhere until the next rescan. Then they become models without the details of the old one, and their part names are lost, although the page says that every model takes over the details. | They become models at once, with the details, part names and thumbnail as in SPL-07. The same when a folder with a record is imported as several models. | OK (user, 2026-12-26). SPL-05, SPL-07, CLN-23 |
| Q-437 | areas/sorting.md | Models made by splitting, and a group made from a model, count as added today, so that they come first when sorted by date. Combining keeps the earliest date. A group made from a model also loses the fields that 3D Butler does not know (MOD-07). | Keep the "Added" date of the old model, and these fields. When importing, the date stays that of the import. | OK (user, 2026-12-26). SPL-07, CLN-07 |
| Q-438 | areas/sorting.md | ADD-01 says that new folders are only adopted by "Rescan library". But every action in the list of problems, "Ask again" and "Several unrelated models" adopt all new clear folders in the whole library. | These actions adopt only folders in the folder they are about; deleting empty folders adopts none. | OK (user, 2026-12-26). FIX-05, ADD-01 |
| Q-439 | areas/sorting.md | Two headings in the list are hard to understand: "Invalid sidecar file" and "Same id as another model (copied directory?)". | "Details cannot be read" and "Not shown: a copy with the same ID as another model". | OK (user, 2026-12-26). ADD-50 |
| Q-440 | areas/folder-kinds.md | If the record of a folder cannot be read and there is a model inside it, "Add folder" does not import the folder in the list, with a technical message as the reason. By CLN-24, a folder with an unreadable record is imported without its details. | Treat it as "Model in a model" when importing: ask, and say that the details cannot be read. In the library it stays a problem, so that the user can repair the record. | OK (user, 2026-12-26). CLN-34 |
| Q-441 | areas/editing-in-place.md | The category panel closes with a click outside even if the path was changed, and what was typed is lost (DEP-14). All other panels with "Save" ask to save or cancel first (INE-33). | The category panel does the same as the others. | OK (user, 2026-12-26). INE-33 |
| Q-442 | areas/editing-in-place.md | If a new name for a keyword is refused, e.g. because of a comma, the Keywords page is loaded again with the reason above the list; the panel is closed and the typed name is lost. Everywhere else, the panel stays open (INE-34). | The panel stays open with the reason and the typed name. | OK (user, 2026-12-26). INE-34 |
| Q-443 | areas/overview.md | If the user types a search or changes the sorting, opens a model and goes "Back" in the browser, only the bare list of results appears: no top bar, no search field, no layout. Loading the page again helps. | "Back" shows the overview as it was left (OVR-22). | OK (user, 2026-12-26). OVR-22 |
| Q-444 | areas/overview.md | The side bar and "Rescan library" only know the page as it was loaded. After changing the sorting, selecting a filter sorts by title again. After typing a search or changing the sorting, "Rescan library" loses both. | Both use what is chosen at the moment (OVR-21, OVR-11). | OK (user, 2026-12-26). OVR-21, OVR-11 |
| Q-445 | areas/overview.md | If the last model loses a keyword while the overview is filtered by it, the next page still filters by it, but the side bar no longer shows it. "No models match." appears, even with "All models", and only "Overview" helps. The same can happen with file types. | What is selected stays in the side bar, with the number 0, until it is taken back. | OK (user, 2026-12-26). OVR-23 |
| Q-446 | areas/overview.md | After a rescan, "Show them" shows only the new models (ADD-09). When the user then searches, sorts or changes the view, all models are shown again; after searching or sorting, the page still says that it shows only the new ones. | The selection stays until "Show all models" is chosen. | OK (user, 2026-12-26). OVR-24 |
| Q-447 | areas/overview.md | The list shows the day of the last change in world time (UTC), the page of the model in local time. In Germany, a model changed at 00:30 has the day before in the list. | Local time in both. | OK (user, 2026-12-26). OVR-07 |
| Q-448 | areas/overview.md | An empty library says "0 models" and "No models match.", with empty headings in the side bar. | It says "There are no models yet." and names "Add"; headings without entries are left out. | OK (user, 2026-12-26). OVR-25 |
| Q-449 | areas/details.md | A source link such as `http://[x`, in a record edited by hand, makes the page of the model fail; it cannot be opened any more. Entered in the panel, it is refused with "The change could not be saved.", without the reason. | It is shown as text, and refused by name in the panel (DET-06, DET-05b). | OK (user, 2026-12-26). DET-06, DET-05b |
| Q-450 | areas/details.md | If the host of the first source link starts with a letter like "ä", the button of the Standard Digital File License is a broken picture. | An empty circle (LCS-12). | OK (user, 2026-12-26). LCS-12 |
| Q-451 | areas/details.md | After editing keywords, "Changed" in "More information" shows the old time until the page is loaded again. After editing a field, it shows the new one. | The new time in both cases (DET-02a, INE-07). | OK (user, 2026-12-26). DET-02a |
| Q-452 | areas/details.md | If a field, the title or keywords cannot be saved or read, e.g. because the folder is read-only, was moved with the file manager, or its record is damaged, the panel says "The change could not be saved." or "3D Butler did not answer.". INE-34 demands the reason. | The panel names the reason (INE-34). | OK (user, 2026-12-26). INE-34 |
| Q-453 | areas/details.md | Choosing a thumbnail switches from grouping by part back to type. Changing the grouping puts another file into the 3D view. | Both stay (DET-18). | OK (user, 2026-12-26). DET-18 |
| Q-454 | areas/details.md | With an automatic thumbnail, "Thumbnail file" says "not set" for a model and "automatic" for a group. | "automatic" for both (DET-02a). | OK (user, 2026-12-26). DET-02a |
| Q-455 | areas/details.md | A long text without spaces makes the page scroll sideways: a title from about 100 characters, and a description, e.g. with a long web address, or a keyword from about 150. | They wrap (DET-17). | OK (user, 2026-12-26). DET-17 |
| Q-456 | areas/details.md | Several spaces in a row are kept in title and creator, also in folder and file names, but cannot be seen. A dialog for renaming then shows the same name twice. In part names and keywords, they become one. | They become one here, too (DET-05). Existing titles stay until they are edited. | OK, also when adding and importing (user, 2026-12-26). MOD-02, DET-05 |
| Q-457 | areas/previews.md | A group whose files are only CAD or G-code files with stored pictures has the neutral picture, on its card and its page. For its own files, SPEC-046 already demands the picture. Members were not decided. | As for a model: the group's own stored pictures, then those of the members (GRP-14). | OK (user, 2026-12-26). GRP-14 |
| Q-458 | areas/previews.md | If a file cannot be shown, the reason is often technical, e.g. "Offset is outside the bounds of the DataView." or "Error creating WebGL context.". | Plain words: "it is not a readable STL file", "this browser cannot show 3D views" (IMG-06). | OK (user, 2026-12-26). IMG-06 |
| Q-459 | areas/previews.md | An STL file without triangles gives an empty view with "0 × 0 × 0 mm" and an empty thumbnail. For OBJ files, the view says that the file contains no objects. | The same for STL, and the neutral picture on the card (IMG-06, PRV-03). | OK (user, 2026-12-26). IMG-06, PRV-03 |
| Q-460 | areas/previews.md | If the first file in the order has more than 300 MB, the card has the neutral picture and the view waits for "Show preview", although a smaller file could be shown. | The automatic choice passes over such files. If there is no other, it stays as it is (PRV-05). | OK (user, 2026-12-26). PRV-05 |
| Q-461 | areas/previews.md | If the chosen file is gone, the thumbnail is automatic, but "More information" still names the old file. | "automatic" (PRV-14). The record keeps the name in case the file comes back. | OK (user, 2026-12-26). PRV-14 |
| Q-462 | areas/previews.md | The tooltip with the automatic order ends with "otherwise first image"; stored pictures are missing. If only a stored picture is there, neither tooltip nor icon is shown. | It ends with "otherwise a picture stored in a G-code or CAD file", and is shown then, too (PRV-15). | OK (user, 2026-12-26). PRV-15 |
| Q-463 | areas/guidance.md | After several skipped versions, "What's new" opens scrolled to its end: the user sees the oldest changes first and "Close", but not the title or the newest version. | It opens at the beginning, and "Close" stays visible (DLG-10, DLG-16). | OK (user, 2026-12-26). DLG-10, DLG-16 |
| Q-464 | areas/guidance.md | "New folder" in the folder browser asks for the name with a dialog of the browser, which has another look and other keys than all others. | The folder browser asks itself, in a field with "Create" and "Cancel" (DLG-14). | OK (user, 2026-12-26). DLG-14 |
| Q-465 | areas/guidance.md | If 3D Butler does not answer when a dialog is opened, e.g. right after it was stopped, the error page of the browser takes the place of the page. When saving, there is a message instead. | The same message when opening; the page stays (DLG-15). | OK (user, 2026-12-26). DLG-15 |
| Q-466 | areas/guidance.md | On the first start page, Cmd+Enter and Ctrl+Enter do nothing, and "Save" shows no key. | They work there, too (DLG-11). | OK (user, 2026-12-26). DLG-11 |
| Q-467 | areas/guidance.md | The page for a deleted group or an unknown folder says "This model does not exist (any more).". A wrong address such as `/abc` shows only `{"detail":"Not Found"}`. | One page for all: "This page does not exist (any more)." with the link to the overview (GDE-18). | OK (user, 2026-12-26). GDE-18 |
| Q-468 | areas/guidance.md | The box for groups says that the icon at "Members" "imports a folder". Everywhere else this is now called "Add folder". | "adds a new model or a folder" (section "Texts of the boxes"). | OK (user, 2026-12-26). Section "Texts of the boxes" |
| Q-469 | areas/guidance.md | INE-33 says that a click on a link leaves an open panel with changes. For links that open a dialog, e.g. "Settings", this is not so: the panel stays and says "Save or cancel your changes first.". | Leave it as it is, since the text would otherwise be lost under the dialog. INE-33 then says "except on a link to another page". Only the spec changes. | OK (user, 2026-12-26). INE-33 |
| Q-470 | areas/settings.md | A path that is not complete, e.g. `Models`, is accepted as library folder. It then depends on where 3D Butler was started which folder this is; with the next start, the library can be missing or another one. | It is refused: "Please enter the complete path." (SET-07). | OK (user, 2026-12-26). SET-07 |
| Q-471 | areas/settings.md | If the settings file is damaged, the message is technical ("Unterminated string starting at: line 8 ..."). Saving the settings replaces the file, and what else was in it is lost, e.g. the port. | A plain message, and the damaged file is kept as `settings-damaged.json` (SET-21). | OK (user, 2026-12-26). SET-21 |
| Q-472 | areas/settings.md | If the settings file cannot be written, the settings and the welcome page answer with "Internal Server Error". A new library folder has been created by then. | The page stays with the reason, and the new folder is removed again (SET-20). | OK (user, 2026-12-26). SET-20 |
| Q-473 | areas/settings.md | A library folder that exists but cannot be read, e.g. without permission, is accepted and shown as an empty library. | It is refused when chosen, and later treated like one that cannot be reached (SET-17, LIB-11). LIB-11 then says "cannot be reached or read". | OK (user, 2026-12-26). SET-17, LIB-11 |
| Q-474 | areas/settings.md | If a port cannot be used, 3D Butler sometimes says that it is running and then ends with a technical error, e.g. for `--port 99999`, or if a program has the port but does not answer. The window opens all the same and stays empty. | 3D Butler makes sure of the port first. If it cannot be used, there is a plain message and nothing opens (RUN-10). | OK (user, 2026-12-26). RUN-10 |
| Q-475 | areas/settings.md | `3dbutler --library <copy>` while 3D Butler is running only brings the running window to the front. The user sees the usual library and may take it for the copy. | The start is refused with a message that names `--port` (RUN-07). | OK (user, 2026-12-26). RUN-07 |
| Q-476 | areas/settings.md | The welcome page can still be opened after the first start, e.g. from a bookmark, and says "Welcome to 3D Butler". Before the first start, the settings can be opened, where "Cancel" leads back to the welcome page. | Each leads to where the user belongs (SET-05). | OK (user, 2026-12-26). SET-05 |
| Q-477 | areas/settings.md | The settings, the welcome page and the page for a missing library say "directory", everything else says "folder", e.g. the folder browser that is opened there. | "folder" everywhere in the user interface, e.g. "Library folder", also in "More information" on the details pages. | OK (user, 2026-12-26). user interface |
| Q-478 | areas/distribution.md | The applications contain the newest versions of the libraries at the time of the build, not those that 3D Butler was tested with. An installation from today has e.g. FastAPI 0.168.5, tested was 0.168.0. A faulty new version of a library would get into a release unnoticed, and building the same release again can give another result. | The build uses the versions from `uv.lock` (APP-09). Newer ones then come in only on purpose, by updating `uv.lock`, after which the tests run with them. The installation from source stays as it is. | |
| Q-479 | areas/distribution.md | Nothing checks whether the tag of a release fits the version in the source code. A release `v1.5.0` made too early would get files named 1.4.10. | The build checks this first and stops if they differ (APP-10). | |
| Q-480 | areas/distribution.md | The applications are also built and attached if the tests failed for this source code. | Leave it as it is: the maintainer sees on GitHub whether the tests have passed before publishing the release. Running them again for each release would take longer and seldom help. | |
| Q-481 | areas/distribution.md | Whether the window appears is checked for the applications for Windows and Linux, but not for macOS. | For macOS as well (APP-05). Whether the build machine can show a window there is to verify; if not, macOS is named as an exception. | |
| Q-482 | areas/distribution.md | The project allows Python 3.12 and newer. It is developed, tested and built with 3.13 only. A trial with 3.15 passed all backend tests; 3.12 has never been tested. | Require 3.13 or newer (XPT-09). uv fetches a suitable Python by itself, so that nobody has to do anything. | |
| Q-483 | areas/distribution.md | The README says that the log file is "in the configuration directory", but not where that is. Nobody can find it with this. | The README names the place for each system in a small list (APP-06), and nothing else changes there. | |
| Q-234 | SPEC-047 | is a folder with only ZIPs of model files a model (ZIP-04), or does it stay "other files only"? | | |
| Q-235 | SPEC-047 | should the overview's search and file type filter see entries inside ZIPs (ZIP-03)? Reading many large archives at each rescan costs time (to measure). | | |
| Q-236 | SPEC-047 | a size limit for previews from ZIPs (ZIP-02), e.g. the limit for large files of the 3D view today? | | |
| Q-237 | SPEC-047 | 7z and RAR as well? Python reads neither without extra libraries (to verify). | | |
| Q-238 | SPEC-047 | one archive with many models (crowdfunding rewards): show it as one model with a long list, or offer later to split it into models (would need extraction, so not in this spec)? | | |
| Q-255 | SPEC-052 | form of the introduction: a few steps in a dialog (next / back / close), one page with the explanation and an example tree, or highlights on the real overview (pointing at its parts)? | | One dialog with an example folder tree and one sentence each (user, 2026-12-26). GDE-01, GDE-03, GDE-05 |
| Q-256 | SPEC-052 | where are help texts needed most: problems list, category navigation, group page, import dialogs, the edit page (renaming)? | | None: since step 20, 3D Butler asks where it is unsure (user, 2026-12-26). GDE-04 |
| Q-257 | SPEC-052 | should existing users (with settings) see the introduction once after the update that brings it? | | No; "What's new" mentions it, and the footer has a link (user, 2026-12-26). GDE-02, GDE-06 |
| Q-321 | SPEC-058 | "find part names" by regular expression: derive them from the file names, or search existing part names? | Derive them from the file names. | |
| Q-322 | SPEC-058 | which part of the match is the part name: first capture group, a named group, or the whole match; with or without extension? | | |
| Q-323 | SPEC-058 | overwrite part names already set, or fill only empty ones? | | |
| Q-324 | SPEC-058 | which guidance first (examples from the model's own file names, ready-made patterns, marking a part of a file name)? | | |
| Q-325 | SPEC-058 | also on the group page per member, or for several models at once? | | |
| Q-191 | SPEC-042 | Which languages first? | German, besides English. | |
| Q-192 | SPEC-042 | Default language: system or browser language when supported, else English; or English until chosen? | System or browser language when supported. | |
| Q-193 | SPEC-042 | Stored values ("Own creation", "auto-adopted"): store English and show translated (A), or store in the chosen language (B)? | A; recognise translations when reading. | |

## Answered

| ID | Question | Answer (2026-12-13) | Effect |
|----|----------|---------------------|--------|
| Q-175 | Library for the own window? | A test run (spike) with pywebview on all three systems at the start of the step (3D preview, links, path picker), recorded in an ADR (user, 2026-12-19). | SPEC-039 |
| Q-176 | Closing the window? | Quit on Windows and Linux; on macOS keep running in the Dock until "Quit" (user, 2026-12-19). | SPEC-039 |
| Q-177 | Keep the browser as an option? | Yes, e.g. a menu entry "Open in browser" (user, 2026-12-19). | SPEC-039 |
| Q-178 | Order relative to SPEC-038? | Step 10, after the downloadable applications, building on them (user, 2026-12-19). | SPEC-039 |
| Q-213 | Command `3dbutler`: window by default, `--browser` for the browser? | Yes (user, 2026-12-20). | SPEC-039 |
| Q-214 | Where does "Open in browser" go? | An icon in the top bar, shown only in the window; on macOS also in the application menu (user, 2026-12-20). | SPEC-039 |
| Q-215 | Sub-steps of step 10? | 10a spike, ADR-0004 and macOS; 10b Windows; 10c Linux; one version each (user, 2026-12-20). | SPEC-039 |
| Q-216 | Window cannot be shown: fall back to the browser? | Yes, with the reason in the log file (user, 2026-12-20). | SPEC-039 |
| Q-217 | 10b done with an automated window start check of the Windows application on the build machine? | Yes; the check by hand follows when someone with Windows reports (user, 2026-12-20). | SPEC-039 |
| Q-218 | Windows only flashes the taskbar button on a second start: acceptable for 10b? | Yes; a fix follows if it bothers (user, 2026-12-20). | SPEC-039 WIN-02 |
| Q-219 | Version for 10b? | No new version when nothing in the application changed (user, 2026-12-20). | SPEC-039 |
| Q-220 | Engine of the window on Linux? | Qt (user, 2026-12-20). | SPEC-039 |
| Q-221 | Flatpak access to display, IPC and GPU? | Yes (user, 2026-12-20). | SPEC-039 WIN-11 |
| Q-222 | Command install on Linux: Qt as a dependency or an option? | A dependency on Linux (user, 2026-12-20); the Flatpak download grows by Qt either way (Q-220). | SPEC-039 WIN-11 |
| Q-223 | Check by hand on Linux with the Flatpak? | Yes, by the user, on Wayland and X11 where possible (user, 2026-12-20). | SPEC-039 |
| Q-224 | Kerberos for Qt in the Flatpak? | Build MIT Kerberos 1.22.5 from source as an extra Flatpak module (user, 2026-12-20). | SPEC-039 WIN-11 |
| Q-225 | Dropping files onto a model's or group's page (adds nothing; only the field of "New model" accepts a drop, checked on macOS)? | No spec (user, 2026-12-20); WIN-08 covers dropping as far as the pages support it. | SPEC-039 WIN-08; SPEC-003 FIL-05 |
| Q-226 | Menu category of the Flatpak entry (KDE showed "Lost & Found")? | Those of Q-189, also in the menu entry, not only in the metainfo (user, 2026-12-20). | SPEC-039; SPEC-038 |
| Q-227 | Each Flatpak version installs side by side (Briefcase uses the version as the branch): one fixed branch? | Yes, `stable`; the release workflow re-bundles Briefcase's build on it; earlier versions are removed once by hand (user, 2026-12-20). | SPEC-038 (8f); SPEC-039 |
| Q-228 | Opening an STL or 3MF on Windows fails ("Element not found")? | Windows' own link for these types ("Microsoft WinRT Storage API") fails in Explorer too; with a slicer installed it works; no change (user, 2026-12-20). | SPEC-006 DET-11; SPEC-039 |
| Q-229 | Without a chosen thumbnail, does an image come before the 3D files (a photo shows the real print), after them, or never automatically? | 3D files first; an image only without 3MF, STL or OBJ (user, 2026-12-21). | SPEC-046 |
| Q-230 | On the details page, where do images appear: in the place of the 3D view (switchable), as a gallery below it, or only as rows of the file list with a preview on click? | Rows of the file list with the preview icon; the image shows in the place of the 3D view (user, 2026-12-21). | SPEC-046 |
| Q-231 | Which formats: JPG and PNG only, or also WebP, GIF, HEIC (iPhone photos; whether the browsers and web views show HEIC is to verify)? | JPG, PNG and WebP (user, 2026-12-21). | SPEC-046 |
| Q-232 | Images in a sub-folder of the model (e.g. `Images/`): usable as thumbnail too? Today such sub-folders are not part of the model (SPEC-049). | Not now: only images directly in the model folder (sub-folders with SPEC-049) (user, 2026-12-21). | SPEC-046 |
| Q-233 | For groups, may a member's image be the group's thumbnail, as a member's 3D file may (GRP-14)? | Yes, like 3D files (GRP-14) (user, 2026-12-21). | SPEC-046 |
| Q-258 | Several images and no 3D file: which becomes the thumbnail? | The first in alphabetical order, as for 3D files (user, 2026-12-21). | SPEC-046 |
| Q-259 | Without 3MF, STL or OBJ: an image or the picture stored in a FreeCAD/Fusion file first? | The image first (user, 2026-12-21). | SPEC-046; SPEC-012 FCP-01 |
| Q-260 | IMG-06: for a damaged image, keep the placeholder on the overview card or fall back to the next source? | Keep the placeholder; drop the fallback (user, 2026-12-21). | SPEC-046 |
| Q-182 | Update the Homebrew cask by hand for each release, or automatically from the release workflow? | By hand at first; automation as a deferred spec once everything is set up (user, 2026-12-21). | SPEC-040 BRW-02; SPEC-053 |
| Q-183 | Name of the tap repository and the cask? | Repository `homebrew-3dbutler` (the prefix makes the short tap command work; the user preferred `3dbutler-homebrew` for sorting, but not at the cost of the user experience), cask `3dbutler` (user, 2026-12-21). | SPEC-040 BRW-01 |
| Q-261 | Homebrew on Linux: README section for macOS only, or also the Linux build? | macOS only at first, one line pointing Linux users to the Flatpak (user, 2026-12-21). | SPEC-040 BRW-03 |
| Q-262 | Where to host the Flatpak repository? | GitHub Pages of a separate repository (user, 2026-12-22). | SPEC-054 FPU-01 |
| Q-263 | Who creates and keeps the GPG key? | The user, with a copy outside GitHub; Claude writes the steps (user, 2026-12-22). | SPEC-054 FPU-02 |
| Q-264 | How to tell users of earlier installations? | README and the release notes of the first release with updates (user, 2026-12-22). | SPEC-054 FPU-05 |
| Q-265 | Where are the "What's new" texts kept? | In the metainfo file's `<release>` descriptions; the file moves into the package `src/threedbutler` (user, 2026-12-22). | SPEC-055 NEW-03 |
| Q-266 | First installation: no dialog, or the current version's changes too? | No dialog (user, 2026-12-22). | SPEC-055 NEW-05 |
| Q-267 | After skipping versions: all changes since the last seen version, or only the newest? | All, newest first (user, 2026-12-22). | SPEC-055 NEW-04 |
| Q-268 | Where can the changes be opened again? | A link "What's new" on the settings page, with the full history (user, 2026-12-22). | SPEC-055 NEW-06 |
| Q-269 | Build it before the release of 1.1.0, or after step 12b? | After step 12, as step 13 (user, 2026-12-22). | Roadmap |
| Q-270 | Settings from 1.0.x without a last seen version? | Treat as "last saw 1.0.0" (user, 2026-12-22). | SPEC-055 NEW-04 |
| Q-271 | STEP: one filter entry for `.step` and `.stp`, or two? | One entry "STEP" (user, 2026-12-23). | SPEC-021 STE-01, STE-04 |
| Q-272 | STEP 3D preview: deferred, or evaluate occt-import-js now? | Deferred (user, 2026-12-23). | SPEC-021 STE-05 |
| Q-273 | G-code: category "printable", or a category of its own? | Printable (user, 2026-12-23). | SPEC-025 GCO-01 |
| Q-274 | G-code details: which values, and where? | All values of GCO-02, in a "Print details" block below the file list; the G-code row links to it (user, 2026-12-23). | SPEC-025 GCO-02, GCO-07 |
| Q-275 | Thumbnail order of the G-code picture? | After images, before CAD pictures (user, 2026-12-23). | SPEC-025 GCO-03 |
| Q-276 | `.bgcode`: classify only, or also read its details? | Classify only (user, 2026-12-23). | SPEC-025 GCO-05 |
| Q-277 | Preview icon for G-code rows with a picture? | Yes, showing it in place of the 3D view (user, 2026-12-23). | SPEC-025 GCO-08 |
| Q-278 | Tidying G-code files? | No tidy name when another model file has the same name without extension; otherwise as before (user, 2026-12-23). | SPEC-025 GCO-09 |
| Q-204 | Initial state of the member sections? | All expanded (user, 2026-12-23). | SPEC-044 COL-03 |
| Q-205 | "Collapse all" and "Expand all"? | Yes (user, 2026-12-23); after trying them, removed and deferred to SPEC-056 (user, 2026-12-23). | SPEC-044 COL-04, SPEC-056 |
| Q-206 | Remember the collapsed state per group in the browser? | Yes, per member, also when the user comes back to the group later (user, 2026-12-23). | SPEC-044 COL-05 |
| Q-279 | Collapsible sections of a model's file list: in SPEC-044 or a new spec? | Extend SPEC-044, step 15 (user, 2026-12-23). | SPEC-044 COL-07 |
| Q-280 | Which file sections? | Model page, grouped by type and by part; group page tables stay without sections (user, 2026-12-23). | SPEC-044 COL-07 |
| Q-281 | Remember the file sections' state per model or per kind of section? | Per model (user, 2026-12-23). | SPEC-044 COL-08 |
| Q-282 | Initial state of the file sections? | All expanded (user, 2026-12-23). | SPEC-044 COL-08 |
| Q-207 | Which files need a part name? | CAD and printable only; once they are all named, every file with a part name shows it, other files too (user, 2026-12-23). | SPEC-045 PNF-01 |
| Q-208 | Where is the file name still shown? | Tooltip and edit page (user, 2026-12-23). | SPEC-045 PNF-03 |
| Q-209 | Automatic or a setting? | Automatic (user, 2026-12-23). | SPEC-045 PNF-01 |
| Q-210 | Groups: whole page or per member? | Per member; one fully part-named member is enough for it (user, 2026-12-23). | SPEC-045 PNF-02 |
| Q-211 | Single-part models? | Leave as they are for now (user, 2026-12-23). | SPEC-045 |
| Q-212 | Part names also in search or the 3D view? | 3D view yes, search no (user, 2026-12-23). | SPEC-045 PNF-05 |
| Q-283 | Leave out the "Part" column where part names replace file names? | Yes (user, 2026-12-23). | SPEC-045 PNF-04 |
| Q-284 | Group's own files treated like a member? | Yes (user, 2026-12-23). | SPEC-045 PNF-02 |
| Q-239 | Deeper folders: which option? | A, any number of levels; split into 18a (recognise, show) and 18b (edit) (user, 2026-12-23). | SPEC-048 |
| Q-240 | A maximum depth? | None (user, 2026-12-23). | SPEC-048 DEP-01 |
| Q-241 | Category, model or group folder at any depth? | Model record or own model files: model; group record: group; else a level; new groups only as GRP-11 (user, 2026-12-23; revised by Q-291). | SPEC-048 DEP-04 |
| Q-291 | Groups next to category paths of any depth: still needed, and does the rescan still guess them (GRP-11)? | Groups stay; the rescan no longer adopts groups by folder structure (GRP-11 withdrawn); new groups from Import folder and the move page; own model files plus model sub-folders: SPEC-049 Q-245 (user, 2026-12-23). | SPEC-048 DEP-04; SPEC-014 GRP-11, GRP-25 |
| Q-296 | Rename or move a level: where? | In a panel below the result heading, like the keyword panel (user, 2026-12-23). | SPEC-048 DEP-14 |
| Q-297 | Keep the "Rename or move" page? | No, removed (user, 2026-12-23). | SPEC-048 DEP-14 |
| Q-298 | Texts of the panel's line? | Only the operation, or a short reason in red (user, 2026-12-23). | SPEC-048 DEP-15 |
| Q-299 | Shorten the line of the other path fields? | No (user, 2026-12-23). | SPEC-048 DEP-13 |
| Q-300 | Bring the Move page in line with 18d? | Category in place on the details pages; the page keeps the group targets (user, 2026-12-23). | SPEC-048 DEP-16, DEP-17 |
| Q-301 | Icon of the reduced page? | A new icon showing grouping, not moving (user, 2026-12-23). | SPEC-048 DEP-17 |
| Q-302 | Category pen for a member of a group? | Holds the group's path; a different path leaves the group, line "Leave group" (user, 2026-12-23). | SPEC-048 DEP-16 |
| Q-303 | Icon, label, title and address of the grouping page? | Two overlapping squares, changed to a dashed frame around two shapes (user, 2026-12-23); "Add to a group" / "Change group"; "Group <title>"; `/models/<id>/group` (user, 2026-12-23). | SPEC-048 DEP-17 |
| Q-304 | Remove the old Move addresses? | Yes, removed (user, 2026-12-23). | SPEC-048 DEP-17, DEP-18 |
| Q-305 | Remove the keyword-like display of category names (CAT-11: chips on the details and edit pages, entries on the Keywords page), now that categories have any depth? | Deferred by the user (2026-12-23) into a separate change; not part of step 18e. When it is taken up, ask Q-309 again. Settled by SPEC-062 (user, 2026-12-26): categories are no longer shown as chips or listed as keywords. | SPEC-017 CAT-11 |
| Q-306 | After changing the category from a card, what does the overview do? | As after a keyword change (Q-290): the card shows the new path and stays until reload or filter change (user, 2026-12-23). | SPEC-048 DEP-19 |
| Q-307 | Group cards too? | Yes, the group moves with its members (user, 2026-12-23). | SPEC-048 DEP-19 |
| Q-308 | A card without a category? | "Add category" on hover or focus, as Q-252 (user, 2026-12-23). | SPEC-048 DEP-19 |
| Q-309 | Details page: category path one button like the keywords? | For now links plus pen (DEP-16); ask again with Q-305 (user, 2026-12-23). Settled by SPEC-062 (user, 2026-12-26): links in the top bar, the path in front of the keywords is the button. | SPEC-048 DEP-16, SPEC-062 TRL-05 |
| Q-311 | Group page: category and keywords like a model's? | Yes, just like a model's details page; members' keywords not editable there (user, 2026-12-23). | SPEC-048 DEP-21 |
| Q-312 | Allow merging levels (the reverse of inserting one is refused as "already exists")? | Yes: into any existing level, refused on a name clash (user, 2026-12-23; revises Q-288). | SPEC-048 DEP-22 |
| Q-313 | The line's word for a merge? | "Merge"; a clash in red (user, 2026-12-23). | SPEC-048 DEP-22 |
| Q-244 | which sub-folders belong to the model: all, only those without own sub-folders, or only those with typical names (STL, Supported, Unsupported, Parts, Files)? Or should the user decide per folder? | Every sub-folder without its own sidecar or group record, at any depth (user, 2026-12-23). | SPEC-049 NST-01 |
| Q-245 | should a folder with own model files and model sub-folders become a group automatically at any level, or be marked as group by the user (GRP-19)? | One model; groups only by the user's choice, via SPEC-050 (user, 2026-12-23). | SPEC-049 NST-01 |
| Q-246 | does renaming a model rename the files in its sub-folders (rules of LIB-14)? | No: sub-folders and their files keep their names (user, 2026-12-23). | SPEC-049 NST-01 |
| Q-247 | do sub-folders without model files (`Images/`, `Docs/`) belong to the model too (their images for SPEC-046, their files in the file list)? | Yes, by the rule of Q-244 (user, 2026-12-23). | SPEC-049 NST-01 |
| Q-315 | A folder without own model files whose sub-folders hold model files (Knight/STL, Knight/Supported)? | As today: the sub-folders are adopted as models; fixed by hand (SPEC-050) (user, 2026-12-23). Revised: asked about before adoption (user, 2026-12-25; SPEC-050 U2). | SPEC-049 |
| Q-316 | Inner model (own sidecar inside a model) and outer model on the pages? | Linked both ways; the outer model's category (user, 2026-12-23). | SPEC-049 NST-05 |
| Q-317 | A card for an inner model? | Yes, its own (user, 2026-12-23). | SPEC-049 NST-05 |
| Q-318 | Moving, renaming, deleting with inner models? | Taken along; the delete confirmation names them; renaming leaves inner names; a category change takes it out (user, 2026-12-23). | SPEC-049 NST-06 |
| Q-319 | Import folder for a folder with own model files and model sub-folders? | "One model" (preselected) or "A group"; with one model, "Own model" per sub-folder (user, 2026-12-23). | SPEC-049 NST-09 |
| Q-320 | The same in the list of Import folder? | One row, one model; "Own model" per sub-folder (user, 2026-12-23). | SPEC-049 NST-10 |
| Q-251 | does SPEC-048 or SPEC-049 change first which problems exist? (Their answers shrink this spec.) | Answered by the state of the specs: SPEC-048 built ("too deep" gone), SPEC-049 on hold (2026-12-23). | SPEC-050 |
| Q-248 | Which proposals per kind of problem? | Replaced by one question, "What is this folder?", with the answers one model, several models, a group, ignore (user, 2026-12-25). | SPEC-050 CLN-03 |
| Q-326 | Order of the kinds; counts of the library that gave the feedback? | Models inside models are the most frequent, folders deeper than category and subcategory the second (solved by SPEC-048) (user, 2026-12-25). | SPEC-050 |
| Q-327 | Does the wizard remember skipped problems? | "Later" asks again; "Ignore" is remembered (user, 2026-12-25: ignoring is one of the answers). | SPEC-050 CLN-02, CLN-06 |
| Q-249 | The same answer for many folders at once? | ~~Yes, except "Several models"~~ (user, 2026-12-25). Withdrawn with Q-336: no. | SPEC-050 CLN-05 |
| Q-250 | Undo a whole session of answers? | No; each answer is safe (user, 2026-12-25). | SPEC-050 CLN-08 |
| Q-331 | Where is "Ignore" kept? | In a small file in the ignored folder (user, 2026-12-25). | SPEC-050 CLN-06 |
| Q-332 | Adopt clear folders right away? | Yes (user, 2026-12-25). | SPEC-050 CLN-01 |
| Q-333 | Recognise bundles (many different first words in the file names)? | No; the user splits them (user, 2026-12-25). | SPEC-050 |
| Q-334 | Offer "Combine into one model" also by hand, at a category level? | Yes (user, 2026-12-25). | SPEC-050 CLN-13 |
| Q-335 | What is preselected for a folder with own model files and model sub-folders? | Nothing; the user picks (user, 2026-12-25). Revises Q-319 for this case. | SPEC-050 CLN-04 |
| Q-336 | May "One model" be applied to all such folders at once? | ~~Yes, with a list in which each can be unticked~~ (user, 2026-12-25). Withdrawn after trying it (user, 2026-12-25): no. | SPEC-050 CLN-05 |
| Q-337 | Split step 20c? | Yes: 20c the question, 20d combining models, 20e "Import folder" (user, 2026-12-25). | SPEC-050 |
| Q-338 | Ask about kinds of files with a loose model file? | Yes (user, 2026-12-25). | SPEC-050 CLN-12 |
| Q-339 | Keep part names when models are combined? | Yes, for U4 and U3; only files without a part name get the sub-folder's (user, 2026-12-25). | SPEC-050 CLN-07, CLN-12 |
| Q-340 | One answer for many U4 folders? | No, one folder at a time (user, 2026-12-25). | SPEC-050 CLN-05 |
| Q-341 | Change the title while combining? | No; the title is the folder's name, changed afterwards on the edit page (user, 2026-12-25). | SPEC-050 CLN-12 |
| Q-342 | Where does "Combine into one model" appear? | As a link in the overview at a selected category level that holds nothing but at least two models (user, 2026-12-25). | SPEC-050 CLN-13 |
| Q-343 | Undo "Several models" (U2) and "Keep them separate"? Where is the list of ignored files and folders? | "Ask again" for both; the list is in the settings (user, 2026-12-25). | SPEC-050 CLN-06, CLN-12 |
| Q-330 | Automatic part name for files in deeper sub-folders? | The whole path, "Supported / Large" (user, 2026-12-25). | SPEC-059 SUB-03 |
| Q-328 | Files that match no model when splitting? | Ask: move to one model, copy to every model, delete, ignore and don't ask again (noted in a file), or leave and report as today; model files can be ignored too (user, 2026-12-25). | SPEC-060 SPL-03, SPL-10, SPL-11 |
| Q-329 | Does every new model take over the old one's details when splitting? | Yes, all of them (user, 2026-12-25). | SPEC-060 SPL-07 |
| Q-314 | The overview filtered to "Uncategorized" has no pen in the result heading (it is no folder). Options: a pen whose panel moves all models and groups shown there into a typed level; "Add category" always visible on the cards in this view; both. | Deferred by the user (2026-12-23) for later consideration; nothing changes for now. | SPEC-048 DEP-14, DEP-19 |
| Q-310 | A path below the level's own path? | Inserts levels instead of "Inside itself": step 18f (user, 2026-12-23). | SPEC-048 DEP-20 |
| Q-292 | Import list: still guess groups (GRP-29)? | No, as the rescan (Q-291); GRP-27, GRP-28 stay (user, 2026-12-23). | SPEC-048 DEP-11 |
| Q-293 | Import list: folders deeper than two levels? | Imported with their whole path inside the chosen folder (user, 2026-12-23). | SPEC-048 DEP-11 |
| Q-294 | Proposed path of one imported folder? | Folders above it up to a stop folder; at least two unless a stop folder is among them (user, 2026-12-23). | SPEC-048 DEP-12 |
| Q-295 | Renaming and moving a level? | One page, one path field, suggestions, live effect, refusals before saving; same help in the other path fields (user, 2026-12-23). | SPEC-048 DEP-06, DEP-08, DEP-09, DEP-13 |
| Q-242 | Category fields in the record and on the edit page? | Categories can be added and edited at any depth (user, 2026-12-23). | SPEC-048 DEP-06 to DEP-09 |
| Q-243 | "Without subcategory" with deeper paths? | Not "Directly in <level>"; a short fixed name (user, 2026-12-23; Q-286). | SPEC-048 DEP-03 |
| Q-285 | Add a level without a model? | No; only by moving or adding a model into it (user, 2026-12-23). | SPEC-048 DEP-06 |
| Q-286 | Name of the entry for the models directly in a level? | "Uncategorized" at every level, root included (user, 2026-12-23). | SPEC-048 DEP-03 |
| Q-287 | Levels below the second collapsed? | Yes, until the parent is selected (user, 2026-12-23). | SPEC-048 DEP-02 |
| Q-288 | Moving a level onto an existing one? | Refused, no merge (user, 2026-12-23). | SPEC-048 DEP-09 |
| Q-253 | Keywords for several models at once? | Later, deferred spec (user, 2026-12-23). | SPEC-051 KWO-07 |
| Q-254 | Keywords on group cards? | Not offered in this step (user, 2026-12-23). | SPEC-051 KWO-04 |
| Q-289 | Save each keyword change at once? | Yes (user, 2026-12-23). | SPEC-051 KWO-02 |
| Q-252 | How does the keyword panel open? | Clicking the card's keywords; "Add keywords" on hover or focus when there are none (user, 2026-12-23). | SPEC-051 KWO-01 |
| Q-290 | A card that no longer matches the filter? | Stays until the next reload or filter change (user, 2026-12-23). | SPEC-051 KWO-05 |
| Q-200 | Own model files of a group: one new member per name, or all into one? | One per name without extension, as FIX-01 for unsorted models (user, 2026-12-19). | SPEC-043 |
| Q-201 | Move link files into the new member when exactly one is created? | Yes; otherwise they stay with the group (user, 2026-12-19). | SPEC-043 |
| Q-202 | New members without the keyword "auto-adopted"? | Yes, no keyword (user, 2026-12-19). | SPEC-043 |
| Q-203 | Where to offer the action? | Group edit page only (user, 2026-12-19). | SPEC-043 |
| Q-194 | OBJ declares no unit: treat as millimetres with Z up, like STL? | Yes, no conversion (user, 2026-12-19). | SPEC-020 |
| Q-195 | Thumbnail order (PRV-05) with OBJ? | 3MF, then STL, then OBJ; existing thumbnails stay (user, 2026-12-19). | SPEC-020 |
| Q-196 | Preview of SCAD files? | Placeholder only (A); rendering with an installed OpenSCAD is the deferred OPE-05; no source text (user, 2026-12-19). | SPEC-022 |
| Q-197 | Picture stored in F3D files as thumbnail for models without printable files? | Yes, like FCStd (user, 2026-12-19). | SPEC-023 |
| Q-198 | Also classify `.f3z` as CAD file? | Yes, same treatment; no picture until a file can be checked (user, 2026-12-19). | SPEC-023 |
| Q-199 | Build order of step 9? | 9a OBJ with the OBJ loader; 9b OpenSCAD and Fusion together; one version per sub-step (user, 2026-12-19). | SPEC-020, SPEC-022, SPEC-023 |
| Q-002 | Platforms | macOS, Windows and Linux from the start. | NFR-04 |
| Q-003 | Library size | Determined from the collection: about 100 models, several hundred files, a few GB, largest file about 200 MB, up to about 60 files per model. | NFR-08 to NFR-10 |
| Q-004 | How should groups work? | 2026-12-13: unsure; defer, single models first. 2026-12-16: option A, a group folder with one sub-folder per member and the record 3dbutler-group.json; the group folder may hold files of its own (user). | SPEC-014 GRP-01, GRP-09 |
| Q-006 | Rename directory on title change? | Renaming and reordering on disk is a must. | LIB-14, LIB-15, LIB-16 |
| Q-007 | Existing collection? | Yes, structured like the proposed structure, intentionally usable without the app. | SPEC-001, SPEC-004 |
| Q-011 | Files in sub-directories? | No; all files of a model in one directory. | FIL-03 |
| Q-012 | Download files from foundries? | Possible later version; spec it, defer. Withdrawn 2026-12-17: foundries block automated access (Q-019 spike). | SPEC-013 (Withdrawn) |
| Q-013 | Ways of adding models? | Dialog first, bulk import below a given directory; plus on-demand discovery. | SPEC-004 |
| Q-014 | Groups in overview | Moved with groups. | SPEC-014 |
| Q-016 | FCStd preview? | Simplicity first: STL and 3MF only. | SPEC-009, SPEC-012 (Deferred) |
| Q-018 | Thingiverse | Yes. | SPEC-008 (Should) |
| Q-020, Q-023 | Which slicer? | Creality Print 7.x, `/Applications/Creality Print.app`, configurable, OS-dependent. | SPEC-010 |
| Q-022 | Browser or desktop window? | Browser. | ADR-0001 |
| Q-024 | Nested directories | No sub-directories per file type; all files of a model in the same directory. | SPEC-001, FIL-03, SPEC-004 |
| Q-027 | Test approach | Accepted; visual defects reported manually by the user. | CLAUDE.md, ADR-0001 |
| Q-028 | Sidecar file | Fine, visible `3dbutler.json`. | LIB-04 |
| Q-030 | Start | Terminal command; spec for it, deferred spec for launchers. | SPEC-015, SPEC-016 (Deferred) |
| Q-031 | Look at the collection? | Yes, read-only; never write there during development. | CLAUDE.md |
| Q-032 | Directory naming | Title as typed, invalid characters replaced. | LIB-05 |
| Q-033 | Models inside models | B: report as conflict; the user sorts them into proper model directories. | LIB-13, ADD-07 |
| Q-034 | Folders in the overview | Navigation by category and subcategory, not by file system. | SPEC-017, OVR-13 |
| Q-035 | Link files | Read during discovery; several source links per model. | ADD-06, SRC-01 |
| Q-036 | Further file types | One deferred spec per file type. | SPEC-020 to SPEC-026 (Deferred) |
| Q-037 | Resin | Not yet. | SPEC-024 (Deferred) |
| Q-038 | ZIP files | Keep as other files; spec for other files, not deferred. | SPEC-018 |
| Q-039 | Stray files, empty directories | Point them out. | ADD-07 |
| Q-040 | Renaming and moving | Rename files with the model; delete directories that become empty automatically. | LIB-14, LIB-19 |
| Q-041 | README/LICENSE content | Not now; deferred spec. | SPEC-019 (Deferred) |
| Q-042 | Renaming files with the model | Exactly one file of a type: renamed to `<title>.<ext>`; several: only files starting with the old title get that part replaced. Files need part names. | LIB-14, SPEC-027 |
| Q-043 | Optional category / subcategory | Yes, both optional. | CAT-02 |
| Q-044 | Models three levels deep | Reported; the user sorts them. | CAT-08 |
| Q-045 | Same subcategory under different categories | Yes, separate subcategories. | CAT-10 |
| Q-046 | Categories in keyword list | Yes, they appear there as well. | CAT-11 |
| Q-047 | Renaming CAD files | Rename, with a warning in the preview. | LIB-14a |
| Q-048 | License display | Summary of terms plus link, built-in list. | SRC-12 |
| Q-049 | Rename other files too? | Yes. | LIB-14 |
| Q-050 | Keyword vs. subcategory of same name | Different filters; search finds both. | CAT-12 |
| Q-051 | File names from part names | If all model files have part names: `<title> - <part>.<ext>`. | LIB-14 rule 0, PRT-07 |
| Q-052 | Suggest part names | Yes, after the first version. | PRT-06 |
| Q-054 | More part details | No. | SPEC-027 |
| Q-053 | Keep old name as part name | Yes, if the file has none. | PRT-10, LIB-14 |
| Q-055 | README/LICENSE renaming | Other files keep their old name as part name: `<title> - LICENSE.txt`. | LIB-14 |
| Q-056 | Part names for other files | Yes. | PRT-01 |
| Q-001 | Single user | Yes. | SPEC-000 |
| Q-005 | Library roots | One. | SPEC-001 |
| Q-008 | Additional fields | None for now. | SPEC-002 |
| Q-009 | Protect manual edits | Covered by SRC-05 (now Must). | SRC-05 |
| Q-010 | CAD-to-printable relation | Not now. | SPEC-003 |
| Q-015 | Keywords | Flat; no foundry tag import. | KEY-09 (Won't) |
| Q-017 | 3MF plates | All objects together. | PRV-02 |
| Q-021 | Several files to slicer | Later (answer given as second "Q-025", to be confirmed). Obsolete: SPEC-010 withdrawn 2026-12-14. | SLC-08 (Deferred) |
| Q-025 | Bulk import | Copy. | ADD-32 |
| Q-057 | "Without subcategory" too | Yes. | OVR-14 |
| Q-058 | Several file types selected | One of them is enough (OR). | OVR-08 |
| Q-059 | Remember grid/list | Cookie. | OVR-07 |
| Q-060 | "Without printable file" | No; withdrawn. | OVR-08a |
| Q-061 | When to build overview additions | Step 1b. | roadmap |
| Q-062 | Picker: native or built-in | Built-in (B), reversible. | ADR-0002, SET-09 |
| Q-063 | Reuse picker | Yes. | ADD-20 |
| Q-064 | Picker content | Hidden off with switch; directories (and applications for slicer). | SET-13, SET-14 |
| Q-065 | When | Step 1b. | roadmap |
| Q-066 | Confirmation before creating | No; created on Save, notice beforehand. | SET-15, SET-16 |
| Q-067 | Missing parents | Created too. | SET-15 |
| Q-068 | Missing library at start | Never automatic; "Create it" action. | SET-19, LIB-11 |
| Q-069 | New folder in picker | Yes, Should. | SET-18 |
| Q-070 | `--library` with missing path | Refused. | RUN-07 |
| Q-071 | When | Step 1c. | roadmap |
| Q-072 | Files of a folder to add (2026-12-14) | Only files directly in it, for now. | ADD-43 |
| Q-073 | Folders in or outside the library | Import from anywhere on the disk (copy); not adoption inside the library. | ADD-40 to ADD-47 |
| Q-074 | When | Step 1d, before step 2. | roadmap |
| Q-075 | Picker marks existing models | OK; superseded by Q-077 after Q-073. | Q-077 |
| Q-076 | Categories from the source path | Parent and grandparent names, always editable; hint for categories that do not exist yet. | ADD-41, ADD-42 |
| Q-077 | Picker marks folders with model files | Not needed. | - |
| P-01 | "Without subcategory" only when its count is above 0 | Change the spec (2026-12-14). | OVR-14 |
| P-02 | Live search dropped by filter links | Fix, in step 2. | OVR-04, AC-2a |
| P-03 | Windows/Linux tested by simulation only | Acceptable until step 6. | SPEC-028 |
| P-04 | Picker lists folders of the whole computer | Keep. | ADR-0002 |
| P-05 | No test for Ctrl+C during an import | Add a test, minor, in step 2. | SPEC-004 AC-16 |
| P-06 | POST without Origin header accepted | Keep. | ADR-0001 |
| Q-078 | Split step 2 | Yes, into individual sub-steps wherever there is no dependency (2026-12-14). | roadmap 2a to 2j |
| Q-079 | Details page parts depending on later steps | Moved to those steps. | DET-03, DET-07 to DET-09, DET-15 |
| Q-080 | System trash | Postponed into a deferred spec; "show in file manager" instead. | SPEC-029, FIL-09 |
| Q-081 | Markdown description | Plain text now; Markdown deferred. | DET-10, SPEC-030 |
| Q-082 | Sidecar changed while editing | Add the requirement. | MOD-09 |
| Q-083 | Source link | Opens in a new browser tab. | DET-06 |
| Q-091 | Appearance wording | "Light", "Dark", "Follow system". | APP-01 |
| Q-092 | Appearance storage | Settings file. | APP-04 |
| Q-093 | Appearance on first start | Settings page only; first start follows the system. | APP-07 |
| Q-094 | Which models have no sub-parts? | Those where no printable format (extension, case ignored) occurs twice, e.g. one STL, or one STL plus one 3MF; other files do not matter (user, 2026-12-14). CAD files count too, see Q-098. | PRT-11 |
| Q-095 | Part names on single-part models | Not shown: no part-name section, no Part column, no grouping by part, no orphaned part names; stored part names stay in the sidecar untouched. | PRT-11, D-6 |
| Q-096 | Rename of single-part models | Renamed right away to `<title>.<extension>`; no part names are created from old names. | LIB-14, PRT-10 |
| Q-097 | Other files of single-part models on rename | Unchanged: renamed to `<title> - <part name>.<extension>` with the part name stored, as for all models (user, 2026-12-14). | LIB-14 |
| Q-098 | Do CAD files count for single-part? | Yes: a model is single-part when no CAD format and no printable format occurs twice. This replaces the condition "at least one printable file" of Q-094 (user, 2026-12-14). | PRT-11 |
| Q-103 | Rescan on a details page: only that model folder? | No: one icon in the top bar that does different things depending on the page would surprise, and a rescan of one folder would miss changes elsewhere. The icon always rescans the whole library and returns to the page it was used on (user's fallback, 2026-12-15). | OVR-11 |
| Q-104 | Original title: keep? | No, not needed (user, 2026-12-15): not shown, edited, fetched or searched. Values in existing sidecars stay untouched (MOD-07). | MOD-04, OVR-04, DET-05, SRC-03 |
| Q-105 | Details page: collapse the model ID under "More information" as well? | Yes (user, 2026-12-15). | DET-02a |
| Q-106 | Thumbnails only after a model was shown once? | No: the overview renders missing thumbnails of visible cards in the background (user, 2026-12-15). | PRV-04 |
| Q-109 | Starting preview: first printable file (DET-03) or first 3MF, then STL (PRV-05)? | Follow PRV-05 (user, 2026-12-15). | DET-03 |
| Q-108 | Layout of the 3D view and choosing the previewed file? | View at the top right of the details page; preview icon per STL/3MF row; thumbnail file chosen on the edit page (user, 2026-12-15). | PRV-11, DET-03, DET-09 |
| Q-107 | Size limit above which an STL or 3MF is previewed only on demand? | 300 MB (user, 2026-12-15). Measured on an Apple M1 Pro: about 0.3 s for 100 MB, 0.6 s for 200 MB; memory is the larger concern. | PRV-07 |
| Q-110 | Choose the thumbnail file in the 3D view instead of on the edit page? | Yes: "Use as thumbnail" in the bar below the view, saved at once; "Automatic" removes the choice; the edit page no longer offers it (user, 2026-12-15). | DET-09, PRV-11, SPEC-009 D-7 |
| Q-111 | Where do "current thumbnail" and "automatic" go; when is "automatic" shown? | File list: the current-thumbnail icon in the thumbnail's row, left of its preview icon; the automatic icon always in the file list's header line, active when the choice is automatic, a button otherwise (user, 2026-12-15). | SPEC-009 D-7, DET-09 |
| Q-112 | Discovery: adopt candidates automatically? (revisits Q-013 "on-demand discovery") | Yes: a rescan started with the rescan button adopts every candidate that can be adopted; adopted models are labelled for later cleanup; candidates that cannot be adopted (nested, too deep) are shown as warnings. App start adopts nothing. Ignore list not needed (ADD-05 withdrawn); link-file URLs stored directly; no folder renames on adoption; bulk import proposes categories as the folder import; duplicate warning (ADD-26) deferred; groups (SPEC-014) come before step 6 (user, 2026-12-15). Label: keyword "auto-adopted"; "Remove from all models" on the Keywords page (KEY-10), both in step 4a (SPEC-004 D-10, D-11, confirmed by the user). | SPEC-004 ADD-01 to ADD-09, ADD-23, ADD-26; LIB-13; CAT-08 |
| Q-113 | Groups: how are existing group folders recognised on a rescan? | Automatically at the third level (category / subcategory / group) only, labelled "auto-adopted"; groups at other levels need marking by the user (user, 2026-12-16; marking: Q-123). | SPEC-014 GRP-11, GRP-19 |
| Q-114 | Groups: metadata and own files of a group (e.g. a combined 3MF)? | One record with the fields of a model; member folders are not models and not shown in the overview, but sections of the file list; thumbnail from the group's own files first. File actions in member folders: delete, rename, add, tidy (user, 2026-12-16). Revised by Q-127. | SPEC-014 GRP-04, GRP-09, GRP-13 to GRP-16 |
| Q-115 | Groups: may groups be nested? | No (user, 2026-12-16). | SPEC-014 GRP-10 |
| Q-124 | Groups: separate source links and licence per member? | Yes: source links, creator and licence per member, stored in the group record keyed by member folder name (user, 2026-12-16). Revised by Q-127. | SPEC-014 GRP-20, GRP-21 |
| Q-121 | Groups: names of files in member folders on tidying and title change? | Members have names of their own, and tidying applies them; in step 5 the name is the folder name (user, 2026-12-16). A title change of the group leaves member files unchanged (proposal in SPEC-014 GRP-16, to be approved with the spec). Revised by Q-127. | SPEC-014 GRP-16, GRP-22 |
| Q-122 | Groups: rename or create member folders? | Not now (user, 2026-12-16). Revised by Q-127. | SPEC-014 GRP-22 |
| Q-123 | Groups: mark folders at other levels as group? | Deferred (user, 2026-12-16); withdrawn (user, 2026-12-26). | SPEC-014 GRP-19 |
| Q-125 | Groups: orphaned member entry? | "Assign to folder" and "Drop" in the problem list (user, 2026-12-16). Revised by Q-127. | SPEC-014 GRP-21 |
| Q-127 | Groups: store member data in the group record, or give each member its own file? | Each member folder has an ordinary model sidecar; membership follows the location (no keyword); the group record holds id, title, description, thumbnail, part names of the group's own files and timestamps; members have their own details and edit pages; their title can be changed, which renames their folder (user, 2026-12-16). | SPEC-014 GRP-04, GRP-09 to GRP-16, GRP-20 to GRP-25 |
| Q-128 | Groups: keep or remove a group whose last member is gone? | Remove it, but only when no member and no own file is left; right after a deletion in the app and on a rescan. A group with only its own files left is reported as "Group without members" (user, 2026-12-16). | SPEC-014 GRP-18, GRP-26 |
| Q-129 | Groups in "Import folder"? (Droid7 was imported as one model without its sub-folders.) | A folder with model files and model sub-folders is imported as a group; a list of folders directly in the chosen folder can be imported as one group; deeper in a list, the rule of the rescan (third level) applies relative to the chosen folder; built next as step 5b, the group pages become 5c (user, 2026-12-16). | SPEC-014 GRP-27 to GRP-31; SPEC-004 ADD-48 |
| Q-130 | Groups: what do overview counts count? Split the group pages? | Cards: a group counts once (result count, category tree, file type filter); the Keywords page counts models. Pages split into 5c (overview, viewing) and 5d (editing) (user, 2026-12-16). | SPEC-014 GRP-04 |
| Q-131 | Other files in single-part models keep long names when tidied (e.g. a Printables `.webloc`), and part names cannot be edited there. How should they be named? | Only in single-part models (multi-part models can use part names). If the file is the only other file of its extension and its part name (or old name minus old title) has more than one word, it becomes `<title>.<extension>` without part name; single-word names (README, LICENSE) keep `<title> - <word>` (user, 2026-12-16). Spec change approved 2026-12-16; built in step 5e. | SPEC-001 LIB-14, AC-23; SPEC-034 AC-8 |
| Q-132 | Groups: create a new group from scratch? Turn a model into a group? | (a) A group is always created with its first member, so empty-group removal (Q-128) stays; (A) turning a model into a group makes it the first member: a group folder takes its place, the model folder moves in unchanged. Collected with GRP-02, GRP-03, GRP-22 in SPEC-035, built as step 5f (user, 2026-12-16). | SPEC-035 MEM-01; SPEC-014 |
| Q-133 | Move page as the one place for "Into a new group" and "Into a group" (targets: category / subcategory, existing group, new group)? | Yes: one move page with three kinds of target; the details page keeps its single move icon (user, 2026-12-16). | SPEC-035 |
| Q-134 | Is "New model in this group" / "Import a folder into this group" on the group page enough, with existing models moved in from their own move page? | Yes: the group page offers new model and import into the group; existing models are moved in from their own move page; a model picker is deferred (user, 2026-12-16). | SPEC-035 |
| Q-135 | Move page: hide targets that are not possible? May a member start a new group? | No hiding: every target is shown, unavailable ones disabled with the reason (principle of least surprise). Members can start a new group; it is created next to their current group, as groups are not nested (user, 2026-12-17; place confirmed). | SPEC-035 MEM-01, MEM-08 |
| Q-019 | Technical spike on foundry access | Done 2026-12-17: all three foundries answer non-browser clients with a bot-protection challenge (403); the client is not disguised as a browser. The user then withdrew the metadata fetch ("Manual is good enough.", 2026-12-17). | SPEC-008 Withdrawn |
| Q-126 | Metadata fetch per group member? | Moot: the fetch was withdrawn (user, 2026-12-17). | SPEC-014 GRP-23 Withdrawn |
| Q-136 | Keep the offline license summary (SRC-12) after the fetch was withdrawn? | Keep it and put it on the roadmap (user, 2026-12-17). | SPEC-036; roadmap step 6b |
| Q-137 | Field `metadata_fetched_at` and the row "Metadata fetched"? | Remove both; one-time cleanup of the sidecars, then forget the field ever existed ("we are in trial mode and unpublished"; user, 2026-12-17). No cleanup in the app: the user's library was cleaned once by hand (user, 2026-12-17). | SPEC-002 MOD-10, SPEC-006 DET-02a |
| Q-138 | Where do the Windows and Linux tests run? | GitHub Actions, public repository; the user creates the repository and connects the remote (user, 2026-12-17). | SPEC-028 |
| Q-139 | Matching a license value to the built-in list? | A few accepted spellings per entry, compared ignoring case, spaces and hyphens; taken from the collection (user, 2026-12-17). | SPEC-036 LCS-05 |
| Q-140 | Suggest the known licenses on the edit page while typing? | Yes; free text stays possible (user, 2026-12-17). | SPEC-036 LCS-06 |
| Q-141 | Scope of the "build process"? | Tests plus `uv build` on Linux; releases stay manual for now (user, 2026-12-17). | SPEC-028 XPT-08 |
| Q-142 | License of the project? | GNU GPL version 3, file `LICENSE.md` (user, 2026-12-17; first CC BY-NC-SA 4.0, changed the same day). Notice "version 3 or (at your option) any later version" kept (user, 2026-12-17). | LICENSE.md |
| Q-143 | Link for CC values without a version? | Version-less address (leads to 4.0) with a note (user, 2026-12-17). | SPEC-036 LCS-07 |
| Q-144 | Link for licenses whose terms differ by foundry? | No link, with a note (user, 2026-12-17). | SPEC-036 LCS-08 |
| Q-145 | Public Domain and BSD without license text? | No summaries at all; summaries dropped (user, 2026-12-17). | SPEC-036 LCS-09 |
| Q-146 | Approve the license list? | Okay; less common licenses left out, no summaries (user, 2026-12-17). | SPEC-036 |
| Q-147 | Which licenses are left out as less common? | GPL, LGPL, BSD and both Commercial Use licenses; the list keeps the six CC licenses, CC0, Public Domain and the Standard Digital File License (user, 2026-12-17). | SPEC-036 |
| Q-148 | License logos on the details page? | CC 88x31 buttons as SVG for the six CC licenses and CC0; the CC "Public Domain" button for Public Domain; for the Standard Digital File License an own button in the style of the CC0 button, with the foundry's initial instead of the 0 and "STANDARD LICENSE" (user, 2026-12-17). Without a source link the button with an empty circle; the button is an SVG file (user, 2026-12-17). | SPEC-036 LCS-10 to LCS-13 |
| Q-149 | Where does the license button go, so that it does not push the rows apart? | A: to the right of Creator and License, spanning both rows, directly after the longer value; the note runs below the button (approved by the user 2026-12-17). B (small 80x15 buttons) and C (next to the title) were not chosen; D (below the fields) is out (user, 2026-12-17). | SPEC-036 LCS-14 |
| Q-084 | Own creations: dedicated field or keyword? | Neither: the reserved creator value "Own creation" (user, 2026-12-17). | SPEC-031 OWN-01 |
| Q-085 | Removing the own-creation mark: creator empty or restored? | Empty; the user replaces or clears the value (user, 2026-12-17). | SPEC-031 OWN-02 |
| Q-086 | Marking a model that has a creator: remove on save or refuse? | Replace; entering the reserved value does that, no notice needed (user, 2026-12-17). | SPEC-031 OWN-02 |
| Q-087 | Metadata fetch for own creations | Moot: SPEC-008 withdrawn (2026-12-17). | SPEC-031 |
| Q-088 | Display "Own creation" or a configurable own name? | "Own creation" (user, 2026-12-17). | SPEC-031 OWN-03 |
| Q-089 | Marker on overview cards and in the list view? | Yes, a tool-like icon, a hammer (user, 2026-12-17). | SPEC-031 OWN-05 |
| Q-099 | Default state of a new own creation? | Moot (Q-151). | SPEC-031 |
| Q-100 | Fields an unpublished creation does not need? | None; published creations need license and source links too (user, 2026-12-17). | SPEC-031 |
| Q-101 | Setting to unpublished: remove or hide license and links? | Neither; unpublished creations may have them, e.g. remodels (user, 2026-12-17). | SPEC-031 |
| Q-102 | Filter by published / unpublished? | No (user, 2026-12-17); moot after Q-151. | SPEC-031 |
| Q-150 | Own creations and groups? | The mark is set on members; a group card shows the icon and matches the filter when at least one member is an own creation (user, 2026-12-17). | SPEC-031 OWN-04, OWN-05, OWN-09 |
| Q-151 | How are mark and published / unpublished set on the edit page? | Published / unpublished is not modelled; keywords suffice (user, 2026-12-17). Former OWN-06 to OWN-08 withdrawn. | SPEC-031 |
| Q-152 | Search: should "own creation" find own creations? | Yes, no exception: the reserved creator value is searched like any creator name (user, 2026-12-17; first answered "no" before Q-084). | SPEC-031 OWN-07 |
| Q-153 | Set the own-creation mark during import? | No, edit page only (user, 2026-12-17). | SPEC-031 OWN-08 |
| Q-154 | What does a launcher start? | The installed 3D Butler: the Python environment it runs in (user, 2026-12-17). Revisited 2026-12-18: both, launchers first (SPEC-016), then downloadable applications (SPEC-038). | SPEC-016 LCH-07; SPEC-038 |
| Q-155 | How is a launcher created and removed? | Both: settings page and command options (user, 2026-12-17). | SPEC-016 LCH-06 |
| Q-156 | How is 3D Butler stopped without a terminal? | "Quit" in the web interface (user, 2026-12-17); also in the tray menu. | SPEC-016 LCH-08 |
| Q-157 | Where do terminal messages go from a launcher? | Log file; system dialog for a failed start (user, 2026-12-17). | SPEC-016 LCH-09 |
| Q-158 | Tray icon and start at login in step 8? | Tray icon (LCH-04) in step 8; start at login (LCH-05) deferred (user, 2026-12-17), withdrawn (user, 2026-12-26). | SPEC-016 LCH-04, LCH-05 |
| Q-159 | Application icon? | Own simple icon; requirements for a final icon listed in the spec (user, 2026-12-17). | SPEC-016 LCH-11 |
| Q-160 | Sub-steps and manual checks? | 8a common + macOS, 8b Windows, 8c Linux; Linux checked by the user, Windows checked by hand (user, 2026-12-17; awaiting feedback from users, 2026-12-19). | SPEC-016 |
| Q-161 | Launcher while 3D Butler runs? | Opens the browser on the running instance (user, 2026-12-17). | SPEC-016 LCH-10 |
| Q-162 | Tray icon also when started from the terminal? | Yes, always; no option (user, 2026-12-17). | SPEC-016 LCH-04 |
| Q-163 | New dependencies pystray and Pillow? | Accepted (user, 2026-12-17); ADR-0001 amended in 8a. | SPEC-016 LCH-04, ADR-0001 |
| Q-164 | Linux desktop for the manual check? | KDE Plasma (user, 2026-12-17). | SPEC-016 AC-6 |
| Q-165 | Place of "Quit" in the web interface? | Power icon in the top bar next to settings, with confirmation (user, 2026-12-17). | SPEC-016 LCH-08 |
| Q-166 | Prepare the macOS bundle at build time? | Fixed parts prepared in the package, path written on creation; downloadable bundles in SPEC-038 (user, 2026-12-18). | SPEC-016 LCH-01, LCH-07 |
| Q-167 | Tray and menu bar without a monochrome icon? | Use the coloured icon; refinements deferred in SPEC-037 (user, 2026-12-18). | SPEC-016 LCH-11, SPEC-037 |
| Q-172 | Dock click while running opens a new tab each time; what should it do? | It keeps opening a tab; a page cannot bring its tab to the front. Pages left open show a notice (LCH-14); an own window is SPEC-039, a step of its own (user, 2026-12-18). | SPEC-016 LCH-10; SPEC-039 |
| Q-173 | Pages left open after 3D Butler stops? | A notice; "Reload" once it runs again; no automatic reload (user, 2026-12-18). | SPEC-016 LCH-14, AC-11 |
| Q-174 | What does the page show after "Quit" in the web interface? | The same notice and behaviour as a page that finds 3D Butler stopped by other means (user, 2026-12-18). | SPEC-016 LCH-08, AC-8 |
| Q-179 | Keep a menu bar / tray icon? | No, on no system; macOS keeps the Dock integration with its own event loop; pystray and Pillow removed; proper handling with the own window (user, 2026-12-18). | SPEC-016 LCH-04, LCH-11; ADR-0001 |
| Q-180 | Linux application: an AppImage creates no applications menu entry (APP-03); how does the entry come about? | Flatpak instead of AppImage; it is installed and creates the entry (user, 2026-12-18). | SPEC-038 APP-03; ADR-0003 |
| Q-181 | Linux Flatpak: which folders may 3D Butler read and write in its sandbox? | The whole system (`filesystem=host`), so a library on a NAS works wherever it is mounted; session bus, X11, sound and GPU access removed (user, 2026-12-18). | SPEC-038 decisions for 8f |
| Q-184 | Name shown to people: "3DButler" or "3D Butler"? | "3D Butler" with a space in every readable text (pages, dialogs, application and menu names, README, specs); technical names stay (command `3dbutler`, package, settings folder `3DButler`, log file, bundle identifiers, repository). Launchers created under the old name are replaced; downloads are named `3D-Butler-<version>…` (user, 2026-12-18). | All specs; SPEC-016 LCH-06; SPEC-038 |
| Q-189 | Menu categories of the Linux launcher and the Flatpak (Desktop Menu Specification)? | Main category `Graphics`, additional categories `Viewer` and `Engineering` (user, 2026-12-18; before: `Graphics;3DGraphics;`). | SPEC-016 (8c); SPEC-038 (8f) |
| Q-185 | Which loose files form one model, and what is its title? | One model per file name without extension (ignoring case); title = that name; other files of the same name move along. (user, 2026-12-18). | SPEC-041 |
| Q-186 | Also "Delete all empty folders" at once? | Yes, with one confirmation listing the folders. (user, 2026-12-18). | SPEC-041 |
| Q-187 | After a fix, update the problems list directly or rescan? | Rescan after each action. (user, 2026-12-18). | SPEC-041 |
| Q-188 | "Delete folder" for a folder whose only content is hidden (e.g. `.git`)? | Only folders holding nothing but ignored files; never a hidden subfolder. (user, 2026-12-18). | SPEC-041 |
| Q-190 | Also offer "Create model folder(s)" for model files in a category folder that holds model folders (reported as LIB-13)? | Yes, for the loose model files only; existing model folders untouched. (user, 2026-12-18). | SPEC-041 |
| Q-168 | Packaging tool for the downloadable applications? | A spike at the start of 8d decides (PyInstaller, Briefcase or another); recorded in an ADR (user, 2026-12-18). | SPEC-038 |
| Q-169 | Sign the applications? | Unsigned at first; the README explains the warnings; signing when public interest shows (user, 2026-12-18). | SPEC-038 APP-06 |
| Q-170 | Download formats? | Decided with the spike; one file per system (user, 2026-12-18). | SPEC-038 APP-01 |
| Q-171 | Sub-steps and checks? | 8d macOS, 8e Windows, 8f Linux; checks by hand as in Q-160 (user, 2026-12-18). | SPEC-038 |
| Q-116 | Tidying file names: scope, places and confirmation? | Tidying applies the full rules of a title change (other files included) with the current title, so the model need not be renamed away and back; edit-page action with a confirmation page, row icon with a dialog (user, 2026-12-16). | SPEC-034 |
| Q-117 | Rename a single file to a freely typed name? | Not at this point (user, 2026-12-16). | SPEC-034 |
| Q-118 | Deleting files and models: delete for good (standard library) or system trash (Send2Trash)? Places? | Delete for good, standard library only (option A); files and models are deleted on the edit page; deleting whole models included now (user, 2026-12-16). Revisits Q-080. | SPEC-029 |
| Q-119 | Bulk import of large collections: category per folder editable in the list (A), or proposals from the path, one optional setting for all, corrections afterwards with "Move" (B)? | B (user, 2026-12-16). No cancelling of a running import. Label (ADD-27, "auto-adopted"), progress (ADD-28) and the wording of ADD-25 decided by the user 2026-12-16. | SPEC-004 ADD-23, ADD-27, ADD-28 |
| Q-120 | Folder import and bulk import: one action? Buttons on the overview? | One "Import folder" action: a folder with model files directly in it becomes one model (editable preview), otherwise the model folders below it are listed. One "Import" button with a menu "New model" / "Import folder" (user, 2026-12-16). | SPEC-004 ADD-48; SPEC-005 OVR-17 |
| Q-090 | Remove the slicer setting from the code | Yes, removed (2026-12-14). | SPEC-011, ADR-0002 |
| -- | Category concept | Folders above a model are category and subcategory, acting as special keywords. | SPEC-017 |
| -- | Technology stack | Accepted. | ADR-0001 |
| -- | Test policy | Tests before production code; code only valid when all tests pass. | CLAUDE.md |
