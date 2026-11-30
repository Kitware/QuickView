"""docs/guides/quickview/ui_overview.md and shortcuts.md, in the browser.

The toolbar buttons and keyboard shortcut tables are read from the doc pages,
so a button or shortcut added to (or removed from) the docs without the app
following -- or the other way around -- fails here.
"""

import re

import pytest
from playwright.sync_api import expect

from e3sm_quickview import __version__

TOOLBAR_ICONS = {
    "QuickView": None,
    "Auto zoom": "mdi-fit-to-page-outline",
    "State Import/Export": "mdi-folder-arrow-left-right-outline",
    "File loading": "mdi-file-upload-outline",
    "Variable selection": "mdi-list-status",
    "Slice selection": "mdi-tune-variant",
    "Animation controls": "mdi-video",
    "Viewport layout": "mdi-view-module",
    "Map Projection": "mdi-earth",
    "Lat/Lon cropping": "mdi-web",
    "Capture viewport as png": "mdi-camera-outline",
    "Background Colors": "mdi-format-color-fill",
}


def toolbar_doc_table(doc_table):
    """(tooltip, mdi icon or None) of each row of the ui_overview.md table."""
    rows = doc_table("ui_overview.md", "Icon")
    return [
        (
            r[1].replace("**", "").strip(),
            m.group(1) if (m := re.search(r'MdiIcon name="([^"]+)"', r[0])) else None,
        )
        for r in rows
    ]


def test_toolbar_buttons_match_the_doc_table(app, doc_table):
    """Same buttons, same order, same names and icons as ui_overview.md."""
    assert toolbar_doc_table(doc_table) == list(TOOLBAR_ICONS.items())
    documented = list(TOOLBAR_ICONS)

    app.press("h")  # expanded toolbar shows the names
    items = app.page.locator(".qv-main-toolbar-buttons > .v-list > .v-list-item")
    titles = [t.strip() for t in items.all_inner_texts()]
    assert titles[0] == f"QuickView {__version__}"
    assert [t.splitlines()[0] for t in titles[1:]] == documented[1:]


def test_collapsed_toolbar_shows_names_in_tooltips(loaded):
    loaded.toolbar_button("mdi-video").hover()
    tooltip = loaded.page.locator(".v-tooltip .v-overlay__content").filter(visible=True)
    expect(tooltip).to_have_text("Animation controls")


def test_quickview_icon_and_h_expand_the_toolbar(loaded):
    assert loaded.state("compact_drawer") is True
    loaded.press("h")
    assert loaded.state("compact_drawer") is False
    loaded.page.locator(".qv-main-toolbar-buttons .v-list-item").first.click()
    loaded.page.wait_for_timeout(300)
    assert loaded.state("compact_drawer") is True


def test_version_is_shown_at_the_bottom_of_the_toolbar(app):
    expect(app.page.locator(".qv-main-toolbar")).to_contain_text(__version__)


def test_help_page_is_shown_while_no_variable_is_selected(loaded):
    """It summarizes the toolbar buttons and the keyboard shortcuts."""
    main = loaded.page.locator(".v-main")
    for name in TOOLBAR_ICONS:
        if name != "QuickView":
            expect(main.get_by_text(name, exact=True).first).to_be_visible()
    expect(main.locator(".v-hotkey").first).to_be_visible()
    loaded.load_variables("T")
    expect(main.get_by_text("Lat/Lon cropping", exact=True)).to_have_count(0)


def test_variable_selection_is_disabled_until_files_are_loaded(app, simulation):
    button = app.toolbar_button("mdi-list-status")
    expect(button).to_have_class(re.compile("v-list-item--disabled"))


