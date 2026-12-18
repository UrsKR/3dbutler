"""The Dock on macOS while 3D Butler runs from its launcher (SPEC-016 LCH-04, Q-179; platform layer, NFR-04).

The bundle's process runs the macOS event loop on the main thread, so that the Dock's "Quit" and a
click on the Dock icon reach 3D Butler; the server runs beside it. There is no menu bar or tray icon,
and nothing of this kind on Windows and Linux (Q-179).

An event loop has run(on_ready), which blocks until stop() is called, and stop(). on_ready is called
once the loop runs; the server is started from there.
"""

import signal
import sys
from collections.abc import Callable

_delegate_class = None


def _mac_delegate_class():
    """The application delegate: starts the server when the loop runs; "Quit" in the Dock menu, logging
    out and Ctrl+C stop the server in order (RUN-06) before the process ends; a click on the Dock icon
    opens the start page (LCH-10)."""
    global _delegate_class
    if _delegate_class is None:
        import AppKit
        import Foundation

        class ThreeDButlerAppDelegate(Foundation.NSObject):
            def applicationDidFinishLaunching_(self, notification):
                self.on_ready()

            def applicationShouldTerminate_(self, sender):
                self.terminating = True
                self.on_quit()  # the server stops; MacEventLoop.stop then lets the termination go on
                return AppKit.NSTerminateLater

            def allowTermination(self):
                AppKit.NSApplication.sharedApplication().replyToApplicationShouldTerminate_(True)

            def stopLoop(self):
                application = AppKit.NSApplication.sharedApplication()
                application.stop_(None)
                # stop: takes effect after the next event; post one so that run() returns at once
                event = AppKit.NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(
                    AppKit.NSEventTypeApplicationDefined, Foundation.NSMakePoint(0, 0), 0, 0.0, 0, None, 0, 0, 0)
                application.postEvent_atStart_(event, False)

            def applicationShouldHandleReopen_hasVisibleWindows_(self, sender, has_windows):
                self.on_reopen()
                return False

        _delegate_class = ThreeDButlerAppDelegate
    return _delegate_class


class MacEventLoop:
    def __init__(self, open_page: Callable[[], None], quit: Callable[[], None]):
        import AppKit

        self._application = AppKit.NSApplication.sharedApplication()
        self._delegate = _mac_delegate_class().alloc().init()  # kept: the application holds it weakly
        self._delegate.on_quit = quit
        self._delegate.on_reopen = open_page
        self._delegate.terminating = False
        self._application.setDelegate_(self._delegate)

    def run(self, on_ready: Callable[[], None]) -> None:
        from PyObjCTools import MachSignals

        self._delegate.on_ready = on_ready
        # Python's own handlers do not run inside the macOS loop; these do (orderly stop, RUN-06)
        for number in (signal.SIGINT, signal.SIGTERM):
            MachSignals.signal(number, lambda *args: self._delegate.on_quit())
        self._application.run()

    def stop(self) -> None:
        selector = "allowTermination" if self._delegate.terminating else "stopLoop"
        self._delegate.performSelectorOnMainThread_withObject_waitUntilDone_(selector, None, False)


def event_loop_factory(platform: str = sys.platform, launched: bool = False):
    """The event loop for this start, or None: only macOS, only when started from the launcher."""
    if platform == "darwin" and launched:
        return MacEventLoop
    return None
