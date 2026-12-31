# ADR-0001: Technology stack

- Status: Accepted (2026-12-13; browser-based UI confirmed, Q-022)
- Date: 2026-12-13

## Context

- Must run fully locally and offline (NFR-01, NFR-02); primary platform macOS (NFR-04).
- Needs a graphical UI with an interactive 3D preview of STL and 3MF (SPEC-009).
- Needs file system access, starting external programs (slicer, Finder, FreeCAD),
  reading ZIP-based formats (3MF and FCStd are ZIP containers) and, optionally,
  HTTP requests to foundry sites (SPEC-008).
- Single user, single machine. Maintainability matters more than raw performance.

## Decision (proposed)

A local web application: a Python backend serves the user interface to the
user's browser on `127.0.0.1`.

| Concern | Choice |
|---------|--------|
| Language | Python 3.13+ (until 2026-12-27: 3.12+; Q-482) |
| Web framework | FastAPI, served by Uvicorn, bound to 127.0.0.1 |
| UI | Server-rendered HTML (Jinja2 templates) with htmx for interactivity; plain CSS |
| 3D preview | three.js with its STL, 3MF and OBJ loaders, bundled in the repository (no CDN); the OBJ loader added 2026-12-19 for SPEC-020, from the same release (r187) |
| Metadata storage | JSON sidecar per model (source of truth, LIB-04) |
| Index / search | In-memory index, rebuilt from the sidecars at start and on rescan (LIB-06). SQLite in the application data directory only when needed (e.g. thumbnail cache, step 3). Amendment 2026-12-13, approved by the user. |
| HTTP client (SPEC-008) | None: SPEC-008 was withdrawn 2026-12-17. httpx stays a development dependency for the test client only. |
| Packaging / tooling | uv for dependencies and running (Python 3.13 managed by uv); pytest for tests; ruff for linting. Downloadable applications (SPEC-038): Briefcase, see ADR-0003 (2026-12-18) |
| Settings | JSON file in the OS-specific user configuration directory (platformdirs) |
| Reading PDF files | pypdf (BSD, only Python), for the details in the PDF files of Printables. Amendment 2026-12-31, approved by the user (Q-537). |
| Start | A command `3dbutler` that starts the server and opens the browser (SPEC-015) |
| macOS Dock integration (SPEC-016 LCH-04) | PyObjC (pyobjc-framework-Cocoa, MIT), on macOS only, runs the macOS event loop so that the Dock's "Quit" and a click on the Dock icon work. Installed as a dependency, not bundled. Amendment 2026-12-18; the menu bar / tray icon with pystray and Pillow (accepted earlier the same day, Q-163) was withdrawn by the user (Q-179). |
| Platforms | macOS, Windows, Linux; OS-specific code (default paths, launching the slicer, opening the file manager) behind one platform module |
| Tests | pytest (unit, integration), Playwright (UI acceptance), written before production code |

## Rationale

- Browser-based UI gives a capable 3D renderer (WebGL via three.js) with
  little effort, and the same code would work on Windows and Linux later.
- Python handles file system work, ZIP containers, process launching and HTML
  parsing well and keeps the stack small.
- Server-rendered HTML with htmx avoids a separate JavaScript build chain;
  JavaScript is only needed for the 3D viewer.
- Sidecar JSON keeps the library self-describing and usable without 3D Butler (NFR-05).

## Alternatives considered

- **Desktop app with Tauri or Electron:** proper application window and native
  file dialogs, but a second language/toolchain (Rust or Node) and more packaging
  work. Can be added later by wrapping the same web UI (e.g. pywebview) if a
  separate window is wanted (Q-022).
- **Native macOS app (Swift/SwiftUI):** best platform integration, but macOS only
  and a 3D preview would need more custom work.
- **Database as single source of truth:** simpler queries, but the library would
  no longer be self-describing, and a lost database would lose all metadata.

## Consequences

- The UI runs in a browser tab; native file and folder pickers (SET-07) have to be
  triggered from the backend (e.g. via macOS AppleScript dialogs) or replaced by
  path input with validation.
- The backend must reject requests from other origins (CSRF / DNS rebinding
  protection), since any local web page could otherwise call its API.
  Implemented as: Host header check; unsafe requests are refused when their
  `Origin` names another host or `Sec-Fetch-Site` is `cross-site`. Requests
  without both headers are accepted, since current browsers send at least one
  of them and local programs could bypass any such check (P-06, 2026-12-14).
