# SPEC-039: Own application window

- Status: Draft (created 2026-12-18 at the user's request, Q-172; scheduled as build step 10; to be refined)
- Owner: (user)
- Related: SPEC-016 (launchers, LCH-10, LCH-14), SPEC-038 (downloadable applications), ADR-0001
  (alternatives: "wrapping the same web UI (e.g. pywebview) if a separate window is wanted", Q-022),
  ADR-0002 (path picker), SPEC-009 (3D preview)

## Purpose

3D Butler shows its pages in a browser tab. A click on its Dock icon cannot bring that tab to the
front, so each click opens another tab (Q-172). In its own window, 3D Butler behaves like other
desktop applications: the Dock, Start menu or launcher brings the one window to the front.

## User story

As a maker, I want 3D Butler to open in its own window, so that clicking its icon shows me the
open 3D Butler instead of adding browser tabs.

## Requirements (proposal, to be refined)

| ID | Requirement | Priority |
|----|-------------|----------|
| WIN-01 | 3D Butler shows its pages in a window of its own, with its name and icon, on macOS, Windows and Linux; the pages are the same as in the browser. | Must |
| WIN-02 | Starting 3D Butler, a launcher or clicking its Dock icon while it runs brings that window to the front; no second window and no browser tab open. | Must |
| WIN-03 | Links to other sites (source links, license links) open in the default browser, not in the window. | Must |
| WIN-04 | The 3D preview (SPEC-009), the confirmation dialogs and the path picker (ADR-0002) work in the window as in the browser (to verify per system). | Must |
| WIN-05 | What closing the window does (quit 3D Butler, or keep it running in the background) is decided in Q-176. A program with a window has a taskbar button on Windows and Linux, which 3D Butler lacks without it (SPEC-016 Q-179). | Must |
| WIN-06 | Whether 3D Butler stays usable in the browser as well is decided in Q-177. | Should |

## Acceptance criteria (to be written with the refined requirements)

- **AC-1** (WIN-02): Given 3D Butler runs with its window behind other windows, when its Dock icon is clicked, then the window comes to the front and no browser tab opens.

## Technical notes (to verify)

- Candidate library: pywebview, which shows web pages in the system's web view: WebKit on macOS;
  on Windows and Linux the engines it uses (e.g. Edge WebView2, GTK or Qt WebKit) are to verify,
  as are its license, its maintenance and WebGL support in each engine.
- On Linux the web view may need system packages (GTK or Qt); this affects the install
  instructions (SPEC-016 LCH-13) and the downloadable applications (SPEC-038).
- The server and the Dock integration on macOS (SPEC-016 LCH-04) stay; the window replaces the browser tab.
  There is no tray icon (SPEC-016 Q-179); whether the window brings one back is part of Q-176.

## Out of scope

- A user interface other than the existing pages.
- Several windows.

## Open questions

- Q-175: Which library (pywebview or another)? Proposal: a spike at the start of the step on all three
  systems (3D preview, links, path picker), recorded in an ADR.
- Q-176: Closing the window: quit 3D Butler, or keep it running in the background (which on Windows and
  Linux would need a tray icon again)? Proposal: quit on Windows and Linux; on macOS keep it running
  in the Dock until "Quit", as macOS applications do.
- Q-177: Keep the browser as an option? Proposal: yes, e.g. a menu entry "Open in browser".
- Q-178: Order: build it as step 10 (after the file types), or before or together with the
  downloadable applications (SPEC-038), whose packaging would then include the window? Proposal:
  decide after SPEC-038's packaging spike (Q-168).