# -----------------------------------------------------------------------------
# Keyboard shortcuts (shortcuts.md)
# -----------------------------------------------------------------------------
PANEL_KEYS = {
    "V": "select-fields",
    "S": "select-slice-time",
    "A": "animation-controls",
    "P": "adjust-layout",
    "L": "adjust-databounds",
    "F": "load-data",
}
PROJECTION_KEYS = {
    "C": "Cyl. Equidistant",
    "R": "Robinson",
    "M": "Mollweide",
    "N": "Spherical",
}
COLUMN_KEYS = {"1": 12, "2": 6, "3": 4, "4": 3, "6": 2}
OTHER_KEYS = {"H", "Z", "E", "I", "Esc", "G", "=", "0"}
# Zoom / pan only move the server-side camera, which the browser cannot read:
# they are checked in tests/test_viewport_layout.py (as is Z, auto zoom).
CAMERA_KEYS = {"Shift", "↑", "↓", "←", "→"}


def test_every_documented_shortcut_is_covered(doc_table):
    """Each key of the shortcut tables in shortcuts.md has a test."""
    keys = {
        key
        for row in doc_table("shortcuts.md", "Key")
        for key in re.findall(r"`([^`]+)`", row[0])
    }
    covered = (
        set(PANEL_KEYS)
        | set(PROJECTION_KEYS)
        | set(COLUMN_KEYS)
        | OTHER_KEYS
        | CAMERA_KEYS
    )
    assert keys == covered


@pytest.mark.parametrize("key, panel", PANEL_KEYS.items(), ids=PANEL_KEYS.keys())
def test_panel_shortcuts(loaded, key, panel):
    loaded.set_state(active_tools=[])
    loaded.press(key.lower())
    assert panel in loaded.state("active_tools")
    if key != "F":  # the file dialog grabs the keyboard; closed with Cancel
        loaded.press(key.lower())
        assert panel not in loaded.state("active_tools")


def test_panels_are_shown_and_hidden(with_views):
    page = with_views.page
    with_views.set_state(active_tools=[])
    for key, selector in (
        ("p", ".qv-toolbar-layout"),
        ("l", ".qv-toolbar-cropping"),
        ("s", ".qv-toolbar-slices"),
        ("a", ".qv-toolbar-animation"),
    ):
        expect(page.locator(selector)).to_be_hidden()
        with_views.press(key)
        expect(page.locator(selector)).to_be_visible()


@pytest.mark.parametrize(
    "key, projection", PROJECTION_KEYS.items(), ids=PROJECTION_KEYS.keys()
)
def test_projection_shortcuts(with_views, key, projection):
    if projection == "Mollweide":
        with_views.press("r")
    with_views.press(key.lower())
    assert with_views.state("projection") == [projection]


def test_g_toggles_grouping(with_views):
    assert with_views.state("layout_grouped") is True
    with_views.press("g")
    assert with_views.state("layout_grouped") is False
    with_views.press("g")
    assert with_views.state("layout_grouped") is True


def column_of(app, name):
    return app.view(name).locator("xpath=ancestor::div[contains(@class,'v-col')][1]")


@pytest.mark.parametrize("key, size", COLUMN_KEYS.items(), ids=COLUMN_KEYS.keys())
def test_column_shortcuts(with_views, key, size):
    with_views.press(key)
    expect(column_of(with_views, "T")).to_have_class(re.compile(f"v-col-{size}"))
    with_views.press("=")
    with_views.press(f"Alt+{key}")  # also works with Alt held down
    expect(column_of(with_views, "PS")).to_have_class(re.compile(f"v-col-{size}"))


def test_auto_flow_shortcut(with_views):
    with_views.press("2")
    with_views.press("=")
    expect(column_of(with_views, "T")).not_to_have_class(re.compile(r"v-col-\d"))


def test_auto_shortcut_when_ungrouped(with_views):
    with_views.press("g")
    with_views.press("1")
    with_views.press("0")
    expect(column_of(with_views, "T")).to_have_class(re.compile("v-col-4"))


def test_escape_closes_panels_and_collapses_toolbar(with_views):
    with_views.press("h")
    with_views.press("p")
    with_views.press("l")
    with_views.press("Escape")
    assert with_views.state("active_tools") == []
    assert with_views.state("compact_drawer") is True
    expect(with_views.page.locator(".qv-variable-selection")).to_have_attribute(
        "inert", ""
    )  # closed drawer
