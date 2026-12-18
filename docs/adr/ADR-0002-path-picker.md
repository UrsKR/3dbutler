# ADR-0002: Path picker for settings

- Status: Accepted (2026-12-13, Q-062)
- Related: SPEC-011 (SET-09 to SET-14), SPEC-004 (ADD-20), ADR-0001

## Context

The UI runs in a browser, which never reveals full paths of user-selected
files or folders. 3D Butler needs paths (library root, slicer, later the bulk
import source). Options: A, the operating system's native dialog opened by the
backend; B, a folder browser built into the page, fed by the backend.

## Decision

Option B, a built-in folder browser. The user asked for the choice to stay
reversible, so the code is structured around one seam:

- **Frontend:** every path field uses a single function
  `pickPath({kind, start}) -> Promise<path | null>` (kind: `directory` or
  `application`). Option B implements it as an in-page dialog. Option A would
  implement it as one request to the backend that opens the native dialog.
  Fields never know which implementation is active.
- **Backend:** a `PathPicker` interface in `threedbutler/picker.py`:
  - `list_entries(path, kind, show_hidden) -> listing` (used by B; read-only,
    names and types only, never file contents);
  - `choose(kind, start) -> path | None` (used by A; not implemented now).
  The active implementation is chosen in one place (`create_app`).
- Switching to A later means adding a native `choose()` implementation per
  platform and swapping the frontend `pickPath`; templates, settings logic and
  tests of the fields stay unchanged.

## Consequences

- Behaviour and tests are identical on macOS, Windows and Linux.
- The listing endpoint exposes directory names of the local machine to the
  local UI only; it is covered by the local-only protection of ADR-0001
  (host check, no cross-site requests) and never returns file contents.
  Listing the whole computer (not only the home directory) is accepted (P-04,
  2026-12-14): libraries on external drives and folder import (ADD-40) need it.
- On Windows, the picker must offer the drive letters as starting points.
- 2026-12-14: the application mode (choosing the slicer) was removed together with
  the slicer setting (SPEC-010 withdrawn, Q-090); the picker chooses folders only.
