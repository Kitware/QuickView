"""docs/guides/quickview/variable_selection.md and simulation_data.md.

Server side of the variable selection panel: the listing with names and
dimensions, the variable groups (one color per shape), selecting / loading,
and the averages shown in each view. The filter box itself runs in the
browser and is covered by tests/ui.
"""

import numpy as np
import pytest
from helpers import (
    FILL_VALUE,
    N_COL,
    N_FILL,
    find_widget,
    load_variables,
    open_files,
    set_state,
    settle,
    t_value,
)

from e3sm_quickview.components import drawers


@pytest.fixture
def loaded(quickview, simulation, connectivity):
    """Run ``scenario(app)`` after the simulation files are loaded."""

    def run(scenario, *args):
        async def wrapped(app):
            await open_files(app, simulation, connectivity)
            return await scenario(app)

        return quickview(wrapped, *args)

    return run


def test_listing_shows_names_and_dimensions(loaded):
    async def scenario(app):
        return {v["name"]: v["type"] for v in app.state.variables_listing}

    listing = loaded(scenario)
    assert listing["T"] == "time, lev, ncol"
    assert listing["PS"] == "time, ncol"
    assert listing["OMEGA"] == "time, ilev, ncol"
    assert listing["LANDFRAC"] == "ncol"
    # Coordinate variables are not displayable fields
    assert "lev" not in listing and "time" not in listing


def test_one_group_per_shape_with_distinct_colors(loaded):
    async def scenario(app):
        return app.state.variable_types

    groups = loaded(scenario)
    assert [g["name"] for g in groups] == sorted(
        ["ncol", "time, ncol", "time, lev, ncol", "time, ilev, ncol"]
    )
    colors = [g["color"] for g in groups]
    assert len(set(colors)) == len(colors)


def test_selection_is_not_loaded_until_load_is_clicked(loaded):
    """Reminder box: do not forget the `Load ... variables` button."""

    async def scenario(app):
        seen = {}
        await set_state(app, variables_selected=["T", "PS"])
        seen["before"] = app.state.variables_loaded
        await app._data_load_variables()
        await settle(app)
        seen["after"] = app.state.variables_loaded
        await set_state(app, variables_selected=["T"])  # changed again
        seen["changed"] = app.state.variables_loaded
        return seen

    assert loaded(scenario) == {"before": False, "after": True, "changed": False}


def test_loaded_variables_are_grouped_by_shape(loaded):
    async def scenario(app):
        await load_variables(app, ["T", "U", "PS", "LANDFRAC"])
        return app.selected_variables

    groups = loaded(scenario)
    assert groups == {
        ("time", "lev", "ncol"): ["T", "U"],
        ("time", "ncol"): ["PS"],
        ("ncol",): ["LANDFRAC"],
    }


def test_eye_icon_cycles_three_display_modes(loaded):
    async def scenario(app):
        drawer = find_widget(app, drawers.FieldSelection)
        seen = [app.state.visible_selection_icon_idx]
        for _ in range(3):
            drawer.toggle_visible_selection()
            seen.append(app.state.visible_selection_icon_idx)
        return seen, app.state.visible_selection_icons

    seen, icons = loaded(scenario)
    assert seen == [0, 1, 2, 0]  # all -> selected -> unselected -> all
    assert icons == [
        "mdi-eye-outline",
        "mdi-eye-check-outline",
        "mdi-eye-remove-outline",
    ]


# -----------------------------------------------------------------------------
# simulation_data.md: averages, missing values, horizontal dimension
# -----------------------------------------------------------------------------
def test_average_is_area_weighted(loaded):
    async def scenario(app):
        await load_variables(app, ["LANDFRAC"])
        return app.state.fields_avgs["LANDFRAC"]

    ramp = np.linspace(0.0, 1.0, N_COL)
    area = np.linspace(1.0, 3.0, N_COL)
    avg = loaded(scenario)
    # Cells cut at the map seam are counted on both sides, hence the tolerance
    assert avg == pytest.approx(np.average(ramp, weights=area), rel=5e-3)
    assert avg != pytest.approx(ramp.mean(), rel=5e-2)


def test_missing_values_are_ignored_in_averages(loaded):
    async def scenario(app):
        await load_variables(app, ["PS"])
        view = app.view_manager.get_view("PS", ("time", "ncol"))
        values = np.array(view.data_array)
        return app.state.fields_avgs["PS"], int(np.isnan(values).sum()), values

    avg, n_nan, values = loaded(scenario)
    assert avg == pytest.approx(1000.0)
    assert n_nan >= N_FILL  # fill values became NaN (cells may be split)
    assert not np.any(values == FILL_VALUE)


def test_average_follows_the_selected_slice(loaded):
    async def scenario(app):
        await load_variables(app, ["T"])
        await set_state(app, lev_idx=3, time_idx=1)
        return app.state.fields_avgs["T"]

    assert loaded(scenario) == pytest.approx(t_value(1, 3))


def test_any_horizontal_dimension_name_is_supported(quickview, data_dir, connectivity):
    """ELM files use `lndgrid` instead of `ncol`."""

    async def scenario(app):
        await open_files(app, data_dir / "land.nc", connectivity)
        listing = {v["name"]: v["type"] for v in app.state.variables_listing}
        await load_variables(app, ["FSH", "TSOI"])
        return listing, app.state.fields_avgs, app.state.available_animation_tracks

    listing, avgs, tracks = quickview(scenario)
    assert listing == {"TSOI": "levgrnd, lndgrid", "FSH": "lndgrid"}
    assert avgs["FSH"] == pytest.approx(7.0)
    assert tracks == ["levgrnd"]
