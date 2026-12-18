# SPEC-042: Languages of the user interface

- Status: Deferred (user, 2026-12-18; not on the roadmap yet)
- Owner: (user)
- Related: NFR-11 (grammatically correct texts, `plural`), SPEC-031 (OWN-01 to OWN-03, "Own creation"),
  SPEC-004 (D-10, the keyword "auto-adopted"), SPEC-011 (settings page), SPEC-016 (launcher names,
  failure dialog), SPEC-038 (application metadata), NFR-05 (library readable without 3D Butler)

## Purpose

Show 3D Butler in the user's language, chosen on the settings page.

## User story

As a maker who prefers another language than English, I want to choose the language of 3D Butler, so
that pages, messages and dialogs are in my language.

## Requirements (draft)

| ID | Requirement | Priority |
|----|-------------|----------|
| I18N-01 | All texts 3D Butler shows (pages, messages, dialogs, confirmations, the failure dialog of LCH-09) come from translations; English is the source language. Which languages: Q-191. | Must |
| I18N-02 | The settings page offers a language selector; the choice is stored in the settings file (SPEC-011). Default: Q-192. | Must |
| I18N-03 | Counts with nouns follow the plural rules of each language (NFR-11; `plural` becomes language-aware). | Must |
| I18N-04 | Values stored in the library stay independent of the language, so that a library reads the same in every language and without 3D Butler (NFR-05): see "Stored values" below (Q-193). | Must |
| I18N-05 | Data stays as entered: titles, descriptions, keywords, categories (folder names), creator names and license names are not translated. | Must |

## Stored values (the point raised by the user, 2026-12-18)

Two English words are written into the library by 3D Butler and compared when reading:

- **"Own creation"** (SPEC-031 OWN-01): the reserved creator value, matched ignoring case, spaces and
  hyphens (`creators.py`).
- **"auto-adopted"** (SPEC-004 D-10): the keyword the rescan gives adopted models (`discovery.py`).

Options (Q-193):

- **A. Store English, show translated (proposal):** the stored value stays "Own creation" /
  "auto-adopted"; the interface shows the translation (OWN-03 already shows a fixed spelling,
  whatever is stored). OWN-01 additionally recognises the translations of all supported languages, so
  a user typing "Eigene Kreation" marks an own creation; whether it is then stored as typed or as
  "Own creation" is part of Q-193. A library shared between people with different languages works.
- **B. Store in the chosen language:** simpler to explain, but the library then depends on the
  language: a later language change or a second user no longer recognises earlier own creations.

## Further considerations (to verify when refined)

- Technique: Python's gettext with Jinja2's i18n extension, or Babel for plural rules and formats;
  a new dependency is an ADR-0001 matter. To verify.
- Not translated: the README and documentation (English for the project, CLAUDE.md), the command and
  its options, log messages (they are for diagnosis), file and folder names.
- Launcher and application names stay "3D Butler" (a name, Q-184); the descriptions in the desktop
  entry and the Linux metadata could carry translations (to verify per system).
- Dates and numbers formatted per language.
- Tests: the existing tests check English texts; tests for another language check the selector, the
  stored values (I18N-04) and plural forms.

## Out of scope

- Translating user data (I18N-05).
- Right-to-left languages, until one is asked for.

## Open questions

- Q-191: Which languages first? Proposal: German, besides English.
- Q-192: Default language: the system's or browser's language when supported, else English; or always
  English until chosen?
- Q-193: Stored values: option A (store English, show translated, recognise translations) or B? With
  A: store a typed translation as typed, or replace it by "Own creation"?
