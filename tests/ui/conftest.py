"""Browser fixtures: run ``quickview`` as a user would and drive it with
Playwright (headless Chromium).

These tests are skipped when Playwright is not installed. To run them:

    pip install playwright
    python -m playwright install chromium

Each test gets its own QuickView server (state lives on the server), started
in the synthetic data directory of ``tests/conftest.py``.
"""

import os
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest

playwright_api = pytest.importorskip("playwright.sync_api")

DOCS = Path(__file__).resolve().parents[2] / "docs" / "guides" / "quickview"
STARTUP_TIMEOUT = 120
# Reading the files is slow on loaded CI runners: allow more than the
# default 30s for the waits that depend on it.
LOAD_TIMEOUT = 90_000


def pytest_collection_modifyitems(items):
    here = Path(__file__).parent
    for item in items:
        if here in Path(item.fspath).parents:
            item.add_marker(pytest.mark.ui)


# Module scope: Playwright's sync API keeps an event loop running in the main
# thread, which must be gone before the in-process app tests run.
@pytest.fixture(scope="module")
def browser():
    with playwright_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except playwright_api.Error:
            try:  # Fall back to a locally installed Chrome
                browser = p.chromium.launch(channel="chrome")
            except playwright_api.Error as e:
                pytest.skip(f"No browser for Playwright: {e}")
        yield browser
        browser.close()


class QuickViewServer:
    def __init__(self, cwd, *args):
        env = {k: v for k, v in os.environ.items() if k != "TRAME_ARGS"}
        env["PYTHONUNBUFFERED"] = "1"  # server output in failure reports
        self.process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "e3sm_quickview.app",
                "--server",
                "--port",
                "0",
                "--timeout",
                "0",
                "--workdir",
                str(cwd),
                *map(str, args),
            ],
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.output = []
        self.port = None
        ready = threading.Event()

        def read():
            for line in self.process.stdout:
                self.output.append(line)
                if match := re.match(r"tauri-server-port=(\d+)", line):
                    self.port = int(match.group(1))
                    ready.set()
            ready.set()

        threading.Thread(target=read, daemon=True).start()
        if not ready.wait(STARTUP_TIMEOUT) or self.port is None:
            self.stop()
            pytest.fail("QuickView did not start:\n" + "".join(self.output))

    @property
    def url(self):
        return f"http://localhost:{self.port}/"

    def stop(self):
        self.process.terminate()
        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            self.process.kill()


class App:
    """A browser page connected to a QuickView server, with helpers."""

    def __init__(self, page, server):
        self.page = page
        self.server = server

    # trame state ---------------------------------------------------------
    def state(self, key):
        return self.page.evaluate("(k) => window.trame.state.get(k)", key)

    def set_state(self, **values):
        self.page.evaluate("(v) => window.trame.state.update(v)", values)

    def wait_state(self, expression, timeout=30_000):
        """Wait until a JS expression over the trame state is truthy."""
        self.page.wait_for_function(
            f"() => {{ const s = window.trame.state.state; return {expression}; }}",
            timeout=timeout,
        )

    def wait_idle(self):
        self.page.wait_for_function("() => !window.trame.state.get('trame__busy')")
        self.page.wait_for_timeout(300)

    # user actions ----------------------------------------------------------
    def press(self, key):
        self.page.locator("body").focus()
        self.page.keyboard.press(key)
        self.page.wait_for_timeout(300)

    def toolbar_button(self, icon):
        return self.page.locator(
            f".qv-main-toolbar-buttons .v-list-item:has(.{icon})"
        ).first

    def menu(self):
        return self.page.locator(".v-overlay--active .v-list").last

    def load_files(self, simulation, connectivity):
        dialog = self.page.locator(".v-dialog:has-text('File loading')")
        dialog.get_by_placeholder("Paste a full path including the filename").nth(
            0
        ).fill(str(simulation))
        dialog.get_by_placeholder("Paste a full path including the filename").nth(
            1
        ).fill(str(connectivity))
        dialog.get_by_role("button", name="Load files").click()
        self.wait_state("s.variables_listing.length > 0", timeout=LOAD_TIMEOUT)
        self.wait_idle()

    def load_variables(self, *names):
        self.set_state(variables_selected=list(names))
        button = self.page.locator(".qv-variable-selection button").first
        playwright_api.expect(button).to_be_enabled()
        button.click()
        self.wait_state("s.variables_loaded && !s.loading", timeout=LOAD_TIMEOUT)
        for name in names:
            self.view(name).wait_for()
        self.wait_idle()

    def save_state(self):
        """Save the state with the E shortcut; returns the downloaded JSON text."""
        self.press("e")
        dialog = self.page.locator(".v-dialog", has_text="Save QuickView State file")
        playwright_api.expect(dialog).to_be_visible()
        with self.page.expect_download() as info:
            dialog.get_by_role("button", name="Save").click()
        return info.value.path().read_text()

    def view(self, name):
        return self.page.locator(f".v-card[data-field-name='{name}']")


