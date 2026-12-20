"""Window check for SPEC-039 (WIN-08, Q-175): opens 3D Butler's pages in a pywebview window and checks what
a script can check. Uses a throwaway library in a temporary folder; never the user's library or settings.

Run it twice with the same port; the second run shows whether browser storage survives a restart:

    uv run --with pywebview python tools/window_check.py --port 18937
    uv run --with pywebview python tools/window_check.py --port 18937

On Linux with Qt: `--with "pywebview[qt]"`. The results are printed as JSON and written to --out.
Exit code 0 when the 3D preview loaded, 1 otherwise.
"""

import argparse
import json
import os
import platform
import struct
import sys
import tempfile
import threading
import time
from importlib.metadata import version
from pathlib import Path

ID = "0b7f3c1e-5a4d-4c55-9d6e-2f1a0c9b8e71"
SOURCE = "https://example.com/model"


def cube_stl(size: float = 20.0) -> bytes:
    """A binary STL of a cube with edges of `size` mm."""
    corners = [(x, y, z) for x in (0, size) for y in (0, size) for z in (0, size)]
    faces = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1),
             (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    data = bytearray(b"window check".ljust(80, b" ") + struct.pack("<I", len(faces)))
    for face in faces:
        data += struct.pack("<3f", 0, 0, 0)
        for index in face:
            data += struct.pack("<3f", *corners[index])
        data += struct.pack("<H", 0)
    return bytes(data)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=18937)
    parser.add_argument("--work", type=Path, default=Path(tempfile.gettempdir()) / "3dbutler-window-check")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()

    work = args.work
    os.environ["THREEDBUTLER_CONFIG_DIR"] = str(work / "config")  # never the user's settings
    os.environ["THREEDBUTLER_CACHE_DIR"] = str(work / "cache")

    import webview

    from threedbutler.cli import AppServer
    from threedbutler.settings import Settings, save_settings
    from threedbutler.sidecar import ModelRecord, write_sidecar
    from threedbutler.web.app import create_app

    library = work / "library"
    model = library / "Home" / "Shelf"
    if not model.exists():
        model.mkdir(parents=True)
        record = ModelRecord.new("Shelf")
        record.id = ID
        record.source_urls = [SOURCE]
        write_sidecar(model, record)
        (model / "cube.stl").write_bytes(cube_stl())
    save_settings(work / "config", Settings(library))
    server = AppServer(create_app(work / "config", cache_dir=work / "cache"), "127.0.0.1", args.port)
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)

    results = {"system": platform.platform(), "python": platform.python_version(),
               "pywebview": version("pywebview")}
    out = args.out or work / "result.json"

    def finish():
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(results, indent=1), encoding="utf-8")

    def watchdog():
        time.sleep(args.timeout)
        results["error"] = f"timed out after {args.timeout} s"
        finish()
        print(json.dumps(results, indent=1), flush=True)
        os._exit(1)

    threading.Thread(target=watchdog, daemon=True).start()

    def checks(window):
        def js(code, wait=0.0):
            time.sleep(wait)
            return window.evaluate_js(code)

        try:
            results["renderer"] = getattr(webview, "guilib", None) and getattr(webview.guilib, "renderer", None)
            window.load_url(f"http://127.0.0.1:{args.port}/models/{ID}")
            state = None
            for _ in range(120):
                state = js("document.querySelector('.viewer') && document.querySelector('.viewer').dataset.state", 0.5)
                if state in ("ready", "error"):
                    break
            results["viewer_state"] = state  # WIN-08: 3D preview (SPEC-009)
            results["dimensions"] = js("(document.querySelector('.viewer .dimensions') || {}).textContent || null")
            results["viewer_message"] = js("(document.querySelector('.viewer-status') || {}).textContent || null")
            results["webgl"] = js("!!document.createElement('canvas').getContext('webgl')")
            results["webgl2"] = js("!!document.createElement('canvas').getContext('webgl2')")
            results["dialog_element"] = js(  # WIN-08: confirmation dialogs (SPEC-029 D-1)
                "typeof HTMLDialogElement !== 'undefined' && 'showModal' in HTMLDialogElement.prototype")
            results["source_link_target"] = js(  # WIN-03
                f"(document.querySelector('a[href=\"{SOURCE}\"]') || {{}}).target || null")
            results["pywebview_object"] = js("typeof window.pywebview")  # WIN-06: icon only in the window
            results["file_input_present"] = js("!!document.querySelector('input[type=file]')")
            results["storage_before"] = js("localStorage.getItem('window-check')")  # WIN-08, SPEC-044 COL-05
            js("localStorage.setItem('window-check', new Date().toISOString())")
            window.minimize()
            time.sleep(1)
            window.restore()
            window.show()  # WIN-02: to the front
            time.sleep(1)
            results["restore_and_show"] = "no error"
        except Exception as error:  # noqa: BLE001 - a check script reports, it does not stop
            results["error"] = repr(error)
        finally:
            finish()
            window.destroy()

    window = webview.create_window("3D Butler", f"http://127.0.0.1:{args.port}/")
    webview.start(checks, window, private_mode=False, storage_path=str(work / "storage"))
    server.stop()
    print(json.dumps(results, indent=1), flush=True)
    return 0 if results.get("viewer_state") == "ready" else 1


if __name__ == "__main__":
    sys.exit(main())
