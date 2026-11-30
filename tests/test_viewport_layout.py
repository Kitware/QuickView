"""docs/guides/quickview/viewport_layout.md -- view size, grouping, order,
zoom / pan, and the per-view size menu (full screen).
"""

import pytest
from helpers import load_variables, open_files, set_state, settle

from e3sm_quickview.view_manager import auto_size_to_col

VARIABLES = ("T", "U", "PS", "LANDFRAC")


@pytest.fixture
def with_views(quickview, simulation, connectivity):
    """Run ``scenario(app, views)`` with VARIABLES loaded and sized.

    Views get a size as the browser would report it, so the shared render
    window is laid out and the camera can be reset.
    """

    def run(scenario):
        async def wrapped(app):
            await open_files(app, simulation, connectivity)
            views = await load_variables(app, VARIABLES)
            for view in views.values():
                view.update_size({"w": 400, "h": 200, "p": 1})
            await settle(app)
            app.view_manager.reset_camera()
            await settle(app)
            return await scenario(app, views)

        return quickview(wrapped)

    return run


def sizes(views):
    return {name: view.config.size for name, view in views.items()}


@pytest.mark.parametrize(
    "n_cols, size", [(1, 12), (2, 6), (3, 4), (4, 3), (6, 2)], ids=lambda v: str(v)
)
def test_column_layout(with_views, n_cols, size):
    """Keys 1, 2, 3, 4, 6 split the viewport evenly in that many columns."""

    async def scenario(app, views):
        app.view_manager.apply_size(n_cols)
        await settle(app)
        return sizes(views)

    assert set(with_views(scenario).values()) == {size}


def test_auto_flow_shares_each_row(with_views):
    """Key `=`: no fixed column width."""

    async def scenario(app, views):
        app.view_manager.apply_size("flow")
        await settle(app)
        return sizes(views)

    assert not any(with_views(scenario).values())


def test_auto_columns_when_ungrouped(with_views):
    """Key `0`: number of columns chosen from the number of views."""

    async def scenario(app, views):
        await set_state(app, layout_grouped=False)
        app.view_manager.apply_size(1)
        app.view_manager.apply_size(0)
        await settle(app)
        return sizes(views)

    assert set(with_views(scenario).values()) == {auto_size_to_col(len(VARIABLES))}


@pytest.mark.xfail(
    strict=True,
    raises=KeyError,
    reason="apply_size(0) still looks up the legacy 's'/'m'/'i' variable types "
    "when views are grouped, so the Auto layout (key 0) fails",
)
def test_auto_columns_per_group_when_grouped(with_views):
    """Key `0` with grouped views: the column count is chosen per group."""

    async def scenario(app, views):
        await set_state(app, layout_grouped=True)
        app.view_manager.apply_size(0)
        await settle(app)
        return sizes(views)

    assert with_views(scenario) == {
        "T": auto_size_to_col(2),
        "U": auto_size_to_col(2),
        "PS": auto_size_to_col(1),
        "LANDFRAC": auto_size_to_col(1),
    }


def test_variables_are_grouped_by_default(with_views):
    async def scenario(app, views):
        return app.state.layout_grouped

    assert with_views(scenario) is True


def test_variable_menu_lists_same_group_or_all_variables(with_views):
    """Click on a view title: other variables of the group, or all of them."""

    async def scenario(app, views):
        grouped = {n: list(v.config.swap_group) for n, v in views.items()}
        await set_state(app, layout_grouped=False)  # key G
        ungrouped = {n: list(v.config.swap_group) for n, v in views.items()}
        return grouped, ungrouped

    grouped, ungrouped = with_views(scenario)
    assert grouped == {"T": ["U"], "U": ["T"], "PS": [], "LANDFRAC": []}
    assert ungrouped["T"] == ["LANDFRAC", "PS", "U"]
    assert ungrouped["PS"] == ["LANDFRAC", "T", "U"]


