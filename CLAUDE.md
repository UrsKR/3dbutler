# 3D Butler – Working Agreements for Claude

3D Butler is a locally run application for managing 3D printing models
(CAD sources and printable files). This file records how we work on it.

## Process: spec-driven development

1. **Specs first.** Every feature is described in `specs/` before any code is written. `specs/areas/` says how 3D Butler
   works today; a planned feature has a spec of its own until it is built and is then merged into its area.
   The specs are the source of truth; code follows the specs, not the other way round.
2. **Clarify, don't invent.** Open questions are recorded in the spec they belong to
   and collected in `specs/open-questions.md`. Claude asks the user instead of guessing.
   No made-up facts about external sites, file formats or tools: mark them as
   "to verify" until confirmed.
3. **Approval gate.** A spec moves from `Draft` to `Approved` only after the user
   explicitly approves it. Claude **asks before implementing** anything, even an
   approved spec.
4. **Traceability.** Code, tests and commits reference requirement IDs
   (e.g. `LIB-03`). Every acceptance criterion gets at least one automated test
   where feasible.
5. **Change the spec, then the code.** If implementation reveals a gap or a
   contradiction, update the spec (and get approval) before changing behaviour.
6. **Test first (mandatory).** Tests are written before the production code they
   cover. Production code is not considered valid until all tests pass. No
   requirement counts as implemented while any test fails.
7. **Simplicity first.** When in doubt, choose the simpler solution and defer
   the rest into a separate spec with status `Deferred`.
8. **Refactoring tests (mandatory).** Every refactoring of a test follows this order (user, 2026-12-26):
   1. Make a small change to the production code so that the test must fail.
   2. See it fail.
   3. Refactor the test, without touching the production code.
   4. See it fail again, at the same check.
   5. Revert the change of point 1.
   6. See it pass.

   If it does not fail in 4 or does not pass in 6, the refactoring has broken the test and is reverted. The changes of
   point 1 are made in a copy outside the repository. This applies to every test, including those that are only moved or
   renamed, except where only comments or docstrings change (Q-497). Tests with the same name that check different things
   get different names.
9. **Arrange, Act, Assert (mandatory).** Every new test, and every old test that is touched, has exactly these three
   steps in this order; neither blank lines nor comments need to mark them (user, 2027-01-01;
   [article](https://automationpanda.com/2020/07/07/arrange-act-assert-a-pattern-for-writing-good-tests/)):
   1. Arrange: set up the state of the system.
   2. Act: perform the action or actions being tested.
   3. Assert: check that the new state of the system is as expected.

   No further action follows an assertion: that is a test of its own. Tests that need the same setup share it in a
   fixture, and whatever would survive a test is cleaned up in a shared teardown. Waiting for the page in a browser test
   is part of the step it belongs to, not an assertion. Splitting an old test is a refactoring (point 8); every check of
   the old test is still made afterwards.

Spec status values: `Draft` -> `In Review` -> `Approved` -> `Implemented` (or `Deferred`, or
`Withdrawn` when the user drops a spec; it is then deleted and listed with the reason in `docs/roadmap.md`).
`Partly implemented` marks a spec whose requirements are spread over several build
steps and not all built yet; the status line names what is still open (user, 2026-12-15).

### Roadmap and overview of the specs (user, 2026-12-30)

- `specs/README.md` gives the general overview: how specs are written, the areas, and where earlier specs went. It has no
  lists of planned, deferred or withdrawn features; those are in `docs/roadmap.md`.
- `docs/roadmap.md` describes planned, deferred and withdrawn features in words and never references their specs, neither by number nor by link. The
  spec names its roadmap step in its status line once the step has a number.
- Planned steps have no numbers: "Next" in the roadmap is a list in the intended order. A step gets the next free number when
  work on it starts, and keeps it once done. Until then, no file names a number for it (user, 2027-01-01).
- "Done" in the roadmap has exactly one entry per numbered step. Sub-steps such as 27a to 27c are consolidated into it
  as soon as they are done, with the range of versions.

## Hard constraints (from the user)

- Runs entirely locally. No internet access required for any function; the app
  has no network feature (loading metadata from websites was withdrawn 2026-12-17).
- Technology stack: `docs/adr/ADR-0001-technology-stack.md` (status: Accepted).
  Local web app, UI in the user's browser.
- The library directory structure must stay usable without 3D Butler running
  (the user already keeps a collection in this structure).
- **The user's real collection (its path is in the git-ignored `CLAUDE.local.md`) is read-only for all
  development work.** Claude may list and read it to check assumptions, but
  never writes, moves, renames or deletes anything there, and never points
  tests, dev servers or scripts at it in a writing mode. Tests use generated
  fixtures in temporary directories. Only the finished application may write
  there, and only if the user configures it as library root.
- **No personal data in the public record** (user, 2026-12-19). The repository is public. Files,
  commit messages and GitHub texts never mention people around the user (e.g. who tests what) or the
  user's own folders, folder names and file names. Facts checked against the user's data are written
  in general terms ("a model folder with STL and 3MF files"); examples and test fixtures use invented
  names. The author's name and GitHub account in licence and package metadata are intended.
  Details about the collection are kept in the git-ignored `local/collection-notes.md`; public files
  refer to it where needed.
- Testing (Q-027): backend tests with pytest, UI acceptance tests with
  Playwright. Visual quality of the 3D view is covered by smoke tests
  (file loads, dimensions correct); the user reports visual defects manually.
- Target platforms from the start: macOS, Windows, Linux (Q-002). Platform-
  specific behaviour (paths, launching programs) goes behind a small platform
  layer. Tests run locally on macOS and on GitHub Actions on Linux, Windows and
  macOS for every push (XPT-01).
- Build order and current step: `docs/roadmap.md`.
- Before asking for the go on a build step, check `specs/open-questions.md` for a
  section "To ask again before <the step, in words> starts" and raise every point in it.
- All third-party frontend assets are bundled locally (no CDNs).

## Communication style

- Professional tone, no emojis.
- English for code, specs and documentation.
- Texts shown to the user are grammatically correct (NFR-11); counts with nouns go through
  `threedbutler.text.plural` (template filter `plural`), never ad-hoc `"s" if ...`.

## Repository layout

```
CLAUDE.md                 this file
README.md                 short project description
specs/README.md           spec process, overview of the areas, where the earlier specs went
specs/_template.md        template for new specs
specs/areas/              how 3D Butler works today, one spec per area
specs/SPEC-*.md           planned and deferred features
specs/deferred.md         smaller deferred ideas without a spec
specs/open-questions.md   all open questions, consolidated
docs/adr/                 architecture decision records (ADR-0001 stack, ADR-0002 path picker,
                          ADR-0003 packaging tool, ADR-0004 own window)
tools/                    helper scripts for checks by hand (e.g. window_check.py) and for making bundled pictures (make_pen_cursor.py)
docs/roadmap.md           what is planned (in order), deferred, done and withdrawn
```

Source code directories are created once the technology ADR is accepted.
