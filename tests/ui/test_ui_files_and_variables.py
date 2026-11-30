"""docs/guides/quickview/file_selection.md and variable_selection.md, in the
browser: the file loading window and the variable selection panel.
"""

import re

import pytest
from playwright.sync_api import expect


def dialog(app):
    return app.page.locator(".v-dialog:has-text('File loading')")


def row_named(container, name):
    """Table row whose name cell is exactly ``name``."""
    cell = container.page.get_by_role("cell", name=name, exact=True)
    return container.locator("tbody tr").filter(has=cell).first


def row(app, name):
    return row_named(dialog(app), name)


def path_boxes(app):
    return dialog(app).get_by_placeholder("Paste a full path including the filename")


# -----------------------------------------------------------------------------
# File loading window
# -----------------------------------------------------------------------------
def test_full_new_analysis_flow(app, simulation, connectivity):
    """Open files, pick variables, load them: views replace the help page."""
    load = dialog(app).get_by_role("button", name="Load files")
    expect(dialog(app)).to_be_visible()
    expect(load).to_be_disabled()

    row(app, "connectivity_ne30pg2.nc").dblclick()
    expect(path_boxes(app).nth(1)).to_have_value(str(connectivity))
    expect(load).to_be_disabled()  # still missing the simulation file

    row(app, "simulation.nc").dblclick()
    expect(path_boxes(app).nth(0)).to_have_value(str(simulation))
    expect(load).to_be_enabled()
    load.click()

    expect(dialog(app)).to_be_hidden()
    panel = app.page.locator(".qv-variable-selection")
    expect(panel).to_be_visible()
    expect(panel.locator("tbody tr")).to_have_count(len(app.state("variables_listing")))

    load_vars = panel.get_by_role("button", name="Load 0 variable")
    expect(load_vars).to_be_disabled()
    for name in ("T", "PS"):
        row_named(panel, name).locator("input[type=checkbox]").check()
    load_vars = panel.get_by_role("button", name="Load 2 variables")
    expect(load_vars).to_be_enabled()
    load_vars.click()

    expect(app.view("T")).to_be_visible()
    expect(app.view("PS")).to_be_visible()
    expect(app.view("T")).to_contain_text("T")
    expect(load_vars).to_be_disabled()  # nothing new to load


def test_simulation_and_connectivity_buttons(app, simulation, connectivity):
    sim_button = dialog(app).get_by_role("button", name="Simulation")
    conn_button = dialog(app).get_by_role("button", name="Connectivity")
    expect(sim_button).to_be_disabled()  # nothing selected yet

    row(app, "simulation.nc").click()
    expect(sim_button).to_be_enabled()
    sim_button.click()
    row(app, "connectivity_ne30pg2.nc").click()
    conn_button.click()
    expect(path_boxes(app).nth(0)).to_have_value(str(simulation))
    expect(path_boxes(app).nth(1)).to_have_value(str(connectivity))

    row(app, "runs").click()  # a directory cannot be a data file
    expect(sim_button).to_be_disabled()

    dialog(app).get_by_role("button", name="Reset").click()
    expect(path_boxes(app).nth(0)).to_have_value("")
    expect(path_boxes(app).nth(1)).to_have_value("")


def test_filter_by_name(app):
    rows = dialog(app).locator("tbody tr")
    total = rows.count()
    dialog(app).get_by_placeholder("Filter by name").fill("connectivity")
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text("connectivity_ne30pg2.nc")
    dialog(app).get_by_placeholder("Filter by name").fill("")
    expect(rows).to_have_count(total)


def test_sort_by_column_heading(app):
    def names():
        return [
            n.strip()
            for n in dialog(app).locator("tbody tr td:first-child").all_inner_texts()
        ]

    original = names()
    assert original[0] == "runs"  # directories first
    heading = dialog(app).locator("thead th", has_text="Name")
    heading.click()
    assert names() == sorted(original)
    heading.click()
    assert names() == sorted(original, reverse=True)
    heading.click()
    assert names() == original

    dialog(app).locator("thead th", has_text="Size").click()
    sizes = dialog(app).locator("tbody tr td:nth-child(2)").all_inner_texts()
    assert sizes[0].strip() == "-"  # directory, no size, comes first


def test_navigation_buttons(app, data_dir):
    row(app, "runs").dblclick()
    expect(dialog(app).locator("tbody tr")).to_have_count(1)
    expect(row(app, "nested.txt")).to_be_visible()
    dialog(app).locator("button:has(.mdi-folder-upload-outline)").click()
    expect(row(app, "simulation.nc")).to_be_visible()
    dialog(app).locator("button:has(.mdi-folder-upload-outline)").click()
    expect(row(app, data_dir.name)).to_be_visible()
    dialog(app).locator("button:has(.mdi-home)").click()
    expect(row(app, "simulation.nc")).to_be_visible()


def test_cancel_closes_without_loading(app):
    dialog(app).get_by_role("button", name="Cancel").click()
    expect(dialog(app)).to_be_hidden()
    assert app.state("variables_listing") == []


@pytest.mark.xfail(
    strict=True,
    reason="pv_files_error has no initial value, so the browser does not react "
    "to it: after a failed load the button stays blue and enabled until the "
    "page is reloaded",
)
def test_invalid_files_block_loading_until_reset(app, data_dir, connectivity):
    path_boxes(app).nth(0).fill(str(data_dir / "notes.txt"))
    path_boxes(app).nth(1).fill(str(connectivity))
    load = dialog(app).get_by_role("button", name="Load files")
    load.click()
    app.wait_state("s.pv_files_error")
    expect(load).to_have_class(re.compile("bg-error"))
    expect(load).to_be_disabled()
    expect(dialog(app)).to_be_visible()
    dialog(app).get_by_role("button", name="Reset").click()
    assert app.state("pv_files_error") is False


