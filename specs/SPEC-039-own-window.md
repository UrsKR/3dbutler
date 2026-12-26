# SPEC-039: Own application window

- Status: Implemented (step 10; the KDE check of the branch `stable` is open): 10a built 2026-12-20 (version 0.10.0; window on macOS and in the macOS
  application; WIN-01 to WIN-07, WIN-09, WIN-10 for all systems, `tests/test_step_10a.py`,
  `tests/ui/test_ui_10a.py`); checked by hand on macOS by the user 2026-12-20 (file dialog, confirmation, copy and paste, closing and Dock click, "Quit" in the Dock, "Open in browser" from
  icon and menu: all pass; dropping files not checked, Q-225); Window check on Windows and Linux passed and ADR-0004 accepted (2026-12-20):
  10a done. 10b built 2026-12-20 (version 0.10.1; `tests/test_step_10b.py`; window start check of the
  Windows application in the release workflow, passed in its run by hand 2026-12-20: 10b done; the check
  by hand on Windows follows when someone with Windows reports, Q-217). 10c built 2026-12-20 (version
  0.10.2; `tests/test_step_10c.py`); the release workflow's window check of the Flatpak passed
  2026-12-20; checked by hand on KDE by the user (0.10.3, 2026-12-20). Released as 1.0.0 (user,
  2026-12-20); open: the user's KDE check of the first Flatpak on the branch `stable` (Q-227) (WIN-08 and
  WIN-11 there). Approved by the user 2026-12-20 (refined 2026-12-19 after Q-175 to Q-178; Q-213 to Q-216
  answered 2026-12-20). Created
  2026-12-18 at the user's request (Q-172); build step 10