@pytest.fixture
def start(browser, data_dir):
    """``start(*cli_args)`` -> App connected to a fresh QuickView server."""
    servers, contexts = [], []

    def run(*args, viewport=(1400, 900)):
        server = QuickViewServer(data_dir, *args)
        servers.append(server)
        context = browser.new_context(
            viewport={"width": viewport[0], "height": viewport[1]},
            accept_downloads=True,
        )
        contexts.append(context)
        # Use the plain download path instead of the native save dialog
        context.add_init_script("delete window.showSaveFilePicker;")
        page = context.new_page()
        page.set_default_timeout(30_000)
        page.goto(server.url)
        # The client is connected once it has fetched the server state
        page.wait_for_function("() => window.trame?.state?.ready")
        page.locator(".qv-main-toolbar").wait_for()
        page.wait_for_function("() => window.trame?.utils?.quickview")
        return App(page, server)

    yield run

    for context in contexts:
        context.close()
    for server in servers:
        server.stop()


@pytest.fixture
def app(start):
    """QuickView started without files: the file loading window is open."""
    return start()


@pytest.fixture
def loaded(start, simulation, connectivity):
    """QuickView started with ``--data`` / ``--conn``, no variable selected."""
    app = start("--data", simulation, "--conn", connectivity)
    try:
        app.wait_state("s.variables_listing.length > 0", timeout=LOAD_TIMEOUT)
    except playwright_api.TimeoutError:
        pytest.fail(diagnose_missing_listing(app))
    app.wait_idle()
    return app


def diagnose_missing_listing(app):
    """Why the variable list never reached the browser (seen on CI only).

    Reloading the page fetches the whole state again: if the list shows up
    then, the server had it and the update to the browser got lost.
    """
    keys = ["variables_listing", "pv_files_loading", "pv_files_error", "trame__busy"]

    def client_state():
        return app.page.evaluate(
            """(keys) => Object.fromEntries(keys.map((k) => {
                const v = window.trame.state.get(k);
                return [k, Array.isArray(v) ? `${v.length} items` : v];
            }))""",
            keys,
        )

    report = [f"Before reload: {client_state()}"]
    alive = app.server.process.poll() is None
    report.append(f"Server process alive: {alive}")
    if alive:
        try:
            app.page.reload()
            app.page.wait_for_function("() => window.trame?.utils?.quickview")
            app.page.wait_for_timeout(2000)
            report.append(f"After reload: {client_state()}")
        except playwright_api.Error as e:
            report.append(f"Reload failed: {e}")
    report.append("Server output (last 100 lines):")
    report.append("".join(app.server.output[-100:]))
    return "\n".join(report)


@pytest.fixture
def with_views(loaded):
    """T, U (time, lev, ncol) and PS (time, ncol) loaded in the viewport."""
    loaded.load_variables("T", "U", "PS")
    return loaded


@pytest.fixture(scope="session")
def doc_table():
    """``doc_table(page, first_header)`` -> rows of that Markdown table."""
    return read_doc_table


def read_doc_table(page_name, first_header):
    """Rows of every Markdown table whose first header is ``first_header``."""
    rows, inside = [], False
    for line in (DOCS / page_name).read_text().splitlines():
        if not line.startswith("|"):
            inside = False
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == first_header:
            inside = True
        elif inside and not set(cells[0]) <= {"-", " ", ":"}:
            rows.append(cells)
    return rows
