"""Other websites in the browser of the user (specs/areas/settings.md, RUN-11 to RUN-14)."""

import http.server
import threading

import pytest
from browser import shot
from conftest import make_model
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


@pytest.fixture
def website():
    """Serves one page with the given content; returns its port. As "localhost" it is another website than 127.0.0.1, as
    127.0.0.1 it is another program of this computer."""
    servers = []

    def start(content: str) -> int:
        class Page(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(content.encode())

            def log_message(self, *_):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
        servers.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server.server_port

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


@pytest.fixture
def address(tmp_path, serve):
    library = tmp_path / "library"
    make_model(library, "Home/Hook")
    return serve(library)


@pytest.mark.parametrize("name", ["localhost", "127.0.0.1"])
def test_a_link_on_another_website(page, address, website, name):
    """AC-SET-44 (RUN-12): an explanation, and from there to the overview."""
    port = website(f'<a href="{address}/settings">Look</a>')
    page.goto(f"http://{name}:{port}/")
    page.get_by_role("link", name="Look").click()
    expect(page.get_by_role("heading", name="Not opened")).to_be_visible()
    shot(page, "other-website")
    page.get_by_role("link", name="Go to the overview").click()
    expect(page.get_by_role("link", name="Hook", exact=True).first).to_be_visible()


def test_a_page_inside_another_website(page, address, website):
    """AC-SET-45 (RUN-13): not shown."""
    port = website(f'<iframe src="{address}/" width="900" height="600"></iframe>')
    with page.expect_response(address + "/"):
        page.goto(f"http://localhost:{port}/")
    page.wait_for_load_state("networkidle")
    assert [frame.url for frame in page.frames if frame.url.startswith(address)] == []


def test_all_requests_of_the_pages_are_answered(page, address):
    """AC-SET-46 (RUN-14): none is taken for one of another website."""
    refused = []
    page.on("response", lambda response: refused.append(response.url) if response.status == 403 else None)
    page.goto(address)
    page.get_by_role("link", name="Hook", exact=True).first.click()
    page.get_by_role("link", name="Settings").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.wait_for_load_state("networkidle")
    assert refused == []
