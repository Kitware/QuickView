"""In the browser: individual views, control panels and menus, and exports.

docs/guides/quickview/ individual_views.md, cursor_probe.md,
slice_selection.md, viewport_layout.md, map_related.md, saving_images.md and
file_selection.md#state-files.
"""

import io
import json
import re
import zipfile

import pytest
from playwright.sync_api import expect


DISABLED = re.compile("v-icon-btn--disabled")


def menu_titles(app):
    menu = app.menu()
    expect(menu).to_be_visible()
    return [t.strip() for t in menu.locator(".v-list-item-title").all_text_contents()]


# -----------------------------------------------------------------------------
# Individual views
# -----------------------------------------------------------------------------
def test_view_header_shows_name_capture_and_probe_buttons(with_views):
    header = with_views.view("T").locator(".v-row").first
    expect(header).to_contain_text("T")
    for icon in (
        "mdi-camera-outline",
        "mdi-cursor-default-click-outline",
        "mdi-cursor-default-gesture-outline",
    ):
        expect(header.locator(f".{icon}")).to_be_visible()
    expect(header).to_contain_text("avg =")


def test_probe_mode_is_shared_by_all_views(with_views):
    hover = ".mdi-cursor-default-gesture-outline"
    with_views.view("T").locator(hover).click()
    assert with_views.state("picking_mode") == "hover"
    for name in ("T", "U", "PS"):
        button = with_views.view(name).locator(f"button:has({hover})")
        expect(button).to_have_class(re.compile("v-icon-btn--active"))
    with_views.view("PS").locator(".mdi-cursor-default-click-outline").click()
    assert with_views.state("picking_mode") == "click"
    with_views.view("PS").locator(".mdi-cursor-default-click-outline").click()
    assert with_views.state("picking_mode") is None


def test_colorbar_click_opens_the_colormap_popup(with_views):
    page = with_views.page
    with_views.view("PS").locator(".tcmap-horizontal").click()
    popup = page.locator(".v-dialog", has_text="Adjust color map for PS")
    expect(popup).to_be_visible()
    for icon in ("mdi-palette", "mdi-invert-colors", "mdi-pencil"):
        expect(popup.locator(f".{icon}").first).to_be_visible()
    popup.locator(".v-card-item button:has(.mdi-close)").click()
    expect(popup).to_be_hidden()


def test_variable_menu_in_view_title_swaps_views(with_views):
    def order(name):
        return with_views.view(name).evaluate(
            "e => e.closest('.v-col[style*=order]')?.style.order"
        )

    t_order, u_order = order("T"), order("U")
    with_views.view("T").locator(".text-subtitle-2", has_text="T").click()
    menu = with_views.menu()
    expect(menu.locator(".v-list-item")).to_have_count(1)  # grouped: only U
    menu.get_by_text("U", exact=True).click()
    with_views.wait_idle()
    assert (order("T"), order("U")) == (u_order, t_order)


# -----------------------------------------------------------------------------
# Slice selection and animation panels
# -----------------------------------------------------------------------------
def test_slice_tabs_show_index_count_value_and_units(with_views):
    with_views.set_state(lev_idx=1)
    slices = with_views.page.locator(".qv-toolbar-slices")
    lev = slices.locator(".v-sheet", has_text="lev")
    expect(lev).to_contain_text("(2/4)")
    expect(lev).to_contain_text("300.00 hPa")
    expect(slices.locator(".v-sheet", has_text="time")).to_contain_text("(3/3)")

    lev.locator(".v-label", has_text="lev").first.click()  # expand
    expect(lev.locator(".v-slider")).to_be_visible()
    number = lev.locator("input[type=number]")
    number.fill("4")
    number.dispatch_event("change")
    with_views.wait_state("s.lev_idx === 3")
    lev.locator(".v-label", has_text="lev").first.click()  # collapse
    expect(lev.locator(".v-slider")).to_have_count(0)
    expect(lev).to_contain_text("(4/4)")


def test_animation_panel_steps_through_a_dimension(with_views):
    bar = with_views.page.locator(".qv-toolbar-animation")
    bar.locator(".v-select").click()
    with_views.menu().get_by_text("lev", exact=True).click()
    with_views.wait_state("s.animation_track === 'lev'")

    first, previous, next_, last = (
        bar.locator(f"button:has(.mdi-{icon})")
        for icon in ("page-first", "chevron-left", "chevron-right", "page-last")
    )
    expect(first).to_have_class(DISABLED)
    next_.click()
    with_views.wait_state("s.lev_idx === 1")
    last.click()
    with_views.wait_state("s.lev_idx === 3")
    expect(last).to_have_class(DISABLED)
    previous.click()
    with_views.wait_state("s.lev_idx === 2")
    first.click()
    with_views.wait_state("s.lev_idx === 0")


