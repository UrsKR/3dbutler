# ADR-0004: Library for the own application window

- Status: Accepted (user, 2026-12-20). Spike of sub-step 10a (Q-175): macOS checked by hand; Windows and
  Linux checked by the workflow "Window check" (`.github/workflows/window-check.yml`)
- Related: SPEC-039 (WIN-01 to WIN-11), SPEC-016 (LCH-04, LCH-08, LCH-10), SPEC-015 (RUN-01, RUN-05),
  SPEC-038 and ADR-0003 (packaging), ADR-0001 (stack), SPEC-044 (COL-05)

## Context

SPEC-039 asks for one window of 3D Butler's own, showing the existing pages. The candidate named in
ADR-0001 and Q-175 is pywebview, which shows web pages in the system's own web view.

## Facts

From the documentation (pywebview.flowrl.com) and the package metadata of pywebview 6.2.1, 2026-12-20:

- Licence BSD-3-Clause; Python 3.8 or later.
- Engines: macOS WKWebView (part of the system); Windows Edge Chromium (WebView2 runtime, .NET
  Framework 4.6.2), with pythonnet installed as a dependency; Linux Qt (`pywebview[qt]`: PyQt6 and
  PyQt6-WebEngine as wheels) or GTK (`pywebview[gtk]`: PyGObject, needs system libraries such as
  WebKit2GTK).
- `webview.start()` runs the system's application loop on the main thread and blocks until the last
  window is closed; other code (the server) runs in a thread.
- Links with `target="_blank"` open in the default browser (setting `OPEN_EXTERNAL_LINKS_IN_BROWSER`,
  on by default), on macOS for any address, including 3D Butler's own pages.
- `private_mode` is on by default: no storage survives a restart unless it is turned off.
- The `closing` event can cancel closing; windows have `show()`, `hide()`, `restore()`, `minimize()`
  and `destroy()`.

From the code of pywebview 6.2.1 for macOS (`webview/platforms/cocoa.py`), 2026-12-20:

- `show()` calls `makeKeyAndOrderFront` and activates the application: it brings the window to the
  front (WIN-02).
- Its application delegate answers "Quit" by asking every window whether it may close, and does not
  handle a click on the Dock icon (`applicationShouldHandleReopen`). A hidden window therefore stays
  hidden on a Dock click unless 3D Butler adds this.
- File inputs open the system's file dialog (`runOpenPanelWithParameters`); dropped files are passed
  on to the page.

## Spike on macOS (2026-12-20)

`tools/window_check.py` with pywebview 6.2.1 in a throwaway environment and a throwaway library, macOS
on Apple silicon, Python 3.13, renderer `wkwebview`:

| Check | Result |
|---|---|
| 3D preview of an STL (SPEC-009) | loads; dimensions "20 × 20 × 20 mm"; WebGL and WebGL 2 available |
| Confirmation dialogs (`<dialog>`, SPEC-029 D-1) | supported |
| Source link | has `target="_blank"`, so it opens in the default browser (WIN-03) |
| Browser storage after a restart (SPEC-044 COL-05) | kept with `private_mode=False`, a fixed `storage_path` and the same port; lost when the port changes (storage belongs to the address including the port) |
| Minimise, restore, bring to front | no error |

Not checkable by a script, checked by hand by the user with the built window (2026-12-20, all pass):
choosing a file in the system's dialog (FIL-05), clicking through a confirmation,
copy and paste in text fields, closing the window and a click on the Dock icon, "Quit" from the Dock,
"Open in browser" from the icon and the application menu. Dropping files was not checked (corrected
2026-12-20; recorded as checked by mistake).

## Window check on GitHub Actions (2026-12-20)

`tools/window_check.py` through `.github/workflows/window-check.yml`, two starts each, pywebview 6.2.1,
Python 3.13:

| Check | Windows Server 2025, `edgechromium` | Ubuntu, Qt (`qtwebengine`) under xvfb |
|---|---|---|
| 3D preview | loads, 20 × 20 × 20 mm, WebGL and WebGL 2 | loads, 20 × 20 × 20 mm, WebGL and WebGL 2 (see below) |
| Dialogs, file input, `target="_blank"`, `window.pywebview` | all present | all present |
| Storage after restart | kept | kept |
| Minimise, restore, to front | no error | no error |

The Linux build machine has no GPU. In a first run, Qt's Chromium refused WebGL there because its
software renderer (llvmpipe) is on Chromium's GPU blocklist. With `QTWEBENGINE_CHROMIUM_FLAGS` set to
`--ignore-gpu-blocklist` (in the workflow only, not in 3D Butler), all checks pass. On a desktop with a
graphics driver this setting is not expected to be needed; to be confirmed by a check on a Linux
desktop.

The workflow stays, started by hand when pywebview, Qt or WebView2 is updated: it checks the 3D preview,
dialogs and stored data, which the release workflow's window check does not (user, 2026-12-20).

On Linux, Qt WebEngine prints "Release of profile requested but WebEnginePage still not deleted. Expect
troubles !" when the window closes. The storage was kept nonetheless; whether the message matters is
watched in 10c.

## Decision

- Use pywebview for the window on all three systems, behind a platform layer (WIN-10).
- macOS: pywebview's application loop replaces the loop of `dock.py`; 3D Butler sets its own subclass of
  pywebview's application delegate that adds the Dock click (show the window, WIN-02, WIN-04) and makes
  "Quit" stop the server first (RUN-06). Closing the window hides it (Q-176).
- "Open in browser" is a link to the current page with `target="_blank"` (WIN-06); no server code.
- `private_mode=False` with the storage in 3D Butler's cache folder, so that state kept by the pages
  survives a restart.
- Linux: Qt (Q-220, 2026-12-20), from ready-built packages, in the Flatpak and for the command install.
  The Flatpak builds MIT Kerberos, which Qt needs and its runtime lacks (SPEC-039, Q-224).

## Consequences

- A new dependency (pywebview, BSD) with its system parts: pyobjc on macOS (already used for the Dock),
  pythonnet on Windows, Qt or GTK on Linux.
- A start without a working web view falls back to the browser (WIN-09).
- Packaging (checked for macOS 2026-12-20): pywebview needs `proxy_tools` (MIT), published as source
  only, while Briefcase installs ready-built wheels only. The release workflow builds its wheel into
  `build/wheels` first, and Briefcase finds it there (`requirement_installer_args` in `pyproject.toml`).
  With this, the macOS application builds, passes the start check and shows the window. Whether the same
  works for Windows and inside the Flatpak's build sandbox is checked in 10b and 10c (an example
  repository packages pywebview with Briefcase for Windows and Linux, SPEC-039).
- End-to-end on macOS (2026-12-20, isolated settings and a throwaway library): the command opens the
  window; a second start brings it to the front without a second server; "Quit 3D Butler" closes the
  window and ends the process; Ctrl+C ends it in order.
