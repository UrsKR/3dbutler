# SPEC-058: Part names from file names by a regular expression

- Status: Deferred (user, 2026-12-23)
- Owner: (user)
- Related: SPEC-027 (PRT-01, PRT-06, PRT-08, PRT-09), SPEC-045 (part names instead of file names)

## Purpose

Models with many parts need a part name per file (PRT-01) before part names can stand in for file names
(SPEC-045) and before rule 0 of LIB-14 applies (PRT-07). Typing them one by one is slow for large part lists.
A regular expression applied to the file names finds the part names for all files at once. This generalises
PRT-06 (a part name proposed from the file name). Built in two steps: first entering the expression, then
guidance for writing it.

## User story

As a maker with a model of many parts, I want to enter a regular expression once and get the part names of
all files from their file names, so that I need not type each part name.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| PNR-01 | On a model's edit page, the part names (PRT-01) can be filled from the file names by a regular expression: the part name of each file is the text the expression captures in its file name (Q-321, Q-322). Before anything is applied, the page shows per file the part name found, or that none was found. | Must |
| PNR-02 | Applying fills the part name fields; the user can still change each field before saving, and the usual checks apply (PRT-08, PRT-09). Files the expression does not match keep their part name (Q-323). | Must |
| PNR-03 | An expression that is not valid is named with the reason, and nothing is filled. | Must |
| PNR-04 | Second step: guidance for writing the expression, for example examples taken from the model's own file names, ready-made patterns for frequent naming schemes, or building the expression from a marked part of one file name (Q-324). | Should |

## Acceptance criteria (draft)

- **AC-1** (PNR-01, PNR-02): Given the files `tray - left bracket.stl` and `tray - right bracket.stl`, when the
  expression `^tray - (.+)\.stl$` is entered, then the page shows "left bracket" and "right bracket", and after
  applying and saving these are the part names.

## Out of scope

- Renaming files by a pattern (LIB-14 handles renaming).

## Open questions

- Q-321: is "find part names" meant as deriving them from the file names (this draft), or as searching the
  existing part names of a model with a regular expression?
- Q-322: which part of the match becomes the part name: the first capture group, a named group (`(?P<part>…)`),
  or the whole match? With the file extension or without?
- Q-323: may the expression overwrite part names that are already set, or only fill empty ones?
- Q-324: which guidance first (PNR-04)?
- Q-325: also on the group page, per member, or for several models at once?