def test_animation_play_and_stop(with_views):
    bar = with_views.page.locator(".qv-toolbar-animation")
    play = bar.locator("button:has(.mdi-play)").last  # forward
    play.click()
    with_views.wait_state("s.animation_play && s.animation_step > 0")
    reverse = bar.locator("button:has(.mdi-play)").first
    expect(reverse).to_have_class(DISABLED)  # one direction at a time
    bar.locator("button:has(.mdi-stop)").click()
    with_views.wait_state("!s.animation_play")


# -----------------------------------------------------------------------------
# Menus and panels
# -----------------------------------------------------------------------------
def test_column_layout_menu(with_views):
    with_views.press("p")
    layout = with_views.page.locator(".qv-toolbar-layout")
    layout.locator("button:has(.mdi-view-column)").click()
    entries = menu_titles(with_views)
    assert entries == [
        "Auto flow",
        "Auto",
        "1 column",
        "2 columns",
        "3 columns",
        "4 columns",
        "6 columns",
    ]
    with_views.menu().get_by_text("3 columns").click()
    col = with_views.view("T").locator(
        "xpath=ancestor::div[contains(@class,'v-col')][1]"
    )
    expect(col).to_have_class(re.compile("v-col-4"))


def test_layout_toggles_reveal_their_controls(with_views):
    with_views.press("p")
    layout = with_views.page.locator(".qv-toolbar-layout")
    expect(layout.locator(".v-slider")).to_have_count(0)
    layout.locator("button:has(.mdi-arrow-expand-vertical)").click()
    expect(layout.locator(".v-slider")).to_be_visible()  # aspect ratio
    layout.locator("button:has(.mdi-magnify-plus-cursor)").click()
    expect(layout.locator("button:has(.mdi-plus)")).to_be_visible()
    expect(layout.locator("button:has(.mdi-minus)")).to_be_visible()
    layout.locator("button:has(.mdi-pan)").click()
    for direction in ("up", "down", "left", "right"):
        expect(layout.locator(f"button:has(.mdi-arrow-{direction})")).to_be_visible()


def test_grouped_views_have_one_colored_bar_per_group(with_views):
    alerts = with_views.page.locator(".all-variables .v-alert")
    expect(alerts).to_have_count(2)  # (time, lev, ncol) and (time, ncol)
    with_views.press("g")
    expect(alerts).to_have_count(0)


def test_map_projection_menu(with_views):
    with_views.toolbar_button("mdi-earth").click()
    menu = with_views.page.locator(".v-overlay--active .v-overlay__content").last
    for title in ("Cylindrical Equidistant", "Robinson", "Mollweide", "Spherical"):
        expect(menu.get_by_text(title, exact=True)).to_be_visible()
    expect(menu).to_contain_text("Lat-lon grid line spacing")
    for spacing in ("1°", "2°", "5°", "10°", "15°", "30°"):
        expect(menu.get_by_role("button", name=spacing, exact=True)).to_be_visible()
    expect(menu).to_contain_text("Coastline resolution")
    for level in ("None", "Low", "Medium", "High"):
        expect(menu.get_by_role("button", name=level, exact=True)).to_be_visible()

    menu.get_by_text("Robinson", exact=True).click()
    with_views.wait_state("s.projection[0] === 'Robinson'")
    menu.get_by_role("button", name="10°", exact=True).click()
    with_views.wait_state("s.grid_interval === 10")
    menu.get_by_role("button", name="None", exact=True).click()
    with_views.wait_state("s.continent_level === -1")


def test_background_color_menu(with_views):
    with_views.toolbar_button("mdi-format-color-fill").click()
    entries = menu_titles(with_views)
    assert entries[0] == "Dark gradient background"
    assert {"White", "Light Gray", "Soft Black"} <= set(entries)


def test_cropping_panel_and_map_center(with_views):
    with_views.press("l")
    crop = with_views.page.locator(".qv-toolbar-cropping")
    expect(crop).to_contain_text("Longitude")
    expect(crop).to_contain_text("[-180, 180]")
    expect(crop).to_contain_text(re.compile(r"\[\s*-90,\s*90\s*\]"))
    expect(crop.locator(".v-range-slider")).to_have_count(2)

    lat_center = crop.locator(".v-number-input", has_text="Latitude").locator("input")
    expect(lat_center).to_be_disabled()  # Mollweide: centered on the equator
    with_views.press("n")
    expect(lat_center).to_be_enabled()  # spherical: both can change

    with_views.set_state(spherical_center_lon=90)
    expect(crop).to_contain_text("[-90, 270]")  # 180 degrees on each side


