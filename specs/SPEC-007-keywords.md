# SPEC-007: Keywords

- Status: Approved (2026-12-14, scope of build step 2 per docs/roadmap.md).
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
| KEY-04 | The system shall suggest existing keywords while typing (autocomplete). | Must |
| KEY-05 | The system shall list all keywords in use with the number of models per keyword. | Should |
| KEY-06 | The system shall allow renaming a keyword across all models. | Should |
| KEY-07 | The system shall allow merging two keywords into one across all models. | Could |
| KEY-08 | Keywords on groups. | Deferred (SPEC-014) |
| KEY-09 | Import of foundry tags as keywords. | Won't (Q-015) |

## Acceptance criteria

- **AC-1** (KEY-02, KEY-03): Given a model with keyword "Desk", when the user adds "desk ", then no second keyword is added.
- **AC-2** (KEY-04): Given keywords "desk" and "design" exist, when the user types "de", then both are suggested.
- **AC-3** (KEY-06): Given 5 models with "gridfnity", when the keyword is renamed to "gridfinity", then all 5 sidecars contain "gridfinity".

## Open questions

- Q-015: answered: flat keywords; no import of foundry tags.
