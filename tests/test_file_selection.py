"""docs/guides/quickview/file_selection.md -- new-vis mode and resume mode.

Covers the file loading window (browser listing, navigation, filter, file
type detection, Load/Cancel/Reset, error state), the state file import from
the file browser, and the command-line options listed in
docs/guides/install_and_launch.md#cli.
"""

import json
import subprocess
import sys
from pathlib import Path

from helpers import (
    minimal_state,
    open_files,
    set_state,
    settle,
    view_of,
    wait_until,
)


def names(listing):
    return [entry["name"] for entry in listing]


def entry(app, name):
    return next(e for e in app.file_browser.get("listing") if e["name"] == name)


# -----------------------------------------------------------------------------
# Startup
# -----------------------------------------------------------------------------
def test_file_loading_window_is_open_at_startup(quickview):
    async def scenario(app):
        return list(app.state.active_tools), app.state.variables_selected

    tools, selected = quickview(scenario)
    assert "load-data" in tools
    assert selected == []


def test_start_directory_is_the_workdir(quickview, data_dir):
    async def scenario(app):
        return names(app.file_browser.get("listing"))

    listing = quickview(scenario, "--workdir", data_dir)
    assert "simulation.nc" in listing
    assert "connectivity_ne30pg2.nc" in listing


def test_user_home_option_starts_in_home_directory(quickview):
    async def scenario(app):
        return app.file_browser._current_path

    assert quickview(scenario, "--user-home") == Path.home().resolve()


# -----------------------------------------------------------------------------
# File browser
# -----------------------------------------------------------------------------
def test_listing_orders_directories_then_groups_then_files(quickview):
    async def scenario(app):
        return app.file_browser.get("listing")

    listing = quickview(scenario)
    types = [e["type"] for e in listing]
    assert types == sorted(types, key=["directory", "group", "file"].index)
    for kind in ("directory", "group", "file"):
        group = [e["name"] for e in listing if e["type"] == kind]
        assert group == sorted(group)


def test_listing_hides_hidden_files(quickview):
    # QuickView builds its file browser with grouping disabled, so numbered
    # files are listed one by one (the doc still mentions "file groups").
    async def scenario(app):
        return app.file_browser.get("listing")

    listing = names(quickview(scenario))
    assert ".hidden" not in listing
    assert {"runs", "history.0001.nc", "notes.txt"} <= set(listing)


def test_navigation_into_subdirectory_parent_and_home(quickview, data_dir):
    async def scenario(app):
        fb = app.file_browser
        seen = {}
        fb.set("filter", "nest")
        fb.open_entry(entry(app, "runs"))
        seen["sub"] = names(fb.get("listing"))
        seen["filter_after_cd"] = fb.get("filter")

        fb.set("filter", "abc")
        fb.goto_parent()
        seen["parent"] = fb._current_path
        seen["filter_after_parent"] = fb.get("filter")

        fb.set("filter", "abc")
        fb.goto_home()
        seen["home"] = fb._current_path
        seen["filter_after_home"] = fb.get("filter")
        return seen

    seen = quickview(scenario)
    assert seen["sub"] == ["nested.txt"]
    assert seen["parent"] == data_dir.resolve()  # up from "runs"
    assert seen["home"] == data_dir.resolve()
    # "The filter is cleared when moving to another directory."
    assert seen["filter_after_cd"] == ""
    assert seen["filter_after_parent"] == ""
    assert seen["filter_after_home"] == ""


def test_double_click_recognizes_connectivity_files(quickview, data_dir):
    async def scenario(app):
        fb = app.file_browser
        fb.open_entry(entry(app, "connectivity_ne30pg2.nc"))
        fb.open_entry(entry(app, "simulation.nc"))
        return fb.get("data_simulation"), fb.get("data_connectivity")

    sim, conn = quickview(scenario)
    assert sim == str(data_dir.resolve() / "simulation.nc")
    assert conn == str(data_dir.resolve() / "connectivity_ne30pg2.nc")


def test_connectivity_detection_is_case_insensitive(quickview, tmp_path):
    (tmp_path / "CONNECTIVITY_ne4.nc").write_text("")
    (tmp_path / "connectivity.nc").write_text("")  # no underscore

    async def scenario(app):
        fb = app.file_browser
        fb.open_entry(entry(app, "CONNECTIVITY_ne4.nc"))
        conn = fb.get("data_connectivity")
        fb.open_entry(entry(app, "connectivity.nc"))
        return conn, fb.get("data_simulation")

    conn, sim = quickview(scenario, "--workdir", tmp_path)
    assert conn.endswith("CONNECTIVITY_ne4.nc")
    assert sim.endswith("connectivity.nc")


def test_single_click_then_simulation_or_connectivity_button(quickview, data_dir):
    async def scenario(app):
        fb = app.file_browser
        fb.select_entry(entry(app, "land.nc"))
        fb.set_data_simulation()
        fb.select_entry(entry(app, "connectivity_ne30pg2.nc"))
        fb.set_data_connectivity()
        return fb.get("data_simulation"), fb.get("data_connectivity")

    sim, conn = quickview(scenario)
    assert sim == str(data_dir.resolve() / "land.nc")
    assert conn == str(data_dir.resolve() / "connectivity_ne30pg2.nc")


