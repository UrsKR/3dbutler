# Editing in place

- Status: Implemented (approved by the user 2026-12-26; the corrections of Q-441 and Q-442 are in version 1.4.5)
- Replaces: the common parts of SPEC-048, SPEC-051, SPEC-062 and SPEC-063
- Used by: categories; keywords; details pages and editing

## Purpose

What the user sees can be changed where it is shown, with a click and without a form for everything. This spec holds what is
the same wherever this is possible. The areas say what can be changed, which rules hold for the value, and what differs.

## Terms

- **Place:** what is clicked to change something: a category, keywords, a title, or the label of a field.
- **Panel:** the small box that opens there.

## Requirements

### The place

| ID | Requirement | Priority |
|----|-------------|----------|
| INE-04 | A place is highlighted under the pointer: light blue, a category yellow, with a thin gray outline. The highlight leaves some room to the left of a category, on a card and in the list as much as on a details page. Nothing moves. | Must |
| INE-12 | Where there is no category, no keyword or no description yet, the place says "Add category", "Add keywords" or "Add description". This is shown while the pointer is over the card, the row or the upper part of the details page, or while the place has the focus. | Must |
| INE-14 | Over a place, the pointer is a pen. Links, icons and other buttons keep the hand. Where the pen cannot be shown, the hand appears. | Should |
| INE-15 | With the setting "Force system cursor", the hand of the system is shown in place of the pen. It is off at first. | Must |
| INE-31 | Every place can be reached with Tab and opened with Enter. For screen readers, its name says what is changed and of what, e.g. "Change category of <title>" or "Edit keywords of <title>". | Must |
| INE-13 | Without JavaScript, the values are plain text and links, and cannot be edited. | Should |

### The panel

| ID | Requirement | Priority |
|----|-------------|----------|
| INE-32 | A click on a place opens its panel over the page; nothing on the page moves. The panel shows the present value, and its field has the focus. A second click on the place closes it. Only one panel is open at a time. | Must |
| INE-05 | A panel has "Save" and "Cancel". Enter saves in a field of one line, Cmd+Enter or Ctrl+Enter in every field. Esc and "Cancel" close the panel without saving, and the place has the focus again. If nothing was changed, saving does the same. | Must |
| INE-35 | If the panel was opened with the mouse, the place is not marked after closing, although it has the focus. As soon as a key is pressed, it is marked as usual. | Must |
| INE-33 | A click outside closes the panel if nothing was changed. Otherwise it stays open, says "Save or cancel your changes first.", and the click does nothing else, except on a link to another page. | Must |
| INE-34 | If saving is refused or fails, nothing is changed. The panel stays open with the reason and with what was typed. | Must |
| INE-07 | Only what was edited is saved. On the overview, and for the fields and keywords on a details page, the page is not loaded again: filters, search, scroll position and the 3D view stay. A card that no longer matches the filter stays until the overview is loaded or filtered again. | Must |

## Acceptance criteria

| ID | For | Given / When / Then |
|----|-----|---------------------|
| AC-EDT-01 | INE-04, INE-12 | Given a model without category and keywords, then "Add category" and "Add keywords" appear on its card only under the pointer or with the focus. A category under the pointer turns yellow, keywords turn light blue, both with a gray outline, and nothing moves. The room to the left of the category is the same on a card, in the list and on the details page. |
| AC-EDT-02 | INE-31, INE-32, INE-05 | When the user goes to a place with Tab and presses Enter, then its panel is open with the focus in its field. After Esc, nothing is changed, and the place has the focus. |
| AC-EDT-03 | INE-32 | Given an open panel without changes, when another place is clicked, then only the panel of that place is open. |
| AC-EDT-04 | INE-33 | Given a changed text in the panel of a field, a category, a level or the name of a keyword, when the user clicks outside, also on another place, then the panel is still open with the text and says "Save or cancel your changes first.", and nothing else happens. Without a change, it closes. |
| AC-EDT-05 | INE-34 | Given a source link `ftp://example.org/x`, when it is saved, then nothing is changed, and the panel names it and keeps the text. |
| AC-EDT-06 | INE-07 | Given the overview filtered by Home / Slatwall and scrolled down, when the category of "Hook" is changed on its card, then the card shows the new path and stays, and filter and scroll position are the same. |
| AC-EDT-07 | INE-14, INE-15 | Given a license that is a link, then the pointer is a pen over "License" and a hand over the link. With "Force system cursor", it is a hand over both. |
| AC-EDT-08 | INE-13 | Given JavaScript is off, then category, keywords and fields are shown as plain text and links. |
| AC-EDT-09 | INE-34 | Given the new name "gift, wall" for a keyword, when it is saved, then the panel says that a keyword cannot contain a comma and keeps the text. |
| AC-EDT-10 | INE-35 | Given the Categories page, when "Home" is clicked and Esc is pressed, then "Home" looks as before. When the pointer is then over "Garden", only "Garden" has a pen. When "Home" was opened with Enter instead, it is marked after Esc. |

## Decisions

- **Keywords are saved at once,** without "Save", since tagging many models should be quick. So INE-05 and INE-33 do not hold
  for their panel; KEY-04 and KWO-02 say what holds instead.
- **A category is yellow, everything else blue,** so that the category is not taken for a keyword next to it.
- **The pen icon in the result heading is no place:** it opens the category panel for a level (DEP-08). The rules for
  the place do not hold for it, those for the panel do. Its page is loaded again, since the level has a new path.
- **A card stays although it no longer matches the filter,** so that nothing jumps away while the user is working on it.

## Out of scope

- What can be edited on a details page, and by which click: area "Details pages and editing".
- Dialogs: area "Dialogs, appearance, guidance".

## Open questions

None. Q-441 and Q-442 were answered by the user (2026-12-26); see `specs/open-questions.md`.
