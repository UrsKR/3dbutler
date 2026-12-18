"""Menu bar / tray icon while 3DButler runs (SPEC-016 LCH-04, LCH-11; platform layer, NFR-04).

A tray has run(on_ready), which blocks on the main thread until stop() is called, and stop().
on_ready is called once the icon's event loop runs; the server is started from there.
Switched on for macOS in sub-step 8a; Windows and Linux follow after their checks in 8b and 8c.
"""

import sys
from collections.abc import Callable
from pathlib import Path

ICON = Path(__file__).parent / "icons" / "hicolor" / "64x64" / "apps" / "3dbutler.png"  # LCH-11, Q-167


class PystrayTray:
    """The icon with the menu entries "Open 3DButler" and "Quit 3DButler" (LCH-04)."""

    def __init__(self, open_page: Callable[[], None], quit: Callable[[], None]):
        import pystray
        from PIL import Image

        menu = pystray.Menu(pystray.MenuItem("Open 3DButler", lambda: open_page(), default=True),
                            pystray.MenuItem("Quit 3DButler", lambda: quit()))
        self._icon = pystray.Icon("3DButler", Image.open(ICON), "3DButler", menu=menu)

    def run(self, on_ready: Callable[[], None]) -> None:
        def setup(icon):
            icon.visible = True
            on_ready()

        self._icon.run(setup)

    def stop(self) -> None:
        self._icon.stop()


_delegate_class = None


def _mac_delegate_class():
    """An application delegate (macOS): Ctrl+C, "Quit" in the Dock menu and logging out stop the server in
    order (RUN-06) before the process ends; clicking the Dock icon opens the start page (LCH-10)."""
    global _delegate_class
    if _delegate_class is None:
        import AppKit
        import Foundation

        class ThreeDButlerAppDelegate(Foundation.NSObject):
            def applicationShouldTerminate_(self, sender):
                self.terminating = True
                self.on_quit()  # the server stops; MacTray.stop then lets the termination go on
                return AppKit.NSTerminateLater

            def allowTermination(self):
                AppKit.NSApplication.sharedApplication().replyToApplicationShouldTerminate_(True)

            def applicationShouldHandleReopen_hasVisibleWindows_(self, sender, has_windows):
                self.on_reopen()
                return False

        _delegate_class = ThreeDButlerAppDelegate
    return _delegate_class


class MacTray(PystrayTray):
    def __init__(self, open_page: Callable[[], None], quit: Callable[[], None]):
        super().__init__(open_page, quit)
        import AppKit

        self._delegate = _mac_delegate_class().alloc().init()  # kept: the application holds it weakly
        self._delegate.on_quit = quit
        self._delegate.on_reopen = open_page
        self._delegate.terminating = False
        AppKit.NSApplication.sharedApplication().setDelegate_(self._delegate)

    def stop(self) -> None:
        if self._delegate.terminating:  # the system asked to quit and waits for the answer
            self._delegate.performSelectorOnMainThread_withObject_waitUntilDone_("allowTermination", None, False)
        else:
            super().stop()


def tray_factory(platform: str = sys.platform):
    """The tray class for this system, or None where it is not switched on yet."""
    if platform == "darwin":
        return MacTray
    return None
