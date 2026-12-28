# SPEC-067: Adding a model from the library to a group

- Status: In Review; roadmap step 26a
- Owner: (user)
- Related: areas "Groups" (MEM-02, MEM-05, MEM-06, MEM-08), "Adding and importing" (DLG-20, DLG-23, DLG-37, ADD-47, ADD-55),
  "Dialogs, appearance, guidance" (DLG-01 to DLG-17), "Overview" (OVR-04), "Library, records and deleting" (LIB-19)

## Purpose

On the page of a group, the user can add a model that is in the library already, not only a new one. Until now, this is
possible only from the page of that model ("Add to a group").

## User story

As a user who looks at a group and notices that a model of the library belongs to it, I want to choose this model right there, so
that I need not leave the group and look for the model first.

## Requirements

### Page one: which model

| ID | Requirement | Priority |
|----|-------------|----------|
| MEM-09 | "Add model to this group" opens a dialog that names the group and offers two choices: "A model from the library" and "A new model". Each says in a few words what it does. Choosing one leads straight to page two, without another button. | Must |
| MEM-10 | If every model of the library is in a group, "A model from the library" is disabled, and the reason is given. | Must |

### Page two: a model from the library

| ID | Requirement | Priority |
|----|-------------|----------|
| MEM-11 | A list shows all models that are not in a group, sorted by title, each with thumbnail, title and category. A search field above it has the focus and finds the same as the search of the overview (OVR-04). If nothing matches, the list says so. | Must |
| MEM-12 | The user selects one model. The main button "Add to group" is disabled until one is selected. A model that is selected but no longer matches the search is not selected any more. | Must |
| MEM-13 | "Add to group" moves the model into the group as in MEM-02: its folder is moved unchanged, and its details and the address of its page stay. The dialog says beforehand that the folder moves and that the model then has the category of the group. A folder of the same name in the group is refused as in MEM-06, with the reason in the dialog. | Must |
| MEM-14 | Afterwards, the page of the group is shown with the new member (DLG-03). | Must |

### Page two: a new model

| ID | Requirement | Priority |
|----|-------------|----------|
| MEM-15 | "A new model" leads to "Add model" as it is now, with the group in place of the category (DLG-23) and the link to "Add folder" (DLG-37). | Must |

### Both pages

| ID | Requirement | Priority |
|----|-------------|----------|
| MEM-16 | Page two has "Back" on the left, which leads to page one; what was entered is lost. This also applies to "Add folder" when it was opened from the page of a group. "Cancel" and Esc close the dialog. | Must |

## Changes to the areas

When this is built, these requirements change:

- MEM-05: "Add model to this group" offers new models and those of the library.
- MEM-08: the sentence "The page of a group has no such action." is dropped.

## Acceptance criteria

In all of them, the library has the group "Shelf" in Home with the member "Hook", and the models "Lid rack" in Home / Kitchen and
"Cable Clip" in Workshop, which are not in a group.

- **AC-1** (MEM-09): Given the page of "Shelf", when "Add model to this group" is chosen, then the dialog names "Shelf" and offers
  the two choices. Choosing either shows its page two in the same dialog.
- **AC-2** (MEM-11): Given page two for the library, then it lists "Cable Clip" and "Lid rack" with their categories, but not
  "Hook". When "kitchen" is typed, only "Lid rack" is left; with "zzz", the list says that no model matches.
- **AC-3** (MEM-13, MEM-14): Given "Lid rack" is selected, when "Add to group" is chosen, then its folder is
  `Home/Shelf/Lid rack/` with unchanged files and record, the address of its page is the same, and the page of "Shelf" shows it
  as a member. `Home/Kitchen/`, now empty, is gone (LIB-19).
- **AC-4** (MEM-13): Given `Home/Shelf/lid rack/` exists already, when "Lid rack" is to be added, then nothing is moved, and the
  dialog stays open and names the folder.
- **AC-5** (MEM-12): Given no model is selected, then "Add to group" is disabled. Given "Lid rack" is selected, when "clip" is typed,
  then nothing is selected, and the button is disabled again.
- **AC-6** (MEM-10): Given all models are in groups, then "A model from the library" is disabled with the reason, and "A new model"
  can be chosen.
- **AC-7** (MEM-15): Given "A new model", when "Bin" is added there, then it is a member of "Shelf", and its page is shown, as before.
- **AC-8** (MEM-16): Given either page two, when "Back" is chosen, then page one is shown. When Esc is pressed, then the dialog is
  closed and nothing is changed.
- **AC-9** (MEM-11, NFR-08): Given 1,000 models that are not in a group, then the list and each search result are there within a
  second.

## Decisions

- **One model at a time** (user, 2026-12-28). Several at once are deferred.
- **Members of other groups are not offered** (user, 2026-12-28). They can still be moved with "Change group" on their own page.
- **The page of the group follows** (user, 2026-12-28), since the user was working on it and the model has its details already. After
  adding a new model, it is still the page of the model (ADD-47).
- **The two choices are buttons, not a selection with "Next",** so that adding a new model takes only one click more than before.
- **"Add model" in the top bar stays as it is.** Without a group, there is nothing to choose.

## Out of scope

- Adding several models at once, and members of other groups (see `specs/deferred.md`).
- Offering in the question of ADD-55 to move the model that is there into the group instead of adding it again.
- Starting a new group from the overview.

## Open questions

None. Q-509 to Q-511 were answered by the user (2026-12-28); see `specs/open-questions.md`.
