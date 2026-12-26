# SPEC-037: Icon refinements

- Status: Draft; roadmap step 31 (user, 2026-12-26); to be refined. Earlier: Deferred (user, 2026-12-18: to be done when
  public interest shows that the tool is relevant; not needed for the user's own use)
- Owner: (user)
- Related: SPEC-016 (launchers, LCH-04, LCH-11), Q-167

## Purpose

The application icon supplied on 2026-12-18 (`src/threedbutler/icons/`) meets the size requirements
of all three systems. Three refinements would make it look right everywhere; they are noted here so
that they are not lost.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| ICN-01 | Small sizes: 16, 24 and 32 px get a simplified drawing instead of the reduced illustration, e.g. only the glowing polyhedron or the bow tie on the dark background, with stronger contrast. At 16 and 24 px the current icon reads as a dark square with a light-blue centre. | Draft |
| ICN-02 | macOS margins: the macOS icon (ICNS) leaves a transparent margin around the artwork as other macOS application icons do, so that it does not look larger than them in the Dock and in Finder. The current artwork fills the whole square except for slightly rounded corners. The exact grid (size of the artwork within 1024 x 1024 px, corner shape) is to be taken from Apple's Human Interface Guidelines "App icons" (to verify; the page could not be read automatically on 2026-12-17). | Draft |
| ICN-03 | Menu bar and tray: a monochrome variant (silhouette on a transparent background). macOS: a "template image" (black with alpha; the system colours it for light and dark menu bars; size to verify). Windows tray: 16, 20, 24, 32, 40, 48 and 64 px for display scales 100 % to 400 % (Microsoft Learn). Linux: depends on the desktop, often 22 or 24 px (to verify). Moot while there is no menu bar or tray icon (SPEC-016 Q-179, 2026-12-18); kept for a later tray icon. | Deferred (no tray icon) |
| ICN-04 | The refined files replace those in `src/threedbutler/icons/` with the same names and formats (SPEC-016 "Application icon"); the README there is updated. | Draft |

## Out of scope

- A new icon design.

## Open questions

- None yet.