def test_import_state_file_button(app):
    button = dialog(app).get_by_role("button", name="Import state file")
    expect(button).to_be_disabled()
    row(app, "settings.json").click()
    expect(button).to_be_disabled()  # JSON, but not a state file
    row(app, "analysis.json").click()
    expect(button).to_be_enabled()
    button.click()
    expect(app.view("T")).to_be_visible(timeout=60_000)
    expect(dialog(app)).to_be_hidden()


# -----------------------------------------------------------------------------
# Variable selection panel
# -----------------------------------------------------------------------------
def panel(app):
    return app.page.locator(".qv-variable-selection")


def listed(app):
    names = panel(app).locator("tbody tr td:nth-child(2)").all_inner_texts()
    return sorted(n.strip() for n in names)


def search(app, query):
    box = panel(app).get_by_placeholder("Filter")
    box.fill(query)
    app.page.wait_for_timeout(200)
    return listed(app)


# Name -> dimensions of the synthetic file, see tests/helpers
VARIABLES = {
    "lat": "ncol",
    "lon": "ncol",
    "area": "ncol",
    "LANDFRAC": "ncol",
    "PS": "time, ncol",
    "T": "time, lev, ncol",
    "U": "time, lev, ncol",
    "OMEGA": "time, ilev, ncol",
}


@pytest.mark.parametrize(
    "query, expected",
    [
        # Fuzzy: name or dimension names contain the text, case-insensitive
        ("omeg", ["OMEGA"]),
        ("ILEV", ["OMEGA"]),
        ("lev", ["OMEGA", "T", "U"]),
        ("frac", ["LANDFRAC"]),
        # Pattern: start / end of the variable name, case-insensitive
        ("l*", ["LANDFRAC", "lat", "lon"]),
        ("*A", ["OMEGA", "area"]),
        # Strict: exact name or full dimension list, case-sensitive
        ('"T"', ["T"]),
        ('"t"', []),
        ('"time, lev, ncol"', ["T", "U"]),
        # Several terms: all must match
        ("lev u", ["U"]),
        ("time *S", ["PS"]),
    ],
    ids=lambda v: v if isinstance(v, str) else None,
)
def test_filter_box_search_rules(loaded, query, expected):
    assert set(VARIABLES) <= set(listed(loaded))
    assert search(loaded, query) == sorted(expected)


def test_clearing_the_filter_restores_the_list(loaded):
    full = listed(loaded)
    search(loaded, "lev")
    panel(loaded).get_by_placeholder("Filter").hover()
    panel(loaded).locator(".v-field__clearable .mdi-close-circle").click()
    loaded.page.wait_for_timeout(200)
    assert listed(loaded) == full


def test_eye_icon_cycles_display_modes(loaded):
    loaded.set_state(variables_selected=["T", "PS"])
    eye = panel(loaded).locator(".v-input__prepend .v-icon")
    messages = panel(loaded).locator(".v-messages")

    expect(eye).to_have_class(re.compile("mdi-eye-outline"))
    expect(messages).to_have_text("Show selected and unselected variables")
    assert {"T", "PS", "U"} <= set(listed(loaded))

    eye.click()
    expect(eye).to_have_class(re.compile("mdi-eye-check-outline"))
    expect(messages).to_have_text("Show only selected variables")
    assert listed(loaded) == ["PS", "T"]

    eye.click()
    expect(eye).to_have_class(re.compile("mdi-eye-remove-outline"))
    expect(messages).to_have_text("Show only unselected variables")
    assert "T" not in listed(loaded) and "U" in listed(loaded)

    search(loaded, "lev")  # modes apply to the filtered list
    assert listed(loaded) == ["OMEGA", "U"]

    eye.click()
    expect(eye).to_have_class(re.compile("mdi-eye-outline"))


def test_select_all_checkbox(loaded):
    panel(loaded).locator("thead input[type=checkbox]").check()
    expect(panel(loaded).get_by_role("button", name="variables")).to_contain_text(
        f"Load {len(VARIABLES)} variables"
    )
    panel(loaded).locator("thead input[type=checkbox]").uncheck()
    assert loaded.state("variables_selected") == []


def test_group_tabs(loaded):
    loaded.set_state(variables_selected=["T", "U", "PS"])
    chips = panel(loaded).locator(".v-chip").filter(visible=True)
    expect(chips).to_have_count(2)  # one per shape with selected variables
    lev_chip = chips.filter(has_text="time, lev, ncol")
    expect(lev_chip).to_contain_text("2")

    lev_chip.click()  # sets the filter to that group
    expect(panel(loaded).get_by_placeholder("Filter")).to_have_value("time, lev, ncol")
    assert {"T", "U"} <= set(listed(loaded))
    lev_chip.click()  # second click clears it
    expect(panel(loaded).get_by_placeholder("Filter")).to_have_value("")

    lev_chip.locator(".v-chip__close").click()  # unselect the whole group
    loaded.page.wait_for_timeout(300)
    assert loaded.state("variables_selected") == ["PS"]
    expect(chips).to_have_count(1)


@pytest.mark.xfail(
    strict=True,
    reason="the group tab sets an unquoted (fuzzy) filter, so 'time, lev, ncol' "
    "also lists variables of the 'time, ilev, ncol' group",
)
def test_group_tab_lists_only_that_group(loaded):
    loaded.set_state(variables_selected=["T", "OMEGA"])
    panel(loaded).locator(".v-chip").filter(has_text="time, lev, ncol").click()
    loaded.page.wait_for_timeout(200)
    assert listed(loaded) == ["T", "U"]
