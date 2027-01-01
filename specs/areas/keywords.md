# Keywords

- Status: Implemented (approved by the user 2026-12-26; its corrections are in version 1.4.2)
- Replaces: SPEC-007, SPEC-051, SPEC-071 (except the Categories page), and the Keywords page of SPEC-063
- Based on: editing in place (`editing-in-place.md`)
- Related: library, records and deleting (MOD-09); categories; groups (GRP-04, GRP-13); adding and importing; overview
  (filter and search); details pages and editing

## Purpose

A category says where a model is stored. Keywords say what else there is to know about it, e.g. "gift", "desk" or
"gridfinity", so that all models for a purpose can be found, wherever they are.

## Requirements

### Keywords of a model

| ID | Requirement | Priority |
|----|-------------|----------|
| KEY-01 | A model can have any number of keywords. They are kept in its record in the order in which they were added. | Must |
| KEY-02 | A keyword is any text without a comma. Spaces at its start and end are left out, and several in a row become one. Upper and lower case make no difference: "Desk" and "desk" are the same keyword. | Must |
| KEY-03 | A model has each keyword only once. Keywords typed into a record by hand are read by the rules of KEY-02 and KEY-03, too; the file is changed only when the model is changed the next time. | Must |
| KEY-04a | If the library uses a keyword already, its spelling there is used for the models it is added to. | Must |

### Changing the keywords of a model

| ID | Requirement | Priority |
|----|-------------|----------|
| KWO-01 | On the cards and rows of the overview and on the page of a model, the keywords are edited in place (area "Editing in place"). The panel shows the keywords, each with a button to remove it, and a field to add some. It has no "Save" and "Cancel". | Must |
| KEY-04 | While typing, the keywords used in the library are suggested. Enter or a comma adds the keyword; several can be added at once, separated by commas. Text left in the field is added when the panel is closed by a click elsewhere; Esc discards it. | Must |
| KWO-02 | Every change is saved at once; only the keywords are changed. If the record was changed elsewhere meanwhile, nothing is saved, and the panel says so and shows the present keywords (MOD-09). | Must |
| KWO-09 | The keywords of a group are those of its members and cannot be edited there. A tooltip says so, the pointer is a crossed-out pen, with "Force system cursor" (INE-15) the system's sign for "not allowed", and the background turns light red, not light blue as for a model. | Must |

### The Keywords page

| ID | Requirement | Priority |
|----|-------------|----------|
| KEY-05 | The Keywords page, which the side bar leads to (OVR-40), lists all keywords in alphabetical order with the number of their models. The members of a group count one by one. The number leads to the overview, filtered by the keyword. | Should |
| KEY-06 | A keyword can be renamed for all models. This can also change only its spelling, e.g. from "desk" to "Desk". An empty name and a name with a comma are refused. | Should |
| KEY-07 | If the new name is that of another keyword, the two are merged, in the spelling of that keyword; the panel for renaming says so beforehand. | Could |
| INE-25 | A click on a keyword opens a panel for renaming (area "Editing in place"). After saving, the new list is shown with the message of KEY-11. | Must |
| INE-30 | A pen icon appears behind the keyword while the pointer is on its row or it has the focus. | Must |
| KEY-10 | A keyword can be removed from all models. The question before that names the keyword and the number of models. | Must |
| KEY-11 | After renaming, merging and removing, the page says how many models were changed. If the record of a model cannot be read or written, the others are changed nevertheless, and the page names this model and the reason. If no model has the keyword any more, the page says so. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-KEY-01 | KEY-02, KEY-03 | Given a model with "Desk", when "desk " is added, then it still has only "Desk". |
| AC-KEY-02 | KEY-04a | Given another model has "desk", when "DESK" is added to a model, then its record says "desk". |
| AC-KEY-03 | KEY-04 | Given the keywords "desk" and "design", when the user types "de", then both are suggested. When "pantry, gift" and Enter are typed, then both are added. |
| AC-KEY-04 | KEY-04 | Given "pantry" is typed in the panel, when the user clicks elsewhere, then the model has "pantry". When the user presses Esc instead, it does not. |
| AC-KEY-05 | KWO-01, KWO-02 | Given the overview, when "kitchen" is added on the card "Lid rack", then the card and the record have it. When "gift" is removed there, it is gone from both. |
| AC-KEY-06 | KWO-01 | Given the page of "Lid rack" with "gift", when the user clicks "gift" and adds "kitchen", then the page shows both without being loaded again. |
| AC-KEY-07 | KWO-02 | Given the record was changed by hand after the overview was loaded, when the panel is opened, then it shows the present keywords and says that they were changed elsewhere. Given it was changed while the panel is open, when a keyword is added, then nothing is overwritten, and the panel says so. |
| AC-KEY-10 | KWO-09 | Given the group "Gear Kit", whose member has "gears", when the pointer is over "gears" on its card, then the pointer is a crossed-out pen, the tooltip says that keywords come from the members, and a click opens nothing. |
| AC-KEY-11 | KEY-05 | Given "wall" on one model and on two members of a group, then the Keywords page shows "3 models". The link leads to the overview with the model and the group, where the side bar says "wall 2". |
| AC-KEY-12 | KEY-06, KEY-11, INE-25 | Given 5 models with "gridfnity", when the user clicks it, types "gridfinity" and presses Enter, then all 5 records say "gridfinity", and the page says "Renamed “gridfnity” to “gridfinity” in 5 models.". |
| AC-KEY-13 | KEY-07 | Given model A with "gridfnity" and "gridfinity" and model B with "gridfnity", when "gridfnity" is renamed to "gridfinity", then both have "gridfinity" once. The same happens when it is renamed to "GridFinity". |
| AC-KEY-14 | KEY-10, KEY-11 | Given 3 models with "auto-adopted", when the user removes it and confirms, then no record has it, it is no longer listed, and the page says that 3 models were changed. When the user cancels, nothing is changed. |
| AC-KEY-15 | KEY-11 | Given 3 models with "gift", when it is renamed or removed and the record of the second cannot be written, then the first and the third are changed, and the page names the second and the reason. |
| AC-KEY-16 | KEY-02, KEY-06 | When "gift" is renamed to "gift, wall", then nothing is changed, and the panel says that a keyword cannot contain a comma (AC-EDT-09). |
| AC-KEY-17 | KEY-04a | Given "desk" is used in the library, when a folder whose record has "DESK" is imported, then the record of the new model says "desk". |
| AC-KEY-18 | KEY-03 | Given a record with "Desk", "desk" and " a  b " typed by hand, then the model has "Desk" and "a b", counts once for "Desk", and "a b" can be renamed. |

## Decisions

- **A click on the keywords opens the panel,** so that no card needs another icon. There is no menu on the right mouse
  button, because it would replace that of the browser and cannot be seen.
- **Keywords have no levels.** Categories have them.

## Out of scope

- Changing the keywords of several models at once: SPEC-057 (deferred).
- Keywords of a group itself: see area "Groups".
- Taking over tags from other sources as keywords.

## Open questions

None. Q-416 to Q-423 were answered by the user (2026-12-26); see `specs/open-questions.md`.