def test_choosing_a_variable_swaps_the_views(with_views):
    async def scenario(app, views):
        t, u = views["T"].config, views["U"].config
        t.size = 12
        before = (t.order, u.order, t.size, u.size)
        app.ctrl.swap_variables("T", "U")
        await settle(app)
        return before, (t.order, u.order, t.size, u.size)

    (t_order, u_order, t_size, u_size), after = with_views(scenario)
    assert after == (u_order, t_order, u_size, t_size)


def test_views_have_distinct_orders(with_views):
    async def scenario(app, views):
        return [v.config.order for v in views.values()]

    orders = with_views(scenario)
    assert len(set(orders)) == len(orders)
    assert 0 not in orders


# -----------------------------------------------------------------------------
# Zoom, pan and auto zoom
# -----------------------------------------------------------------------------
def camera(app):
    cam = app.view_manager._camera
    return cam.GetParallelScale(), tuple(cam.GetFocalPoint())


def test_zoom_buttons_and_auto_zoom(with_views):
    async def scenario(app, views):
        scale_fit, _ = camera(app)
        app.view_manager.zoom(0.8333333)  # Zoom in
        scale_in, _ = camera(app)
        app.view_manager.zoom(1.2)  # Zoom out
        app.view_manager.zoom(1.2)
        scale_out, _ = camera(app)
        app.view_manager.reset_camera()  # Auto zoom (Z)
        scale_reset, _ = camera(app)
        return scale_fit, scale_in, scale_out, scale_reset

    fit, zoom_in, zoom_out, reset = with_views(scenario)
    assert zoom_in < fit < zoom_out
    assert reset == pytest.approx(fit)


def test_pan_buttons_move_the_plots(with_views):
    async def scenario(app, views):
        _, start = camera(app)
        app.view_manager.pan(1, 0)  # Pan left
        _, left = camera(app)
        app.view_manager.pan(-1, 0)  # Pan right
        app.view_manager.pan(0, -1)  # Pan up
        _, up = camera(app)
        return start, left, up

    start, left, up = with_views(scenario)
    assert left[0] > start[0] and left[1] == pytest.approx(start[1])
    assert up[1] < start[1] and up[0] == pytest.approx(start[0])


def test_zoom_and_pan_keys_need_their_controls_open(with_views):
    """Shift+arrows / arrows only work while the controls are expanded."""

    async def scenario(app, views):
        vm = app.view_manager
        seen = {}
        await set_state(app, active_tools=[], show_zoom_controls=True)
        before = camera(app)
        vm.guarded_zoom(0.83)
        vm.guarded_pan(1, 0)
        seen["panel closed"] = camera(app) == before

        await set_state(
            app,
            active_tools=["adjust-layout"],
            show_zoom_controls=False,
            show_pan_controls=False,
        )
        vm.guarded_zoom(0.83)
        vm.guarded_pan(1, 0)
        seen["controls collapsed"] = camera(app) == before

        await set_state(app, show_zoom_controls=True)
        vm.guarded_zoom(0.83)
        seen["zoom open"] = camera(app)[0] < before[0]

        await set_state(app, show_pan_controls=True)
        vm.guarded_pan(1, 0)
        seen["pan open"] = camera(app)[1] != before[1]
        return seen

    assert with_views(scenario) == {
        "panel closed": True,
        "controls collapsed": True,
        "zoom open": True,
        "pan open": True,
    }


# -----------------------------------------------------------------------------
# Per-view size menu
# -----------------------------------------------------------------------------
def test_full_screen_shows_a_single_view(with_views):
    async def scenario(app, views):
        window = app.view_manager._render_window
        n_all = window.GetRenderers().GetNumberOfItems()
        await set_state(app, active_layout=views["PS"].name)
        app.view_manager.compute_layout()
        renderers = list(window.GetRenderers())
        await set_state(app, active_layout="auto_layout")
        app.view_manager.compute_layout()
        n_back = window.GetRenderers().GetNumberOfItems()
        return n_all, renderers, views["PS"].renderer, n_back

    n_all, renderers, ps_renderer, n_back = with_views(scenario)
    assert n_all == len(VARIABLES)
    assert renderers == [ps_renderer]
    assert n_back == len(VARIABLES)
