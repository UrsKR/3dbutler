# SPEC-061: Dialogs and keyboard shortcuts

- Status: Implemented. Stage 23a (dialogs and shortcuts) built and checked by the user 2026-12-25
  (`tests/test_step_23a.py`, `tests/ui/test_ui_23a.py`). Stage 23b (review of "New model") approved and
  built 2026-12-25 and checked by the user
  (`tests/test_step_23b.py`, `tests/ui/test_ui_23b.py`). Stage 23c (review of "Add folder") approved and
  built 2026-12-25 (`tests/test_step_23c.py`, `tests/ui/test_ui_23c.py`), checked by the user
- Owner: (user)
- Related: SPEC-011 (settings), SPEC-004 (ADD-10 to ADD-13, "New model"), SPEC-006 (DET-13, unsaved changes),
  SPEC-029 (deleting), SPEC-034 (tidying), SPEC-035 (groups), SPEC-039 (own window), SPEC-051 (keyword panel),
  SPEC-048 (category panel), SPEC-050 (CLN-07), SPEC-055 (what's new)

## Purpose

Short decisions are made in a dialog over the page the user is on, and the keyboard works the same way everywhere:
Esc cancels, Cmd+Enter confirms. Today most of them are pages of their own, which lead away from the page and show no
keys.

## User story

As a user, I want to make a short decision without leaving the page and to finish it from the keyboard, so that I am
back at my work at once.

## Stage 23a: dialogs and shortcuts

### What becomes a dialog

A dialog fits one short decision, after which the user wants to be back where they were. Long lists and work that takes
several steps stay pages.

| Today a page | Stage 23a |
|---|---|
| Settings | Dialog; the first start stays a page |
| "Add to a group", "Change group" | Dialog |
| Delete a model, delete a group | Dialog |
| Tidy the file names of a model or group | Dialog |
| "Make Vase one model?", "Make Vase a group?" | Dialog |
| What's new (full history) | Dialog |
| New model | Stage 23b, so that it is not built twice |
| Edit model, edit group | Page with shortcuts (Q-360) |
| Split, combine, "Import folder", "What is this folder?" | Page with shortcuts |
| Keywords | Page as today: every row is an action of its own |

### Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| DLG-01 | The settings, choosing a group for a model, deleting a model or group, tidying file names, the question before details are lost (CLN-07) and the history of "What's new" open in a dialog over the present page. The page below keeps its place, e.g. filters and scroll position. | Must |
| DLG-02 | If something is refused, the dialog stays open with the message and everything that was entered. | Must |
| DLG-03 | After confirming, the dialog closes and the page below shows the new state. If that page no longer exists (a deleted or moved model, another library), the page is shown that follows today. | Must |
| DLG-04 | Settings: "Save" returns to the page below instead of the overview; after a change of the library, the overview is shown. Actions inside the dialog (launcher, "Ask again") leave it open. | Must |
| DLG-05 | Esc cancels, as "Cancel" does. A dialog closes at once, without asking about unsaved input (Q-361). On a page, Esc does what its "Cancel" does; so the edit pages still warn about unsaved changes (DET-13). | Must |
| DLG-06 | Esc closes only the topmost thing: first an open list of suggestions, panel, menu or the folder browser, then the dialog. | Must |
| DLG-07 | Cmd+Enter on macOS, Ctrl+Enter on Windows and Linux, presses the main button of the dialog, or of the page if no dialog is open, also from within a text field. This includes deleting (Q-362). It never does more than the button: a disabled button stays without effect, and questions are still asked. | Must |
| DLG-08 | The buttons show their keys, in the notation of the system ("⌘↩" or "Ctrl+Enter", "Esc"). Screen readers get the keys as such, not as part of the button's name. | Must |
| DLG-09 | The dialogs that exist already (confirmations, folder browser, what's new after an update) and the category and keyword panels follow DLG-05 to DLG-07, as far as they have a button to confirm or cancel. | Must |
| DLG-10 | When a dialog opens, the first field has the focus; for deleting it is "Cancel", so that a plain Enter deletes nothing. The focus stays within the dialog and returns to where it was when the dialog closes. | Must |
| DLG-11 | On the pages that stay pages, the shortcuts apply to edit model and group, split, combine, "Import folder" (when "Import" is offered) and "What is this folder?" (Cmd+Enter: "Continue", Esc: "Stop"). | Must |
| DLG-13 | The dialog to delete a model has the main button "Delete model and files", which Cmd+Enter presses, and the second button "Forget this model" in place of "Remove from 3D Butler only" (Q-363). Forgetting deletes nothing: the folder is marked as ignored (SPEC-050 CLN-06), so that the model is no longer shown and a rescan does not add it again. It is listed under "Ignored files and folders" in the settings; "Ask again" there brings it back with its details. The dialog and the message afterwards say so. | Must |
| DLG-12 | The addresses of today keep working: opened directly, or without JavaScript, they show the page as before. | Should |

### Order

1. Settings, with the shortcuts, the keys on the buttons and the existing dialogs. The user tries how it feels.
2. The other dialogs and the shortcuts on the pages.

### Acceptance criteria

- **AC-1** (DLG-01, DLG-05, DLG-10): Given a filtered overview, when the user opens the settings, changes the appearance
  and presses Esc, then the dialog closes without a question, nothing is saved, the filter is unchanged and the focus is
  on the settings icon.
- **AC-2** (DLG-04, DLG-07): Given a model's page, when the user changes the appearance in the settings and presses
  Cmd+Enter, then it is saved and the same model is shown in the new appearance.
- **AC-3** (DLG-04): When the library is changed, the overview of the new library is shown.
- **AC-4** (DLG-02): Given an invalid library path, when the user saves, then the dialog stays open with the message and
  the path.
- **AC-5** (DLG-06): Given the folder browser over the settings, when the user presses Esc, then only the folder browser
  closes.
- **AC-6** (DLG-07, DLG-10): Given the dialog to delete a model, then plain Enter deletes nothing and Cmd+Enter deletes the
  model with its files.
- **AC-10** (DLG-13): Given model "Lid rack" with keywords, when the user chooses "Forget this model", then its files and
  `3dbutler.json` are still there, it is not shown, also after a rescan, and "Ask again" in the settings brings it back
  with its keywords.
- **AC-7** (DLG-05, DET-13): Given unsaved changes on the edit page, when the user presses Esc, then the warning about
  unsaved changes appears.
- **AC-8** (DLG-08): On macOS the main button shows "⌘↩", on Windows and Linux "Ctrl+Enter".
- **AC-9** (DLG-12): Given the address of the settings, when it is opened directly, then the page is shown as before.

### Notes from building

- The settings have one row of buttons at the end, "Save" and "Cancel", which stays visible while the dialog scrolls.
- If only the appearance was changed, the page below is not loaded again, so that input typed there stays.
- A click beside a dialog does not close it.

- The deciding buttons have one order everywhere, in dialogs and on pages, as in the folder browser: "Cancel", then the
  main button, on the right; an action besides stands on the left (user, 2026-12-25).
- On a page, Esc in a field with suggestions first leaves the field, since the key may have been meant for the
  suggestions; the next Esc cancels (DLG-06).
- "New model" has the shortcuts and the order of the buttons already; the rest follows in stage 23b.
- In "Import folder", Cmd+Enter presses "Show preview" as long as there is no "Import".

### To verify while building

- Whether Esc and Cmd/Ctrl+Enter reach the page in the application's own window on all three systems (SPEC-039).
  macOS: the keys work in text fields as expected (checked by the user, 2026-12-25); Windows and Linux open.

## Stage 23b: review of "New model"

"New model" is one of the oldest parts of 3D Butler (ADD-10 to ADD-13). The user answered Q-364 to Q-368 on
2026-12-25; the stage is approved on its own.

### What it is like today

- The form asks for the title first, then category, group, files, keywords, source links and description, all at the same
  level, although only title and files are needed.
- The title has to be typed, even if the file already has the right name.
- If the import is refused (e.g. no model file among the files), the page is loaded again and the files have to be chosen
  again.
- "Cancel" always leads to the overview, even if "New model" was opened from a group.

### Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| DLG-20 | "New model" is a dialog as in stage 23a (DLG-02 to DLG-12), opened from the "Import" menu and from a group's page. "Cancel" returns to the page below. After "Create model", the new model's page is shown, as today. | Must |
| DLG-21 | The files come first. The title is proposed from the name of the first model file, without its ending, until the user has typed a title. | Must |
| DLG-22 | Always visible are files, title and category. Keywords, source links and description are in a section "More details", which is closed unless something is entered in it. | Must |
| DLG-23 | The group is asked for only if the dialog was opened from a group's page: then "Group" stands in place of the category, which comes from the group. It is shown as text and cannot be changed there (user, 2026-12-25). Otherwise there is no such field; the model can be moved into a group later (user, 2026-12-25). This changes SPEC-035 MEM-04 for "New model"; "Import folder" stays as it is. | Must |
| DLG-24 | If the import is refused, the dialog stays open and the chosen files stay chosen, with everything else that was entered. | Must |
| DLG-25 | Files can be dropped anywhere on the dialog, but not on the rest of the window (ADD-30 stays deferred otherwise). They replace the files chosen before, as choosing does. A dropped folder: DLG-26. | Must |
| DLG-26 | If a single folder without sub-folders is dropped, its files are chosen, without hidden files and those of the operating system, and the title is proposed from the folder's name. Refused with a hint to "Import folder", leaving the chosen files as they are: a folder with sub-folders, several folders, a folder together with files, and a folder with 3D Butler details, which only "Import folder" takes over. A folder without files is refused with a message (user, 2026-12-25). | Must |
| DLG-27 | Wording (user, 2026-12-25): the button "Import" of the top bar is called "Add", its entries "Add model" and "Add folder" (at first "Model" and "Folder"; changed with Q-369). "New model" is called "Add model", "Import folder" is called "Add folder"; on a group's page "Add model to this group" and "Add folder to this group". Requirements and specs written before use the old names. | Must |

### Acceptance criteria

- **AC-20** (DLG-20, DLG-21): Given the overview, when the user opens "New model" and chooses `readme.txt` and
  `cable_clip.stl`, then the title is "cable_clip"; Cmd+Enter creates the model and shows its page.
- **AC-21** (DLG-21): Given a title typed by the user, when files are chosen afterwards, then the title stays.
- **AC-22** (DLG-22, DLG-23): Opened from the overview, there is no field for a group, and "More details" is closed.
- **AC-23** (DLG-20, DLG-23): Opened from the group "Shelf", the group is named and there is neither a category nor another group to choose; "Create model"
  creates a member of "Shelf", "Cancel" leads back to the group's page.
- **AC-24** (DLG-24): Given only `readme.txt` is chosen, when the user creates the model, then the dialog shows the message,
  and `readme.txt`, title and category are still there.
- **AC-25** (DLG-25): When `cable_clip.stl` is dropped on the dialog, then it is chosen as with the file field.
- **AC-26** (DLG-26): Given the folder "Cable set" with `clip.stl`, `readme.txt` and a hidden file, when it is dropped on the
  dialog, then the two files are chosen and the title is "Cable set". Given it has a sub-folder, it is refused with the
  hint.

### To verify while building

- Whether files can be dropped on the dialog in the application's own window (SPEC-039), per system: works on macOS
  (checked by the user, 2026-12-25); Windows and Linux open. Dropping a
  folder per DLG-26: works on macOS (checked by the user, 2026-12-25).

### Built (2026-12-25)

- Opened by its address or without the dialog, the page has the same form, title proposal and drop area; only the
  chosen files are lost there on a refusal, as the browser does not keep them.
- While files are being copied, Esc and "Cancel" do not close the dialog.
- If the chosen group no longer exists, the category takes its place.
- With more than one file, the names of the chosen files are listed below the field (at most ten).

## Stage 23c: review of "Add folder"

Asked for by the user on 2026-12-25, after stage 23b, and approved the same day with the answers to Q-369 to Q-371.

### What it is like today

- "Add folder" is a page. It asks for the folder; "Show preview" loads the page again with title, category, group, the
  question "What is this folder?" if needed, the target and a table of all files.
- After a change of title, category or answer, the target shown is out of date until "Update preview" is pressed.
- A folder that holds several models leads to a list, which is worked through piece by piece (SPEC-050 CLN-14).
- The group can be chosen freely, also when coming from a group's page.

### Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| DLG-30 | "Add folder" is a dialog (DLG-02 to DLG-12), opened from the "Add" menu and from "Add model" (DLG-37), at first also from a group's page (SPEC-063 INE-29). It first asks only for the folder. Choosing one in the folder browser continues at once; after typing or pasting a path, the main button "Continue" does (Q-370; confirmed by the user after trying it, 2026-12-25). | Must |
| DLG-31 | If the folder becomes one model, the same dialog then shows title and category, proposed as today (ADD-42, SPEC-048 DEP-12), in the look of "Add model". The files are in a closed section named by their number, e.g. "12 files". What is not taken over stays visible. The folder can still be changed; that starts over with the proposals for the new one. | Must |
| DLG-32 | If it is unclear what the folder is, the dialog also asks "What is this folder?", with the answers and preselection of today (SPEC-050 CLN-18). | Must |
| DLG-33 | The path under "Will be created" and the button "Update preview" are removed. Only if the folder of the new model or group gets another name than the title, a hint below the title says so, in "Add folder" and in "Add model": "The folder will be called “Lid rack (2)”, because “Lid rack” already exists.", or "The folder will be called “A-B”, because the title is not possible as a folder name." It follows title, category and answer while they are changed. With "Several unrelated models" there is no hint, since the title becomes a category (user, 2026-12-25, after trying a line with the whole path). | Must |
| DLG-34 | A folder in which several folders are found leads from the dialog to the list, which stays a page as it is today. After adding one model, its page is shown; after "Several models" or "A group", the progress page, as today. | Must |
| DLG-35 | The group is as in DLG-23: opened from a group's page, it is shown as text in place of the category and cannot be changed; otherwise there is no such field (Q-371). This changes SPEC-035 MEM-04 for a single folder. What cannot go into a group is refused as today. | Must |
| DLG-36 | If something is refused, the dialog stays open with the message and everything that was entered. | Must |
| DLG-38 | The main button of "Add model" is called "Add model", that of "Add folder" is called "Add folder" (Q-369). The list keeps "Import selected folders". | Must |
| DLG-39 | Wording, after a first look (user, 2026-12-25): the answers to "What is this folder?" are "One model", "Several unrelated models" and "A group of related models", in the dialog, in the list and for folders in the library (SPEC-050 CLN-03; older texts there use the short names). The note above them is one line: "None of this is final. Models can be split or combined later." The hint "Proposed from the folder's path" is removed. | Must |
| DLG-37 | The link "Add folder" in "Add model" shows "Add folder" in the same dialog, with the group kept. | Should |

What happens to the files, the proposals, the recognition of models and groups and the taking over of details do not
change (SPEC-004 ADD-40 to ADD-48, SPEC-050, SPEC-059).

### Acceptance criteria

- **AC-30** (DLG-30, DLG-31): Given the overview, when the user opens "Add" > "Add folder" and chooses `Home/Kitchen/Lid rack/`
  in the folder browser, then the dialog shows title "Lid rack" and category "Home / Kitchen", and the files are in a
  closed section; Cmd+Enter adds the model and shows its page.
- **AC-31** (DLG-33): Given `Home/Lid rack/` in the library, when "Lid rack" is to be added to "Home" with "Add folder" or
  "Add model", then the hint names "Lid rack (2)"; when the title is changed to "Lid holder", then the hint disappears
  without a button being pressed.
- **AC-32** (DLG-32): Given an unclear folder, then the dialog asks what it is; with "Several models" the progress page
  follows.
- **AC-33** (DLG-34): Given a folder that holds several model folders, then the list is shown as a page.
- **AC-34** (DLG-35): Opened from the group "Shelf", the dialog names "Shelf" and has neither a category nor another group
  to choose; the model becomes a member of "Shelf". Opened from the overview, there is no field for a group.
- **AC-35** (DLG-36): Given a path that does not exist, when the user continues, then the dialog stays open with the
  message and the path.
- **AC-36** (DLG-37): Given "Add model" opened from "Shelf", when the user follows "Add folder", then the dialog shows
  "Add folder" with the group "Shelf"; Esc leads back to the group's page.

### Built (2026-12-25)

- Once a folder is recognised, its path is shown as text with "Choose another ...", which opens the folder browser there.
- While the name cannot be told (no answer yet, a category that is refused), there is no hint (DLG-33).
- After a refusal, the question what the folder is and its answer are kept too; before, they were lost in some cases.
- Esc and "Cancel" work while a folder is looked at, but not while it is being added.
- Opened by its address, "Add folder" is a page with the same steps.

### Out of scope of this stage

- Dropping a folder on "Add folder": the browser gives the page the files of a dropped folder, but not its path, which
  3D Butler needs to read the folder itself.
- A review of the list of several folders (reviewed in step 20g).

## Out of scope

- Shortcuts for other actions, e.g. to open the settings or a new model.
- A question before unsaved input in a dialog is discarded ("for now", Q-361).

## Open questions

Answered:

- Q-360: edit model and group stay pages, with the shortcuts (user, 2026-12-25).
- Q-361: Esc closes straight away, for now (user, 2026-12-25).
- Q-362: Cmd+Enter confirms deleting too (user, 2026-12-25).
- Q-363: Cmd+Enter in "Delete model" deletes for good; "Remove from 3D Butler only" becomes "Forget this model" and
  ignores the folder (user, 2026-12-25). DLG-13

- Q-364 to Q-368: answered (user, 2026-12-25): "New model" only; files first; the group only when coming from a group; files
  can be dropped on the dialog; nothing else. DLG-20 to DLG-25
- Q-369 to Q-371: answered (user, 2026-12-25): buttons and menu entries "Add model" and "Add folder"; choosing a folder
  continues at once, to be judged when built; the group only when coming from a group. DLG-27, DLG-30, DLG-35, DLG-38