- Owner: (user)
- Related: SPEC-015 (RUN-01, RUN-03, RUN-05, RUN-06), SPEC-016 (launchers: LCH-04, LCH-08, LCH-10,
  LCH-12, LCH-14), SPEC-038 (downloadable applications), ADR-0001 (alternatives: "wrapping the same web
  UI (e.g. pywebview) if a separate window is wanted", Q-022), ADR-0002 (path picker), ADR-0003
  (packaging tool), SPEC-009 (3D preview), SPEC-044 (state kept in the browser)

## Purpose

3D Butler shows its pages in a browser tab. A click on its Dock icon cannot bring that tab to the
front, so each click opens another tab (Q-172). In its own window, 3D Butler behaves like other
desktop applications: the Dock, Start menu or launcher brings the one window to the front.

## User story

As a maker, I want 3D Butler to open in its own window, so that clicking its icon shows me the
open 3D Butler instead of adding browser tabs.

## Decisions (user, 2026-12-19)

- **Q-175:** the step starts with a spike: pywebview on macOS, Windows and Linux, checking the points of
  WIN-08; the result is recorded in an ADR (ADR-0004).
- **Q-176:** closing the window quits 3D Butler on Windows and Linux; on macOS 3D Butler keeps running in
  the Dock until "Quit", like other macOS applications.
- **Q-177:** the browser stays available through "Open in browser".
- **Q-178:** step 10, after the downloadable applications (SPEC-038); the window becomes part of them.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| WIN-01 | 3D Butler shows its pages in one window of its own, titled "3D Butler", with the application icon (LCH-11), on macOS, Windows and Linux. The pages are the same as in the browser; there is no second user interface. The server keeps listening on 127.0.0.1 only (NFR-07). | Must |
| WIN-02 | Starting 3D Butler while it runs (launcher, Start menu, Dock icon, application, or the command) brings the existing window to the front, restoring it if minimised, and opens neither a second window nor a browser tab; no second server starts. This replaces the browser tab of LCH-10 and RUN-05 where the window is in use. | Must |
| WIN-03 | Links to other sites (source links, licence links, links in descriptions) open in the default browser, not in the window. Links within 3D Butler stay in the window. | Must |
| WIN-04 | Closing the window: on Windows and Linux it stops 3D Butler cleanly, as "Quit 3D Butler" does (LCH-08, RUN-06). On macOS 3D Butler keeps running with its Dock icon; a click on the Dock icon opens the window again (WIN-02); "Quit" in the Dock menu, the application menu or Cmd+Q stops it (Q-176). | Must |
| WIN-05 | "Quit 3D Butler" in the top bar (LCH-08) closes the window and stops 3D Butler on every system, after the confirmation it asks today. | Must |
| WIN-06 | "Open in browser" opens the current page of 3D Butler in the default browser, while the window stays open (Q-177; placement: Q-214). | Must |
| WIN-07 | The command `3dbutler` opens the window by default (RUN-01 changes accordingly); the option `--browser` opens the default browser as before, `--no-browser` starts the server only (RUN-03) (Q-213). Launchers and the downloadable applications open the window. | Must |
| WIN-08 | Everything that works in the browser works in the window (to verify per system in the spike): the 3D preview with WebGL (SPEC-009), the confirmation dialogs (SPEC-029 D-1), the path picker (ADR-0002, option B, unchanged), adding files with the system's file dialog and by drag and drop (FIL-05), keyboard use, light and dark appearance (SPEC-032), the stopped notice (LCH-14), and state kept in the browser (SPEC-044 COL-05). | Must |
| WIN-09 | If the window cannot be shown on a system (the web view missing or failing), 3D Butler starts in the browser as before and says why in the log file (LCH-09); the start does not fail (Q-216, decided). | Must |
| WIN-10 | The window code (creating, showing, bringing to front, closing, the macOS application loop of LCH-04) is encapsulated in the platform layer (NFR-04, LCH-12); tests use a fake window and never open one. | Must |
| WIN-11 | The downloadable applications (SPEC-038) include the window and its dependencies on each system; installing them needs no further steps from the user. (The README's note on system packages for the command install was dropped by the user, 2026-12-20: the README stays concise.) | Must |

## Acceptance criteria

- **AC-1** (WIN-01, WIN-07): Given 3D Butler is not running, when it is started from its launcher or
  application, then one window titled "3D Butler" shows the overview, and no browser tab opens.
- **AC-2** (WIN-02): Given 3D Butler runs with its window behind other windows or minimised, when its
  launcher, Dock icon or application is started again, then the window comes to the front, no second
  window and no browser tab opens, and the log file shows no second server start.
- **AC-3** (WIN-03): Given a model with a source link, when the user clicks the link in the window,
  then the link opens in the default browser and the window still shows the model.
- **AC-4** (WIN-04): Given Windows or Linux, when the user closes the window, then 3D Butler stops and
  its port is free. Given macOS, when the user closes the window, then the Dock icon remains; a click on
  it shows the window again; "Quit" in the Dock menu stops 3D Butler.
- **AC-5** (WIN-05): Given the window, when the user chooses "Quit 3D Butler" and confirms, then the
  window closes and 3D Butler stops.
- **AC-6** (WIN-06): Given the window shows a model, when the user chooses "Open in browser", then the
  default browser opens that model's page and the window stays open.
- **AC-7** (WIN-07): Given the command `3dbutler --browser`, then the default browser opens as before
  and no window; given `--no-browser`, neither opens.
- **AC-8** (WIN-08): Given the window, then a model with an STL shows its 3D preview with dimensions,
  "Delete" asks in the dialog titled "3D Butler", the path picker of the settings lists folders, and
  "Add files" accepts a file chosen in the system's dialog.
- **AC-9** (WIN-09): Given a system where the web view cannot start, when 3D Butler starts, then the
  browser opens as before and the log file names the reason.

## Tests

- Automated (pytest, WIN-10): command options and their effect (WIN-07), bringing to front and closing
  through a fake window (WIN-02, WIN-04, WIN-05), the fall-back of WIN-09, the opening of external
  links in the default browser (WIN-03), on GitHub Actions on all three systems (SPEC-028). The pages
  themselves keep their Playwright tests in the browser.
- By hand on each system, as for SPEC-038: AC-1 to AC-6, AC-8 and AC-9 with the downloadable
  application: macOS and Linux by the user; for Windows the user arranges a check (2026-12-20).

## Technical notes (to verify in the spike)

- Candidate library: pywebview. Checked in its documentation (pywebview.flowrl.com, release 6.2.1,
  2026-12-19); still to verify in the spike by running it:
  - Licence: BSD.
  - Python: 3.8 or later according to PyPI (checked by the user 2026-12-20), so 3D Butler's Python fits.
  - Engines: macOS WKWebView (part of the system); Windows Edge Chromium, which needs the WebView2
    runtime and .NET Framework 4.6.2 (otherwise the deprecated MSHTML engine); Linux GTK with WebKit2 or
    Qt with QtWebEngine, chosen by the extra `pywebview[gtk]` or `pywebview[qt]`, with system packages
    (for GTK on Ubuntu: python3-gi, python3-gi-cairo, gir1.2-gtk-3.0, gir1.2-webkit2-4.1). A missing
    WebView2 runtime is a case for WIN-09.
  - `webview.start()` must run on the main thread and blocks until the last window is closed; own code
    (the server) runs in a thread started through its `func` parameter.
  - `OPEN_EXTERNAL_LINKS_IN_BROWSER` (on by default) opens links with `target=_blank` in the default
    browser; other external links need checking for WIN-03.
  - The `closing` event can cancel closing (handler returns False); windows have `show()`, `hide()`,
    `restore()`, `minimize()`, `destroy()` and a `title` property. Bringing a window to the front is
    not documented (WIN-02).
  - `private_mode` is on by default, so nothing (localStorage, cookies) persists between sessions;
    `storage_path` sets the place. WIN-08 and SPEC-044 COL-05 need `private_mode=False`.
  - `Menu("__app__", ...)` adds entries to the macOS application menu (Q-214).
  - Dropped files are reported with their full path through the `drop` event of `DOMEventHandler`;
    whether the page's ordinary upload works unchanged is to verify.
  - The packaging notes cover PyInstaller, py2app and Nuitka; Briefcase and Flatpak are not mentioned.
  - The FAQ warns of keyboard focus problems on macOS with virtual environments based on the system's
    own Python; 3D Butler's environments use uv's Python (to verify).
- On Linux the web view needs system packages (GTK or Qt); this affects the install instructions
  (SPEC-016 LCH-13) and the downloadable applications (SPEC-038).
- macOS: the application loop that serves the Dock (LCH-04, `dock.py`) must also run the window; both
  need the main thread. The user expects that pywebview can handle a click on the Dock icon; the spike
  tries this and reverts to the current Dock code if it does not work (user, 2026-12-20).
- WIN-02 needs a way for a second start to reach the running instance (today RUN-05 detects it through
  the port and opens a tab). Proposal: a local request to the running server (127.0.0.1 only) that asks
  it to show its window; to be settled in the spike.
- Packaging (WIN-11): Briefcase (ADR-0003) must bundle the library and its system parts; for the Flatpak,
  whether the runtime provides the web view is to verify.
  For Windows, the user pointed to an article on packaging a desktop app with Briefcase (Medium, "How to
  package a Python desktop app for Windows with Briefcase", 2026-12-20); it could not be read by
  automated access and is to be read in the spike. Its example repository
  (github.com/oakinogundeji/briefcase_tutorial, read 2026-12-20) packages a pywebview 5.3.2 app with
  Briefcase for Windows and Linux in the same way 3D Butler would work: a local web server in a
  background thread and `webview.create_window(..., url="http://localhost:...")` with `webview.start()`
  on the main thread. It lists PyQt5 with QtWebEngine and PySide2 for every system; on Linux (Debian
  packages) it names Qt WebEngine system packages in `system_requires` and `system_runtime_requires`.
  It says nothing about WebView2, macOS or Flatpak. For 3D Butler: on Windows, Edge Chromium is
  pywebview's first choice, so the Qt packages are probably not needed there (to verify); for the
  Flatpak, the web view must come from the runtime or the bundle (to verify).
- WebGL in the window and the page's file upload are tried in the spike on each system (user, 2026-12-20).

## Sub-steps (Q-215)

- 10a: spike on all three systems and ADR-0004; then the window on macOS (with the Dock, WIN-04) and in
  the macOS application.
- 10b: the window on Windows, in the Windows application.
- 10c: the window on Linux, in the Flatpak and for the command install.

## Decisions for 10b (Windows; Q-217 to Q-219 answered by the user, 2026-12-20)

Most of the window code of 10a already covers Windows (WIN-01 to WIN-07, WIN-09, WIN-10; closing the
window quits, Q-176). The Window check passed on Windows with the development setup (ADR-0004). 10b
adds what concerns the Windows application:

- WIN-11: the Windows application contains pywebview and its Windows parts (pythonnet, clr-loader;
  published as ready-built packages) and `proxy_tools` from `build/wheels`, as on macOS. Edge
  Chromium needs the WebView2 runtime from the system; without it the start falls back to the
  browser (WIN-09). The README names WebView2 (whether every supported Windows version has it is to
  verify).
- WIN-02, made precise: the running 3D Butler reports a window to a second start (the answer of
  `/api/window/front`) only once the window has loaded its first page (pywebview's `loaded` event).
  Before that, or when the web view failed, the second start opens the browser as without a window.
- Start check of the release workflow (APP-05): on Windows a second start check without
  `--no-browser` (`smoke_test_app.py --window`); it passes only if the running application reports
  its window as above, then quits as before. This checks the window in the built application on the
  build machine; the check by hand follows when someone with Windows reports (Q-217).
- WIN-02 on Windows: a second start asks the running 3D Butler to come to the front. Windows may refuse
  a process that is not in the foreground and only flash its taskbar button (to verify by hand). If so,
  this is recorded and accepted for 10b; a fix follows if it bothers (Q-218).
- README: the WebView2 note for Windows. (The notes on the window, closing it and "Open in browser" were
  dropped by the user, 2026-12-20: the README stays concise.)
- Version: a new version only when the application changes (Q-219); 10b changes the answer to a
  second start, so 0.10.1.

## Decisions for 10c (Linux; Q-220 to Q-223 answered by the user, 2026-12-20)

Facts: the Window check passed on Ubuntu with Qt (`pywebview[qt]`, ready-built packages from PyPI), on the
build machine only with Chromium's GPU blocklist ignored (ADR-0004). The Linux packages of Qt for x86_64
on PyPI, 2026-12-20: PyQt6-WebEngine-Qt6 about 117 MB, PyQt6-Qt6 about 89 MB, PyQt6 about 9 MB (downloads,
compressed).

- Engine: Qt (Q-220). On Linux 3D Butler depends on `pywebview[qt]` (PyQt6, PyQt6-WebEngine, QtPy), for
  the command install as well (Q-222): the window works without further steps; the download grows by
  the Qt packages. macOS and Windows are unchanged.
- The Flatpak contains Qt from the same packages and gets access to the display (Wayland, X11 as
  fall-back: `socket=wayland`, `socket=fallback-x11`), IPC (`share=ipc`) and the GPU (`device=dri`)
  (Q-221; changes the permissions of SPEC-038 decisions for 8f). Sound and the session bus stay off.
- Whether Qt's web engine starts inside the Flatpak's sandbox as it is (Chromium has a sandbox of its
  own) is to verify by the release workflow's window check; if it does not, the remedy is proposed
  then, not guessed now.
- Finding of the first release run (2026-12-20): in the Flatpak, Qt does not load: `PyQt6.QtNetwork` needs
  `libgssapi_krb5.so.2` (Kerberos), which the runtime `org.freedesktop.Platform` 25.08 lacks; 3D Butler
  fell back to the browser as WIN-09 asks. The release workflow now reports every library the bundled
  packages lack in the runtime; the remedy is proposed from that list.
- Report of the second release run (2026-12-20): besides `libgssapi_krb5.so.2` (193 references), only
  libraries of Qt parts 3D Butler does not use are missing (Qt 3D, further QML modules, Qt WebView, SQL
  drivers, speech, smart cards, EGLFS display plugins). Remedy (Q-224, decided): build MIT Kerberos
  1.22.5 as an extra module of the Flatpak (source from kerberos.org, SHA-256
  b46a99a5e56ea8f027e9315dd0a149f37b72257d56c61d415d6293d43674f43d, the same from web.mit.edu,
  2026-12-20; licence BSD-style, NOTICE of the archive). The first build could not reach kerberos.org
  (timed out); web.mit.edu is named as a second address.
- Release run by hand (2026-12-20): the Flatpak builds with Kerberos, `libgssapi_krb5.so.2` is no longer
  missing, and the installed Flatpak shows its window on the build machine (window check passed).
  Whether Qt's web engine works in the Flatpak's sandbox beyond loading the page (3D preview with a GPU,
  file dialog, Wayland) is for the user's check by hand (Q-223).
- User's check by hand on KDE (Wayland), 0.10.2, 2026-12-20: AC-1 to AC-6 pass; AC-8 passes for the 3D
  preview, the dialog, the path picker and the file dialog; keyboard, scaling and appearance fine. X11 not
  available; not checked (left to reports from users). Findings:
  - Dropping a file does not add it. Dropping was never checked on any system (the earlier record of a
    check on macOS was a mistake). 3D Butler has no drop area of its own: on the model and group pages
    the file field is hidden behind the "Add files" icon, so nothing there accepts a dropped file; only
    the visible file field of "New model" can take one from the web engine itself. First to check on
    macOS (Q-225, user: no Linux-specific investigation before that).
  - User's check on macOS (2026-12-20): dropping a file on the visible field of "New model" works in the
    window and in the browser; on a model's page the window ignores a drop, and the browser opens its own
    dialog for the dropped file. So dropping onto existing models is a missing feature of the pages
    (FIL-05 never named it), not a matter of the window; WIN-08 covers dropping only as far as the pages
    support it. Whether dropping on "New model" works on Linux is still to check.
  - The applications menu lists 3D Butler under "Lost & Found": the menu entry Briefcase 0.4.8 writes has
    no `Categories` line (its Flatpak template, read 2026-12-20), and Briefcase has no setting for it;
    so since 8f. The categories of Q-189 were only in the metainfo. Fixed in 0.10.3: the metainfo
    module adds them to the menu entry (Q-226).
  - The Flatpak is 187 MB (35 MB before Qt); installing takes about 15 seconds.
- User's check on Windows with the MSI (2026-12-20): AC-1 to AC-6 and AC-8 pass (a second start brings
  the window to the front), as do "Show in file manager" (FIL-09), appearance and keyboard, quitting,
  closing and uninstalling: the check by hand of 10b is done (Q-217). Opening a file in its default
  application fails: "<file> could not be
  opened. Element not found." (Windows' own message, from `os.startfile`). Cause: Windows itself, not
  3D Butler: STL and 3MF were linked to "Microsoft WinRT Storage API" in the default apps, and a
  double-click in Explorer fails with the same message; a log file opens in its program as expected.
  With a slicer installed for these types it works (user; no change, Q-228). The command install and
  its launcher (SPEC-016, 8b) were not checked.
- User's check of 0.10.3 on KDE (2026-12-20): the menu lists 3D Butler under its categories; the release
  workflow's menu entry check passes. Findings:
  - The menu's explanation repeated the name ("3D Butler: a locally run manager ..."): Briefcase writes
    the project's description there. Fixed in 1.0.0: "A locally run manager for 3D printing models".
  - Each version appears as a separate installation (seen in the Flatpak manager "Warehouse"): Briefcase
    0.4.8 uses the version as the Flatpak branch (`default-branch` in its manifest template, and the
    branch of `flatpak build-bundle`; read in its source 2026-12-20), and Flatpak installs every branch
    side by side. So since 8f. From 1.0.0 the release workflow moves Briefcase's build to the branch
    `stable` (`flatpak build-commit-from`) and bundles it from there (`flatpak build-bundle`), replacing
    Briefcase's file; the workflow checks that the installed application is on `stable`. Earlier
    versions stay installed until removed by hand once (`flatpak uninstall --user
    io.github.urskr.threedbutler-app//<version>`; not in the README, user 2026-12-20). Whether settings survive
    that (they live in the Flatpak's own folder, shared by all branches as understood) is for the
    user's next check (Q-227).
- Start check of the release workflow: on Linux a second start check of the installed Flatpak without
  `--no-browser` and with `--window`, on a virtual display (xvfb), as on Windows (Q-217).
- README: no notes on the window or on Qt's system libraries (dropped by the user, 2026-12-20: the README
  stays concise). The libraries a minimal system may need are those the Window check installs on the
  build machine (`.github/workflows/window-check.yml`).
- Check by hand on Linux by the user with the Flatpak (AC-1 to AC-6, AC-8, AC-9), on Wayland and X11
  where possible (Q-223).
- Version 0.10.2: the application's dependencies change (Q-219).

## Out of scope

- A user interface other than the existing pages; several windows.
- A native path dialog (ADR-0002 option A); the built-in path picker stays.
- A tray icon or menu bar icon (withdrawn, SPEC-016 Q-179).

## Open questions

- Q-175: answered: a spike with pywebview on all three systems at the start of the step (3D preview,
  links, path picker), recorded in an ADR (user, 2026-12-19).
- Q-176: answered: quit on Windows and Linux; on macOS keep running in the Dock until "Quit" (user,
  2026-12-19).
- Q-177: answered: yes, e.g. a menu entry "Open in browser" (user, 2026-12-19).
- Q-178: answered: step 10, after the downloadable applications (user, 2026-12-19).
- Q-213: answered: yes, the window by default, `--browser` for the browser (user, 2026-12-20).
- Q-214: answered: an icon in the top bar, shown only in the window; on macOS also in the application
  menu (user, 2026-12-20).
- Q-215: answered: 10a (spike, ADR-0004, macOS), 10b (Windows), 10c (Linux), one version each (user,
  2026-12-20); a version only where the application changes (Q-219).
- Q-216: answered: yes, fall back to the browser with the reason in the log file (user, 2026-12-20).
- Q-217: answered: yes, the automated start check of the window on the build machine; the check by
  hand follows when someone with Windows reports (user, 2026-12-20).
- Q-218: answered: yes, a flashing taskbar button is acceptable for 10b (user, 2026-12-20).
- Q-219: answered: no new version when nothing in the application changed (user, 2026-12-20).
- Q-220: answered: Qt (user, 2026-12-20).
- Q-221: answered: yes, display, IPC and GPU for the Flatpak (user, 2026-12-20).
- Q-222: answered: the Qt packages as a dependency on Linux (user, 2026-12-20).
- Q-223: answered: yes, by the user (user, 2026-12-20).
- Q-224: answered: build MIT Kerberos as an extra module of the Flatpak (user, 2026-12-20).
- Q-225: answered: no spec for dropping files onto existing models (user, 2026-12-20); WIN-08 covers
  dropping as far as the pages support it.
- Q-226: answered: the categories of Q-189 (user, 2026-12-20).
- Q-227: answered: yes, the branch `stable` (user, 2026-12-20).
- Q-228: answered: the cause is Windows' link for STL and 3MF, not 3D Butler (Explorer fails the same);
  with a slicer installed it works; no change (user, 2026-12-20).
