# SPEC-015: Starting 3D Butler from the terminal

- Status: Implemented (2026-12-15; deferred and withdrawn requirements excluded). Earlier: Approved (2026-12-13, scope of build step 1 per docs/roadmap.md)
- Related: SPEC-011, ADR-0001, SPEC-016 (launchers, deferred)

## Purpose

3D Butler is started with a terminal command that runs the local server and
opens the user interface in the default browser (decision Q-030).

## User story

As a maker, I want to type `3dbutler` in a terminal and get the application in
my browser, and stop it again with Ctrl+C.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| RUN-01 | The system shall provide a command `3dbutler` that starts the local server and shows the start page in 3D Butler's own window (SPEC-039 WIN-07; changed 2026-12-20, before: in the default browser). With `--browser` it opens the start page in the default browser instead. Works on macOS, Windows and Linux. | Must |
| RUN-02 | The server shall listen on 127.0.0.1 only (NFR-07), on a default port (proposal: 8765), configurable via setting (SET-08) and command-line option `--port`. | Must |
| RUN-03 | The option `--no-browser` shall start the server without opening a browser or a window (SPEC-039 WIN-07). | Should |
| RUN-04 | The command shall print the address of the user interface and how to stop it. | Must |
| RUN-05 | If the port is already in use by a running 3D Butler, the command shall bring that instance's window to the front, or open the browser on it when it has no window (SPEC-039 WIN-02; `--browser` always opens the browser), instead of starting a second one. If it is used by another program, it shall exit with a clear message naming the port. | Should |
| RUN-06 | Ctrl+C shall stop the server cleanly; writes in progress (sidecar, import) are completed or rolled back, never left half-done. | Must |
| RUN-07 | The option `--library <path>` shall override the configured library root for this run only (useful for trying out a copy). A path that does not exist or is not a directory is refused with a message and exit code 1; it is never created (Q-070). | Should |
| RUN-08 | `3dbutler --version` and `3dbutler --help` shall print version and usage. | Should |
| RUN-09 | The command shall not need internet access to start (NFR-01). | Must |

## Acceptance criteria

- **AC-1** (RUN-01, RUN-04): Given a configured library, when `3dbutler` is run, then the server starts, the address is printed and the browser shows the overview.
- **AC-2** (RUN-03): Given `3dbutler --no-browser`, when started, then no browser opens and the address is printed.
- **AC-3** (RUN-05): Given a running 3D Butler, when `3dbutler` is run a second time, then no second server starts and the browser opens on the first one.
- **AC-5** (RUN-07): Given `3dbutler --library /tmp/missing`, when started, then the command exits with code 1 and a message naming the path, no server starts and nothing is created.
- **AC-4** (RUN-07): Given `3dbutler --library /tmp/copy`, when started, then the overview shows the models from `/tmp/copy` and the saved setting is unchanged.

## Out of scope

- Launchers (Dock, Start menu, menu bar, tray): SPEC-016
- Running as a background service / autostart
