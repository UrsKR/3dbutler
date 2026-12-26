# SPEC-007: Keywords

- Status: Implemented (KEY-10 in step 4a, 2026-12-16; everything else 2026-12-15; deferred and withdrawn requirements excluded). Earlier: Approved (2026-12-14, scope of build step 2 per docs/roadmap.md).
  Revised 2026-12-14 (build steps 2d, 2e, decided by the user): editing on the edit page, keywords page, rename and merge details.
- Related: SPEC-002, SPEC-005, SPEC-006

## Purpose

Keywords make models findable across directories.

## User story

As a maker, I want to tag models with keywords like "desk", "gridfinity" or
"gift", so that I can find all models for a purpose regardless of where they
are stored.

## Relation to categories

Category and subcategory (SPEC-017) act as special keywords: one each per
model, derived from the location, and shown in the keyword list marked as
such (CAT-11). Ordinary keywords are many per model and stored in the sidecar.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| KEY-01 | The system shall allow any number of keywords per model. | Must |
| KEY-02 | The system shall store keywords as free text, trimmed, with whitespace collapsed. Comparison is case-insensitive; the spelling first used is kept for display. | Must |
| KEY-03 | The system shall prevent duplicate keywords on the same model (case-insensitive). | Must |
| KEY-04 | The system shall suggest existing keywords while typing (autocomplete). Keywords are edited on the model's edit page (DET-05, with the MOD-09 check): the current keywords are shown as chips with a remove button; typing a keyword and pressing Enter or a comma adds it. Text left in the input is added on saving. Since step 25c (SPEC-063 INE-09) keywords are edited only in the keyword panel (SPEC-051 KWO-02, KWO-08), no longer on the edit page. | Must |
| KEY-04a | When a keyword is added to a model and the library already uses it in another spelling (ignoring case), the existing spelling is used (KEY-02). | Must |
| KEY-05 | The system shall list all keywords in use with the number of models per keyword on a "Keywords" page, reachable from the overview. Each entry links to the overview filtered by it. The overview's keyword filter lists ordinary keywords only. Since step 25d the link is the number of models (SPEC-063 INE-25). | Should |
| KEY-06 | The system shall allow renaming a keyword across all models, on the Keywords page. A rename that only changes the spelling (e.g. "desk" to "Desk") is allowed. Afterwards the page reports how many models were changed. The button "Rename" is a checkmark next to the field, shown while the pointer is over the row or the field has the focus; Enter renames as well (user, 2026-12-26). Since step 25d a click on the keyword opens a panel for renaming, in place of the field and the checkmark (SPEC-063 INE-25). | Should |
| KEY-07 | The system shall allow merging two keywords into one across all models: renaming a keyword to the name of another existing keyword (ignoring case) merges them; a model that had both keeps one. | Could |
| KEY-08 | Keywords on groups. | Deferred (SPEC-014) |
| KEY-09 | Import of foundry tags as keywords. | Won't (Q-015) |
| KEY-10 | The system shall allow removing a keyword from all models at once, on the Keywords page. Before anything is changed, the user confirms a question that names the keyword and the number of models affected. Afterwards the page reports how many models were changed. The action is a trash icon with "Remove <keyword> from all models" as tooltip and accessible name (user, 2026-12-26). Use case: clearing the label "auto-adopted" after cleanup (SPEC-004 ADD-08, D-11; user, 2026-12-15). | Must |

## Acceptance criteria

- **AC-1** (KEY-02, KEY-03): Given a model with keyword "Desk", when the user adds "desk ", then no second keyword is added.
- **AC-2** (KEY-04): Given keywords "desk" and "design" exist, when the user types "de", then both are suggested.
- **AC-3** (KEY-06): Given 5 models with "gridfnity", when the keyword is renamed to "gridfinity", then all 5 sidecars contain "gridfinity".
- **AC-4** (KEY-04, CAT-11; since SPEC-062 TRL-12 without the category chips): Given model "Lid rack" in `Home / Kitchen` with keyword "gift", when its edit page opens, then "gift" is a removable chip and "Home" and "Kitchen" are marked chips without a remove button.
- **AC-5** (KEY-04a): Given another model uses "desk", when the user adds "DESK" to a model and saves, then the model's sidecar contains "desk".
- **AC-6** (KEY-07): Given model A has "gridfnity" and "gridfinity" and model B has "gridfnity", when "gridfnity" is renamed to "gridfinity", then A has "gridfinity" once, B has "gridfinity", and the page reports 2 changed models.
- **AC-8** (KEY-10): Given 3 models with "auto-adopted", when the user removes the keyword from all models and confirms, then no sidecar contains "auto-adopted" any more, the keyword is no longer listed, and the page reports 3 changed models; when the user cancels instead, nothing changes.
- **AC-7** (withdrawn with CAT-11, see SPEC-062 AC-10): Given models in `Home` and `Home / Kitchen`, when the Keywords page opens, then "Home" (category) and "Home / Kitchen" (subcategory) are listed, marked, with their numbers of models and without a rename action.

## Open questions

- Q-015: answered: flat keywords; no import of foundry tags.
