# SPEC-028: Automated tests on Windows and Linux

- Status: Approved, built 2026-12-17 (all jobs green on Linux, Windows and macOS, AC-3); awaiting review by the user (build step 6a; GitHub Actions with a public repository, Q-138, user 2026-12-17)
- Related: NFR-04, ADR-0001

## Purpose

3DButler targets macOS, Windows and Linux (NFR-04), but development runs on
macOS only. Until this spec is implemented, Windows and Linux support is built
with care but not verified by tests.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| XPT-01 | The complete automated test suite shall run on macOS, Windows and Linux on every change pushed to the shared repository. | Must |
| XPT-02 | Platform-specific code (default paths, launching programs, link file formats, file name rules) shall have tests that run on the respective platform. | Must |
| XPT-03 | A failing test on any platform shall be visible before the change is merged. | Must |
| XPT-04 | The tests shall run on GitHub Actions in a public repository on GitHub, on hosted runners for Linux, Windows and macOS, on every push and pull request (Q-138). | Must |
| XPT-05 | Each run shall install the locked dependencies with uv (`uv.lock`), run ruff, run the backend tests with pytest, install the Playwright browser and run the UI acceptance tests (marker `ui`). | Must |
| XPT-06 | The workflow shall use no secrets and need no access to anything outside the repository; tests use generated fixtures only (CLAUDE.md). | Must |
| XPT-07 | Tests that fail on Windows or Linux in the first run are fixed in step 6a; where the fix changes behaviour, the affected spec is changed first (CLAUDE.md rule 5). | Must |
| XPT-08 | Each run shall also build the package with `uv build` on Linux, as a check that packaging works. Releases are made manually by the user; the workflow creates none (Q-141). | Must |

Until this spec is implemented, platform-specific code for Windows and Linux is tested with simulated platforms on macOS only (P-03, accepted 2026-12-14).

## Acceptance criteria

- **AC-1** (XPT-01, XPT-04, XPT-05): Given a push to the GitHub repository, then a workflow run starts with one job each for Linux, Windows and macOS, and each job runs ruff, the backend tests and the UI tests.
- **AC-2** (XPT-03): Given a test fails on one platform, then that job and the run are shown as failed on the commit and on the pull request.
- **AC-3** (XPT-07): At the end of step 6a, all jobs pass.

## Open questions

- Q-138: answered: GitHub Actions, public repository; the user creates the repository and connects the remote (2026-12-17).
- Q-141: answered: tests plus `uv build` on Linux; releases stay manual (user, 2026-12-17). XPT-08.
- Q-142: answered: GNU GPL version 3, in `LICENSE.md` (user, 2026-12-17; first CC BY-NC-SA 4.0, changed the same day).