# -----------------------------------------------------------------------------
# Saving images (saving_images.md)
# -----------------------------------------------------------------------------
def test_capture_viewport_as_png(with_views):
    with_views.set_state(lev_idx=2)
    with_views.wait_idle()
    with with_views.page.expect_download() as info:
        with_views.toolbar_button("mdi-camera-outline").click()
    name = info.value.suggested_filename
    assert name.startswith("Viewport-")
    assert re.fullmatch(r"Viewport(-[a-z]+-\d+)+\.png", name)
    assert "-lev-2" in name
    assert info.value.path().read_bytes()[:4] == b"\x89PNG"


def test_capture_single_view_as_png(with_views):
    with with_views.page.expect_download() as info:
        with_views.view("PS").locator(".mdi-camera-outline").click()
    name = info.value.suggested_filename
    assert name.startswith("PS-")
    assert name.endswith(".png")


def test_animation_export(with_views):
    bar = with_views.page.locator(".qv-toolbar-animation")
    bar.locator(".v-select").click()
    with_views.menu().get_by_text("lev", exact=True).click()
    with_views.wait_state("s.animation_track === 'lev'")

    bar.locator("button:has(.mdi-download-multiple-outline)").click()
    menu = with_views.menu()
    menu.get_by_text("Viewport", exact=True).click()
    menu.get_by_text("T", exact=True).click()
    with with_views.page.expect_download(timeout=120_000) as info:
        menu.get_by_text("Export animation").click()
        expect(bar.locator(".v-progress-circular")).to_be_visible()
    assert info.value.suggested_filename == "quickview-animation.zip"
    names = zipfile.ZipFile(io.BytesIO(info.value.path().read_bytes())).namelist()
    # one image per lev index, for the viewport and for T
    assert len(names) == 2 * 4
    assert sum(n.startswith("Viewport-") for n in names) == 4
    assert sum(n.startswith("T-") for n in names) == 4


# -----------------------------------------------------------------------------
# State files (file_selection.md#state-files)
# -----------------------------------------------------------------------------
def test_save_state_entry_needs_loaded_variables(loaded):
    loaded.toolbar_button("mdi-folder-arrow-left-right-outline").click()
    save = loaded.menu().locator(".v-list-item", has_text="Save state file")
    expect(save).to_have_class(re.compile("v-list-item--disabled"))
    expect(loaded.menu()).to_contain_text("Upload state file")


def test_save_state_file(with_views):
    with_views.press("e")
    dialog = with_views.page.locator(".v-dialog", has_text="Save QuickView State file")
    expect(dialog).to_be_visible()
    filename = dialog.locator("input").first
    expect(filename).to_have_value("quickview-state.json")
    filename.fill("my-analysis.json")
    dialog.locator("textarea").first.fill("lev 2 of T")
    with with_views.page.expect_download() as info:
        dialog.get_by_role("button", name="Save").click()
    assert info.value.suggested_filename == "my-analysis.json"
    content = json.loads(info.value.path().read_text())
    assert content["origin"]["comment"] == "lev 2 of T"
    assert content["variables-selection"] == ["T", "U", "PS"]
    expect(dialog).to_be_hidden()


def test_upload_state_file(with_views, tmp_path):
    with with_views.page.expect_download() as info:
        with_views.press("e")
        with_views.page.keyboard.press("Enter")
    state = json.loads(info.value.path().read_text())
    state["variables-selection"] = ["PS"]
    state["views"] = [v for v in state["views"] if v["name"] == "PS"]
    state["layout"]["grouped"] = False
    path = tmp_path / "edited.json"
    path.write_text(json.dumps(state))

    with with_views.page.expect_file_chooser() as chooser:
        with_views.press("i")
    chooser.value.set_files(str(path))
    with_views.wait_state("s.variables_selected.length === 1 && !s.layout_grouped")
    expect(with_views.view("T")).to_have_count(0)
    expect(with_views.view("PS")).to_be_visible()
    assert with_views.state("picking_mode") is None


@pytest.mark.parametrize("mode", ["hover", "click"])
def test_loading_a_state_turns_the_probe_off(with_views, mode, tmp_path):
    with with_views.page.expect_download() as info:
        with_views.press("e")
        with_views.page.keyboard.press("Enter")
    path = tmp_path / "state.json"
    path.write_text(info.value.path().read_text())
    with_views.set_state(picking_mode=mode)
    with with_views.page.expect_file_chooser() as chooser:
        with_views.press("i")
    chooser.value.set_files(str(path))
    with_views.wait_state("s.picking_mode === null")
