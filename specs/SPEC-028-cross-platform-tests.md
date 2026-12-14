# SPEC-028: Automated tests on Windows and Linux

- Status: Draft (planned for build step 6, decision 2026-12-13)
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

Until this spec is implemented, platform-specific code for Windows and Linux is tested with simulated platforms on macOS only (P-03, accepted 2026-12-14).

## Open questions

- Which service runs the tests (e.g. GitHub Actions)? Requires a hosted repository.