# -----------------------------------------------------------------------------
# Loading
# -----------------------------------------------------------------------------
def test_load_files_shows_variable_selection(quickview, simulation, connectivity):
    async def scenario(app):
        await set_state(app, active_tools=["load-data", "animation-controls"])
        await open_files(app, simulation, connectivity)
        return {
            "tools": set(app.state.active_tools),
            "listing": names(app.state.variables_listing),
            "selected": app.state.variables_selected,
            "error": app.file_browser.get("error"),
        }

    seen = quickview(scenario)
    assert "load-data" not in seen["tools"]  # window closed
    assert "select-fields" in seen["tools"]  # variable panel on the left
    assert "animation-controls" in seen["tools"]  # other panels untouched
    assert {"T", "U", "PS", "OMEGA", "LANDFRAC"} <= set(seen["listing"])
    assert seen["selected"] == []  # viewport shows the introduction
    assert seen["error"] is False


def test_load_files_via_text_boxes_and_enter(quickview, simulation, connectivity):
    """Full paths pasted in the text boxes, then Enter (same as Load files)."""

    async def scenario(app):
        fb = app.file_browser
        fb.set("data_simulation", str(simulation))
        fb.set("data_connectivity", str(connectivity))
        fb.on_enter()
        await wait_until(lambda: app.state.variables_listing, message="load")
        await settle(app)
        return app.source.valid, fb.get("loading")

    valid, loading = quickview(scenario)
    assert valid
    assert loading is False


def test_invalid_files_flag_an_error(quickview, data_dir, connectivity):
    async def scenario(app):
        await open_files(app, data_dir / "notes.txt", connectivity)
        return app.file_browser.get("error"), list(app.state.active_tools)

    error, tools = quickview(scenario)
    assert error is True
    assert "load-data" in tools  # window stays open


def test_cancel_closes_the_window_without_loading(quickview):
    async def scenario(app):
        app.file_browser.cancel()
        await settle(app)
        return list(app.state.active_tools), app.state.variables_listing

    tools, listing = quickview(scenario)
    assert "load-data" not in tools
    assert listing == []


def test_reloading_files_resets_the_variable_selection(
    quickview, simulation, connectivity
):
    async def scenario(app):
        await open_files(app, simulation, connectivity)
        await set_state(app, variables_selected=["T"])
        await open_files(app, simulation, connectivity)
        return app.state.variables_selected, app.state.variables_loaded

    assert quickview(scenario) == ([], False)


# -----------------------------------------------------------------------------
# Resume mode from the file browser
# -----------------------------------------------------------------------------
def test_import_state_button_only_for_state_files(quickview):
    async def scenario(app):
        fb = app.file_browser
        seen = {}
        for name in ("analysis.json", "settings.json", "simulation.nc"):
            fb.select_entry(entry(app, name))
            seen[name] = fb.get("is_state_file")
        return seen

    assert quickview(scenario) == {
        "analysis.json": True,
        "settings.json": False,
        "simulation.nc": False,
    }


def test_import_state_file_from_file_browser(quickview):
    async def scenario(app):
        fb = app.file_browser
        fb.select_entry(entry(app, "analysis.json"))
        fb.on_enter()  # Enter imports when a state file is selected
        await wait_until(
            lambda: app.state.variables_loaded and not fb.get("state_loading"),
            message="state import",
        )
        await settle(app)
        return {
            "selected": app.state.variables_selected,
            "lev_idx": app.state.lev_idx,
            "time_idx": app.state.time_idx,
            "track": app.state.animation_track,
        }

    assert quickview(scenario) == {
        "selected": ["T"],
        "lev_idx": 2,
        "time_idx": 1,
        "track": "lev",
    }


# -----------------------------------------------------------------------------
# Command line (install_and_launch.md#cli)
# -----------------------------------------------------------------------------
def test_data_and_conn_options_open_files_without_selecting(
    quickview, simulation, connectivity
):
    async def scenario(app):
        await wait_until(lambda: app.state.variables_listing, message="load")
        await settle(app)
        return app.source.valid, app.state.variables_selected

    valid, selected = quickview(scenario, "--data", simulation, "--conn", connectivity)
    assert valid
    assert selected == []


def test_state_option_restores_session_and_wins_over_data(
    quickview, data_dir, tmp_path
):
    state = minimal_state(data_dir, variables=("T", "PS"))
    state["layout"]["grouped"] = False
    state_file = tmp_path / "state.json"
    state_file.write_text(json.dumps(state))

    async def scenario(app):
        await wait_until(lambda: app.state.variables_loaded, message="state")
        await settle(app)
        return {
            "simulation": app.file_browser.get("data_simulation"),
            "selected": app.state.variables_selected,
            "grouped": app.state.layout_grouped,
            "views": bool(view_of(app, "PS")),
        }

    seen = quickview(
        scenario,
        "--state",
        state_file,
        "--data",
        data_dir / "land.nc",
        "--conn",
        data_dir / "connectivity_ne30pg2.nc",
    )
    assert seen["simulation"] == str(data_dir / "simulation.nc")
    assert seen["selected"] == ["T", "PS"]
    assert seen["grouped"] is False
    assert seen["views"]


def test_help_lists_documented_options():
    out = subprocess.run(
        [sys.executable, "-m", "e3sm_quickview.app", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
    ).stdout
    for option in (
        "--data",
        "-df",
        "--conn",
        "-cf",
        "--state",
        "-sf",
        "--workdir",
        "-wd",
        "--user-home",
        "--port",
        "--host",
        "--perf",
    ):
        assert option in out, option
