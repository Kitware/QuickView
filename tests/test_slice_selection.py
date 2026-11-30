"""docs/guides/quickview/slice_selection.md -- slice selection and animation.

One tab per non-horizontal dimension with more than one slice, its units and
coordinate values, the expandable slider, and the animation control panel
(dimension drop-down, stepping, play forward / backward).
"""

import asyncio

import pytest
from helpers import (
    LEVS,
    TIMES,
    find_widget,
    load_variables,
    open_files,
    set_state,
    wait_until,
)

from e3sm_quickview.components import toolbars


@pytest.fixture
def with_variables(quickview, simulation, connectivity):
    """Run ``scenario(app)`` after loading ``variables``."""

    def run(scenario, variables=("T", "PS")):
        async def wrapped(app):
            await open_files(app, simulation, connectivity)
            await load_variables(app, variables)
            return await scenario(app)

        return quickview(wrapped)

    return run


def test_tabs_only_for_dimensions_of_loaded_variables(with_variables):
    async def scenario(app):
        return app.state.available_animation_tracks

    # ilev (OMEGA) is in the file but no loaded variable uses it
    assert sorted(with_variables(scenario)) == ["lev", "time"]


def test_dimension_values_and_units_are_available(with_variables):
    async def scenario(app):
        s = app.state
        return s.time, s.lev, s.dim_units

    time, lev, units = with_variables(scenario)
    assert time == TIMES
    assert lev == LEVS
    assert units["lev"] == "hPa"
    assert units["time"].startswith("days since")


def test_slider_changes_the_slice(with_variables):
    """Expanded tab: the text box / slider sets the index of the dimension."""

    async def scenario(app):
        find_widget(app, toolbars.DataSelection).on_update_slider("lev", 2)
        await set_state(app)
        return app.state.lev_idx, app.source.data_reader._slicing["lev"]

    assert with_variables(scenario) == (2, 2)


def test_animation_dimension_drop_down(with_variables):
    async def scenario(app):
        s = app.state
        seen = {"default": s.animation_track == s.available_animation_tracks[0]}
        await set_state(app, animation_track="lev", animation_step=0)
        seen["lev_max"] = app.state.animation_step_max
        await set_state(app, animation_step=3)
        seen["lev_idx"] = app.state.lev_idx
        await set_state(app, animation_track="time")
        seen["time_max"] = app.state.animation_step_max
        seen["step_after_switch"] = app.state.animation_step
        return seen

    assert with_variables(scenario) == {
        "default": True,  # first dimension of the loaded variables
        "lev_max": len(LEVS) - 1,
        "lev_idx": 3,
        "time_max": len(TIMES) - 1,
        "step_after_switch": 0,
    }


async def _play(app, direction, start, n_steps):
    # Choosing a dimension resets the step, so pick it first
    await set_state(app, animation_track="lev", animation_direction=direction)
    await set_state(app, animation_step=start)
    seen = []
    with app.state:  # no settling here: playback steps every 0.1 s
        app.state.animation_play = True
    for _ in range(n_steps):
        previous = app.state.lev_idx
        await wait_until(lambda: app.state.lev_idx != previous, message="step")
        seen.append(app.state.lev_idx)
    await set_state(app, animation_play=False)
    await asyncio.sleep(0.3)
    return seen


def test_play_forward_wraps_around(with_variables):
    async def scenario(app):
        return await _play(app, "forward", 2, 3)

    assert with_variables(scenario) == [3, 0, 1]


def test_play_backward_wraps_around(with_variables):
    async def scenario(app):
        return await _play(app, "reverse", 1, 3)

    assert with_variables(scenario) == [0, 3, 2]


def test_pause_stops_the_animation(with_variables):
    async def scenario(app):
        await _play(app, "forward", 0, 1)
        stopped_at = app.state.lev_idx
        await asyncio.sleep(0.5)
        return stopped_at, app.state.lev_idx

    stopped_at, later = with_variables(scenario)
    assert later == stopped_at
