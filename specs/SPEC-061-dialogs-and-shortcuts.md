# SPEC-061: Dialogs and keyboard shortcuts

- Status: Stage 23a (dialogs and shortcuts) built 2026-12-25 (`tests/test_step_23a.py`, `tests/ui/test_ui_23a.py`); the
  settings tried by the user, the check of the other dialogs by the user open. Stage 23b (review of "New model") Draft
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

## Stage 23b: review of "New model"

"New model" is one of the oldest parts of 3D Butler (ADD-10 to ADD-13). This stage is a proposal; it is refined and approved
on its own, after 23a has been tried (Q-364 to Q-368).

### What it is like today

- The form asks for the title first, then category, group, files, keywords, source links and description, all at the same
  level, although only title and files are needed.
- The title has to be typed, even if the file already has the right name.
- If the import is refused (e.g. no model file among the files), the page is loaded again and the files have to be chosen
  again.
- "Cancel" always leads to the overview, even if "New model" was opened from a group.

### Proposed requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| DLG-20 | "New model" is a dialog as in stage 23a. "Cancel" returns to the page it was opened from. | Must |
| DLG-21 | The files come first. The title is proposed from the name of the first model file, as long as the user has not typed one. | Must |
| DLG-22 | Title and category are always visible; group, keywords, source links and description are in a section "More details" that is closed at first, and open if the dialog was opened from a group. | Should |
| DLG-23 | If the import is refused, the chosen files stay chosen. | Must |
| DLG-24 | Files can be dropped on the dialog. | Could |

## Out of scope

- Shortcuts for other actions, e.g. to open the settings or a new model.
- A question before unsaved input in a dialog is discarded ("for now", Q-361).
- A review of "Import folder" (Q-364).

## Open questions

Answered:

- Q-360: edit model and group stay pages, with the shortcuts (user, 2026-12-25).
- Q-361: Esc closes straight away, for now (user, 2026-12-25).
- Q-362: Cmd+Enter confirms deleting too (user, 2026-12-25).

- Q-363: Cmd+Enter in "Delete model" deletes for good; "Remove from 3D Butler only" becomes "Forget this model" and
  ignores the folder (user, 2026-12-25). DLG-13

Before 23b: Q-364 to Q-368, see [open-questions.md](open-questions.md).
