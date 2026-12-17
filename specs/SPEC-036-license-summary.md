# SPEC-036: License summary

- Status: Approved (user, 2026-12-17; build step 6b)
- Owner: (user)
- Related: SPEC-002 (license field), SPEC-006 DET-05, DET-15, SPEC-008 (withdrawn; origin of SRC-12), SPEC-019

## Purpose

A license value such as "CC BY-NC-SA 4.0" says little at a glance. The details
page shows what it means in plain words, with a link to the full text, so that
the obligations of a downloaded model are not overlooked. Taken over from
SPEC-008 SRC-12 (confirmed Q-048) when the metadata fetch was withdrawn; kept
by the user 2026-12-17 (Q-136). Works entirely offline (NFR-01).

## User story

As a maker, I want to see what a model's license allows and requires, so that
I respect it when I print, share or sell.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| LCS-01 | The system shall show the license of a model as a short summary of its terms (e.g. "attribution required, no commercial use") and a link to the license text, for a built-in list of common licenses (Creative Commons variants, GPL, MIT, and the standard licenses offered by printables.com, makerworld.com and thingiverse.com; list compiled from the values found in the user's collection). (Former SRC-12, Q-048.) | Must |
| LCS-02 | The built-in list is bundled with the application; showing the summary needs no internet access (NFR-01). The license link opens only when the user clicks it. | Must |
| LCS-03 | A license value that matches no entry of the list is shown as text only, as today. | Must |
| LCS-04 | The license stays a free text field on the edit page (DET-05); the summary is derived from it and never stored. | Must |
| LCS-05 | A license value matches a list entry when it equals one of the entry's accepted spellings, ignoring case, spaces and hyphens. The spellings are taken from the license values found in the user's collection (read only) and the licenses the three foundries offer (Q-139). | Must |
| LCS-06 | The license field on the edit page shall suggest the licenses of the list while typing, as the category field does; any other text can still be entered (Q-140). | Should |

## Acceptance criteria

- **AC-1** (LCS-01): Given a model with the license "CC BY-NC 4.0", when its details page opens, then the page shows the license, a summary naming attribution and no commercial use, and a link to the license text.
- **AC-2** (LCS-03): Given a model with the license "My own terms", when its details page opens, then the license is shown as text, without summary and link.
- **AC-3** (LCS-02): The list is part of the application files; no request leaves the machine when the page opens.
- **AC-4** (LCS-04): Given the summary is shown, when the sidecar is read, then it contains only the license value as entered.
- **AC-5** (LCS-05): Given the license "cc by-nc 4.0" or "CC-BY-NC 4.0", then the same summary as for "CC BY-NC 4.0" is shown.
- **AC-6** (LCS-06): Given the edit page, when the user types "CC BY" in the license field, then the matching licenses of the list are suggested.

## Out of scope

- Recognising a license in `LICENSE*` files (SPEC-019 RDM-03, deferred).
- Legal advice: the summary is a reading aid; the linked text is authoritative.

## Open questions

- Q-139: answered: accepted spellings, compared ignoring case, spaces and hyphens (LCS-05).
- Q-140: answered: yes (LCS-06).
