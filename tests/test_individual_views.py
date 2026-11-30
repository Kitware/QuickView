"""docs/guides/quickview/individual_views.md and cursor_probe.md.

The colormap pop-up opened from a view's colorbar (its effect on that view
only, automatic vs custom range, delta difference mode) and the cursor probe.
The colormap editor widget itself comes from trame-colormaps; these tests
check how QuickView wires it to the views.
"""

import pytest
from helpers import (
    load_variables,
    open_files,
    set_state,
    settle,
    t_value,
    wait_until,
)


@pytest.fixture
def with_views(quickview, simulation, connectivity):
    def run(scenario, variables=("T", "PS", "LANDFRAC")):
        async def wrapped(app):
            await open_files(app, simulation, connectivity)
            views = await load_variables(app, variables)
            for view in views.values():
                view.update_size({"w": 400, "h": 200, "p": 1})
            await settle(app, views.values())
            app.view_manager.reset_camera()
            await settle(app, views.values())
            return await scenario(app, views)

        return quickview(wrapped)

    return run


def test_colorbar_click_opens_the_popup_for_that_view(with_views):
    async def scenario(app, views):
        cmap = views["PS"].colormap
        app.ctrl.edit_lookup_table(cmap._id, "PS")  # click on the colorbar
        await settle(app)
        opened = (
            app.state.color_map_editor == cmap._id,
            app.state.color_map_editor_field_name,
            app.state.color_map_editor_field_label,
        )
        app.ctrl.edit_lookup_table()  # the close (x) button
        await settle(app)
        return opened, app.state.color_map_editor

    opened, after_close = with_views(scenario)
    assert opened == (True, "PS", "PS")
    assert after_close is None


def test_colormap_changes_only_affect_one_view(with_views):
    async def scenario(app, views):
        t, ps = views["T"].colormap, views["PS"].colormap
        before = (ps.preset, ps.invert, ps.use_log_scale)
        t.update(invert=not t.invert, use_log_scale="log")
        await settle(app, views.values())
        return before, (ps.preset, ps.invert, ps.use_log_scale), t.use_log_scale

    before, after, t_scale = with_views(scenario)
    assert after == before
    assert t_scale == "log"


def test_automatic_range_follows_the_data(with_views):
    async def scenario(app, views):
        landfrac = tuple(views["LANDFRAC"].colormap.color_range)
        await set_state(app, lev_idx=3, time_idx=0)
        await settle(app, views.values())
        return landfrac, tuple(views["T"].colormap.color_range)

    landfrac, t_range = with_views(scenario)
    assert landfrac == pytest.approx((0.0, 1.0), abs=1e-3)
    assert min(t_range) <= t_value(0, 3) <= max(t_range)


def test_custom_range_is_kept_when_the_slice_changes(with_views):
    async def scenario(app, views):
        cmap = views["T"].colormap
        cmap.update(override_range=True, color_value_min="150", color_value_max="300")
        await settle(app, views.values())
        custom = tuple(cmap.color_range)
        await set_state(app, lev_idx=2)
        await settle(app, views.values())
        return custom, tuple(cmap.color_range)

    custom, after = with_views(scenario)
    assert custom == (150, 300)
    assert after == (150, 300)


def test_delta_mode_centers_the_colorbar_at_zero(with_views):
    async def scenario(app, views):
        cmap = views["LANDFRAC"].colormap
        sequential = list(cmap.active_presets)
        cmap.update(diverging=True)
        await settle(app, views.values())
        auto = tuple(cmap.color_range)
        cmap.update(abs_max="4")
        await settle(app, views.values())
        return auto, tuple(cmap.color_range), sequential, cmap

    auto, user, sequential, cmap = with_views(scenario)
    assert auto[0] == pytest.approx(-auto[1])
    assert auto[1] > 0
    assert user == pytest.approx((-4, 4))
    # Swatches limited to diverging colormaps, one of them in use
    assert cmap.active_presets and set(cmap.active_presets) != set(sequential)
    assert cmap.preset in cmap.active_presets


# -----------------------------------------------------------------------------
# Cursor probe (cursor_probe.md)
# -----------------------------------------------------------------------------
def test_probe_is_off_by_default(with_views):
    async def scenario(app, views):
        return app.state.picking_mode

    assert with_views(scenario) is None


def test_probe_reports_lat_lon_and_every_loaded_variable(with_views):
    async def scenario(app, views):
        vm = app.view_manager
        await set_state(app, picking_mode="hover", hover_info="LANDFRAC")
        vm.render()
        vm._render_window.Render()
        # Move the cursor inside the LANDFRAC map, as the image region does
        # when it forwards mouse events (away from the center, where the
        # equator and central meridian grid lines would be picked instead)
        x0, y0, x1, y1 = views["LANDFRAC"].renderer.GetViewport()
        width, height = vm._render_window.GetSize()
        vm._render_window_interactor.SetEventPosition(
            int((x0 + 0.4 * (x1 - x0)) * width), int((y0 + 0.6 * (y1 - y0)) * height)
        )
        await wait_until(lambda: app.state.hover_tooltip, timeout=5, message="probe")
        return app.state.hover_tooltip

    info = with_views(scenario)
    assert info, "no value under the cursor"
    assert {"lat", "lon", "T", "PS", "LANDFRAC"} <= set(info)
    assert -90 <= info["lat"][0] <= 90
    assert info["T"][0] == pytest.approx(t_value(2, 0))
