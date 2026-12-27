"""A fake pywebview, so that no test opens a real window (specs/areas/settings.md, WIN-01 to WIN-09)."""


class FakeEvent:
    def __init__(self):
        self.handlers = []

    def __iadd__(self, handler):
        self.handlers.append(handler)
        return self


class FakeWindow:
    def __init__(self, title, url, **options):
        self.title, self.url, self.options = title, url, options
        self.events = type("Events", (), {})()
        self.events.closing = FakeEvent()
        self.events.loaded = FakeEvent()
        self.calls = []
        self.current_url = url

    def hide(self):
        self.calls.append("hide")

    def show(self):
        self.calls.append("show")

    def restore(self):
        self.calls.append("restore")

    def destroy(self):
        self.calls.append("destroy")

    def get_current_url(self):
        return self.current_url

    def load_page(self):
        """What pywebview does when the page has loaded."""
        for handler in self.events.loaded.handlers:
            handler()

    def close_by_user(self) -> bool:
        """What pywebview does when the user closes the window: ask the closing handlers."""
        return all(handler() is not False for handler in self.events.closing.handlers)


class FakeWebview:
    def __init__(self, on_start=None, fail=None, load=True):
        self.windows, self.started, self.on_start, self.fail = [], [], on_start, fail
        self.load = load  # False: the web view never loads the page
        self.settings = {"OPEN_EXTERNAL_LINKS_IN_BROWSER": True}

    def create_window(self, title, url, **options):
        created = FakeWindow(title, url, **options)
        self.windows.append(created)
        return created

    def start(self, *args, **options):
        if self.fail:
            raise self.fail
        self.started.append(options)
        if self.load:
            for shown in self.windows:
                shown.load_page()
        if self.on_start:
            self.on_start(self)

    class menu:  # mirrors pywebview: Menu and MenuAction are in webview.menu
        class Menu:
            def __init__(self, title, items):
                self.title, self.items = title, items

        class MenuAction:
            def __init__(self, title, function):
                self.title, self.function = title, function
