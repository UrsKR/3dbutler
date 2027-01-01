# SPEC-080: Reading details for existing models

- Status: Approved (user, 2027-01-01); roadmap step 38
- Owner: (user)
- Related: areas "Adding and importing" (RDM-01 to RDM-14), "Details pages and editing" (DET-02, OWN-01), "Library, records and deleting" (LIB-12, LIB-16); SPEC-079

## Purpose

Only new models get details from their files. Whoever had a library before this was possible would have to add their models again. They can now have the
files read on request. Suggested in pull request 1.

## User story

As a maker with a large library, I want 3D Butler to fill the empty fields of my models from their files, so that I do not have to do it one by one.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| EXD-01 | On request, 3D Butler reads the files of one model or of all models in the library and looks for creator, license, source links and description. The rules are those for new models. | Must |
| EXD-02 | It happens only on request, never at the start or at a rescan. This changes RDM-03, which still holds for everything else. | Must |
| EXD-03 | Before anything is written, a page lists the models for which something was found, each with the details that would be entered. Each model has a tick, set at first. Without finds, it says so. | Must |
| EXD-04 | Only empty fields are filled. Source links are only added to a model that has none. Title, keywords, category and thumbnail stay. | Must |
| EXD-05 | Members of groups are included, and named with their group. | Must |
| EXD-06 | If a record was changed after the list was made, only the fields that are still empty are filled. A model that is gone or cannot be written is named with the reason, and the others are filled all the same. | Must |
| EXD-07 | Afterwards, 3D Butler says how many models were filled. What was filled counts as a change of the model. | Should |
| EXD-08 | While a large library is read, the page shows the progress. | Should |
| EXD-09 | Own creations (OWN-01) are left out, since their files can hold a license or link of something else. | Must |
| EXD-10 | For all models, this is offered in the settings; for a single one on its page, under "More information". | Must |

## Acceptance criteria

- **AC-1** (EXD-01, EXD-03): Given a model without details and with the README and license file of Thingiverse, when its files are read, then the page shows creator, source link, license and
  description, and the record is unchanged. After confirming, they are in the record.
- **AC-2** (EXD-03): Given three models with finds, when one tick is removed and the rest confirmed, then only two are filled.
- **AC-3** (EXD-04): Given a model with its own creator and one source link, and files that name others and a license, then only the license is offered.
- **AC-4** (EXD-02): Given such models, when 3D Butler is started or the library is rescanned, then no record changes.
- **AC-5** (EXD-05): Given a member "Clip" of the group "Shelf" with finds, then the list names "Clip" and "Shelf".
- **AC-6** (EXD-06): Given the creator was entered by hand after the list was made, then it stays. Given the record of another model cannot be written, then the page names it, and the others are filled.
- **AC-7** (EXD-03): Given nothing is found in the library, then the page says so and has nothing to confirm.
- **AC-8** (EXD-09): Given an own creation with a 3MF file that names a license, then it is not in the list.
- **AC-9** (EXD-10): Given a library with a model, then the settings offer to read the files of all models, and the page of the model offers it for this one only after "More information"
  is opened.

## Out of scope

- Replacing details that are there.
- Titles and categories from files (RDM-11, PCA-07).

## Open questions

None. Q-553 and Q-554 were answered by the user (2027-01-01); see `specs/open-questions.md`.
