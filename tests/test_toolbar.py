"""docs/guides/quickview/ui_overview.md and shortcuts.md -- server side.

The toolbar toggles and the shortcuts bound to them change ``active_tools``
(the open control panels) and ``compact_drawer`` (toolbar collapsed). What
the browser shows for those is covered by tests/ui.
"""

import pytest
from helpers import load_variables, open_files, set_state, settle

PANELS = {
    "V": "select-fields",
    "S": "select-slice-time",
    "A": "animation-controls",
    "P": "adjust-layout",
    "L": "adjust-databounds",
    "F": "load-data",
}


@pytest.mark.parametrize("key, panel", PANELS.items(), ids=PANELS.keys())
def test_toggle_shows_then_hides_a_panel(quickview, key, panel):
    async def scenario(app):
        await set_state(app, active_tools=[])
        app.toggle_toolbar(panel)
        await settle(app)
        shown = list(app.state.active_tools)
        app.toggle_toolbar(panel)
        await settle(app)
        return shown, list(app.state.active_tools)

    assert quickview(scenario) == ([panel], [])


def test_panels_can_be_open_together(quickview):
    async def scenario(app):
        await set_state(app, active_tools=[])
        for panel in ("select-slice-time", "adjust-layout", "adjust-databounds"):
            app.toggle_toolbar(panel)
        await settle(app)
        return set(app.state.active_tools)

    assert quickview(scenario) == {
        "select-slice-time",
        "adjust-layout",
        "adjust-databounds",
    }


def test_escape_closes_panels_and_collapses_toolbar(quickview):
    async def scenario(app):
        await set_state(
            app, active_tools=["adjust-layout", "select-fields"], compact_drawer=False
        )
        app.toggle_toolbar()  # Esc
        await settle(app)
        return app.state.active_tools, app.state.compact_drawer

    assert quickview(scenario) == ([], True)


def test_toolbar_starts_collapsed(quickview):
    async def scenario(app):
        return app.state.compact_drawer

    assert quickview(scenario) is True


def test_layout_shortcuts_apply_to_loaded_views(quickview, simulation, connectivity):
    """1-6 / 0 / = do nothing before any variable is loaded, then resize."""

    async def scenario(app):
        app.view_manager.apply_size(2)  # no view yet: ignored
        await open_files(app, simulation, connectivity)
        views = await load_variables(app, ["T", "PS"])
        app.view_manager.apply_size(3)
        await settle(app)
        return {v.config.size for v in views.values()}

    assert quickview(scenario) == {4}
