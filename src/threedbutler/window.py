"""3D Butler's own window (SPEC-039; platform layer, WIN-10; ADR-0004).

The window shows the pages of the local server with pywebview. pywebview is passed in, so that tests use a
fake and never open a window. On macOS, pywebview's application loop serves the Dock as well: 3D Butler's
own application delegate adds the click on the Dock icon and an orderly "Quit" (WIN-02, WIN-04, RUN-06);
the loop of `dock.py` is used only without a window.
"""

import importlib
import sys
import webbrowser
from collections.abc import Callable
from pathlib import Path

TITLE = "3D Butler"
OPEN_IN_BROWSER = "Open in browser"
ICONS = Path(__file__).parent / "icons"


class WindowUnavailable(Exception):
    """The window cannot be shown on this system; 3D Butler opens in the browser instead (WIN-09)."""


def import_webview(importer: Callable = importlib.import_module):
    try:
        return importer("webview")
    except Exception as error:  # whatever stops pywebview from loading means: no window
        raise WindowUnavailable(str(error) or type(error).__name__) from error


def load_webview():
    """pywebview, or WindowUnavailable with the reason (WIN-09)."""
    return import_webview()


def icon_path(platform: str = sys.platform) -> Path:
    """WIN-01: the application icon (LCH-11) in the format the system's window expects."""
    if platform == "darwin":
        return ICONS / "3dbutler.icns"
    if platform == "win32":
        return ICONS / "3dbutler.ico"
    return ICONS / "hicolor" / "512x512" / "apps" / "3dbutler.png"


class AppWindow:
    """One window on the running server (WIN-01)."""

    def __init__(self, webview, url: str, quit_server: Callable[[], None], storage_path: Path, *,
                 platform: str = sys.platform, open_url: Callable[[str], object] = webbrowser.open,
                 mac_delegate: Callable[["AppWindow"], None] | None = None):
        self._webview = webview
        self.url = url
        self._quit_server = quit_server
        self._storage_path = storage_path
        self._platform = platform
        self._open_url = open_url
        self._mac_delegate = mac_delegate if mac_delegate is not None else install_mac_delegate
        self._window = None
        self._loaded = False
        self._quitting = False

    def run(self) -> None:
        """Shows the window and blocks until it is closed for good (WIN-04) or 3D Butler quits (WIN-05)."""
        webview = self._webview
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True  # WIN-03: target="_blank" opens outside
        self._window = webview.create_window(TITLE, self.url, width=1280, height=860, min_size=(640, 480))
        self._window.events.closing += self.closing
        self._window.events.loaded += self._page_loaded
        menu = []
        if self._platform == "darwin":
            menus = webview.menu  # pywebview keeps MenuAction in webview.menu only
            menu = [menus.Menu("__app__", [menus.MenuAction(OPEN_IN_BROWSER, self.open_in_browser)])]  # Q-214
            try:
                self._mac_delegate(self)
            except Exception as error:  # noqa: BLE001 - the window works; only the Dock click is missing
                print(f"The Dock click is not available: {error}", file=sys.stderr, flush=True)
        try:
            webview.start(private_mode=False, storage_path=str(self._storage_path),  # SPEC-044 COL-05
                          menu=menu, icon=str(icon_path(self._platform)))
        except KeyboardInterrupt:  # Ctrl+C in the terminal (RUN-06)
            self._quit_server()

    def closing(self) -> bool:
        """WIN-04 (Q-176): on macOS the window hides and 3D Butler keeps running in the Dock; elsewhere
        closing the window quits. Returning False keeps the window."""
        if self._quitting or self._platform != "darwin":
            self._quitting = True
            self._quit_server()
            return True
        self._window.hide()
        return False

    def quit(self) -> None:
        """WIN-05 and "Quit" from the Dock: the server stops in order, the window closes."""
        self._quitting = True
        self._quit_server()
        if self._window is not None:
            self._window.destroy()

    def _page_loaded(self) -> None:
        self._loaded = True

    def bring_to_front(self) -> bool:
        """WIN-02: restored if minimised, shown if hidden, and to the front. True once the window has loaded its
        first page (SPEC-039 decisions for 10b); before that, or if the web view failed, False and nothing
        happens, so that a second start opens the browser instead."""
        if self._window is None or not self._loaded:
            return False
        self._window.restore()
        self._window.show()
        return True

    def open_in_browser(self) -> None:
        """WIN-06: the current page in the default browser; the window stays."""
        current = self._window.get_current_url() if self._window is not None else None
        self._open_url(current or self.url)


_delegate_class = None


def install_mac_delegate(app_window: AppWindow) -> None:
    """macOS: 3D Butler's subclass of pywebview's application delegate, set before pywebview creates its own
    (ADR-0004). A click on the Dock icon shows the window; "Quit" (Dock, menu, Cmd+Q) quits in order."""
    global _delegate_class
    import AppKit
    from webview.platforms.cocoa import BrowserView

    if _delegate_class is None:
        class ThreeDButlerWindowDelegate(BrowserView.AppDelegate):
            def applicationShouldHandleReopen_hasVisibleWindows_(self, application, has_windows):
                self.app_window.bring_to_front()
                return False

            def applicationShouldTerminate_(self, application):
                # The window closes and pywebview's loop ends; the process then ends after the server
                # has stopped, rather than at once.
                self.app_window.quit()
                return AppKit.NSTerminateCancel

        _delegate_class = ThreeDButlerWindowDelegate
    delegate = _delegate_class.alloc().init()
    delegate.app_window = app_window
    BrowserView._shared_app_delegate = delegate
