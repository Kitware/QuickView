"""Shared fixtures for the QuickView test suite.

The tests follow the user guide in ``docs/guides``: each test module maps to a
page and checks the flow it describes. Modules directly under ``tests/`` run
the real application headless (no browser); ``tests/ui`` drives it in a
browser. Both use small synthetic files (see ``helpers``) built on the
ne30pg2 connectivity file shipped with the package, so no external data is
needed.

``quickview(scenario, *cli_args)`` starts a fresh ``EAMApp`` with the given
command line, runs ``await scenario(app)`` once the server is ready, stops the
server, and returns what the scenario returned (or raises what it raised).
Starting an app takes well under a second, so every test gets its own.
"""

import asyncio
import itertools
import json
import shlex
import shutil

import pytest
from helpers import CONNECTIVITY, minimal_state, write_land, write_simulation

SCENARIO_TIMEOUT = 120


# Data directory -------------------------------------------------------------
@pytest.fixture(scope="session")
def data_dir(tmp_path_factory):
    """A directory resembling what users browse in the file loading window.

    ``simulation.nc`` and ``connectivity_ne30pg2.nc`` form a valid pair, and
    ``land.nc`` an ELM-like file on the same grid. The rest exercises the file
    browser: a sub-directory, numbered files, a hidden file, a state
    file and a JSON file that is not a state file.
    """
    root = tmp_path_factory.mktemp("data")
    write_simulation(root / "simulation.nc")
    write_land(root / "land.nc")
    shutil.copy(CONNECTIVITY, root / "connectivity_ne30pg2.nc")

    (root / "runs").mkdir()
    (root / "runs" / "nested.txt").write_text("nested")
    for i in (1, 2, 3):
        (root / f"history.000{i}.nc").write_bytes(b"x" * i)
    (root / ".hidden").write_text("hidden")
    (root / "notes.txt").write_text("notes")
    (root / "settings.json").write_text(json.dumps({"some": "json"}))
    (root / "analysis.json").write_text(json.dumps(minimal_state(root)))
    return root


@pytest.fixture(scope="session")
def simulation(data_dir):
    return data_dir / "simulation.nc"


@pytest.fixture(scope="session")
def connectivity(data_dir):
    return data_dir / "connectivity_ne30pg2.nc"


# Running the application ----------------------------------------------------
_server_ids = itertools.count()


@pytest.fixture
def quickview(data_dir, monkeypatch):
    """Return ``run(scenario, *cli_args)``; see the module docstring."""
    from trame.app import get_server

    from e3sm_quickview.app import EAMApp

    def run(scenario, *cli_args, timeout=SCENARIO_TIMEOUT):
        argv = ["quickview", "--server", "--port", "0", "--timeout", "0"]
        if "--workdir" not in cli_args and "--user-home" not in cli_args:
            argv += ["--workdir", str(data_dir)]
        # Under pytest, trame reads its command line from TRAME_ARGS only
        monkeypatch.setenv("TRAME_ARGS", shlex.join([*argv[1:], *map(str, cli_args)]))

        app = EAMApp(get_server(f"quickview-test-{next(_server_ids)}"))
        outcome = {}

        async def drive(**_):
            try:
                outcome["result"] = await asyncio.wait_for(scenario(app), timeout)
            except BaseException as e:  # re-raised in the test
                outcome["error"] = e
            finally:
                await app.server.stop()

        app.server.controller.on_server_ready.add(
            lambda **kw: asyncio.ensure_future(drive(**kw))
        )
        app.server.start(open_browser=False, show_connection_info=False)

        if "error" in outcome:
            raise outcome["error"]
        return outcome.get("result")

    return run
