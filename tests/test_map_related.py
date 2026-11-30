"""docs/guides/quickview/map_related.md -- projection, grid lines, coastlines,
background color, lat/lon cropping and map center.
"""

import pytest
from helpers import load_variables, open_files, set_state, settle

DARK_GRADIENT = [84 / 255, 89 / 255, 109 / 255, 0, 0, 42 / 255]


@pytest.fixture
def with_views(quickview, simulation, connectivity):
    def run(scenario):
        async def wrapped(app):
            await open_files(app, simulation, connectivity)
            views = await load_variables(app, ["T", "PS"])
            for view in views.values():
                view.update_size({"w": 400, "h": 200, "p": 1})
            await settle(app)
            return await scenario(app, views)

        return quickview(wrapped)

    return run


def bounds(app):
    reader = app.source.data_reader
    reader.vtk_geometry.Update()
    return reader.vtk_geometry.GetOutput().GetBounds()


# -----------------------------------------------------------------------------
# Projection, grid lines, coastlines
# -----------------------------------------------------------------------------
def test_default_projection_is_mollweide(with_views):
    async def scenario(app, views):
        return app.state.projection, app.source.projection

    assert with_views(scenario) == (["Mollweide"], "Mollweide")


@pytest.mark.parametrize(
    "projection", ["Cyl. Equidistant", "Robinson", "Mollweide", "Spherical"]
)
def test_projection_applies_to_data_coastlines_and_grid(with_views, projection):
    async def scenario(app, views):
        await set_state(app, projection=[projection])
        src = app.source
        filters = (src.data_reader.proj, src.continent.proj, src.grid_lines.proj)
        return [src.projection, *(f.Projection == projection for f in filters)], bounds(
            app
        )

    used, (x0, x1, y0, y1, z0, z1) = with_views(scenario)
    assert used == [projection, True, True, True]
    if projection == "Spherical":
        assert z1 - z0 > 0  # a globe
    else:
        assert z1 - z0 == pytest.approx(0)  # a flat map
        assert x1 - x0 > y1 - y0


@pytest.mark.parametrize("interval", [1, 2, 5, 10, 15, 30])
def test_grid_line_spacing(with_views, interval):
    async def scenario(app, views):
        await set_state(app, grid_interval=interval)
        return app.source.grid_lines.grid_lines.Interval

    assert with_views(scenario) == interval


def test_grid_line_spacing_defaults_to_30(with_views):
    async def scenario(app, views):
        return app.state.grid_interval, app.source.grid_lines.grid_lines.Interval

    assert with_views(scenario) == (30, 30)


@pytest.mark.parametrize(
    "level, visible, file",
    [(-1, False, None), (0, True, "low"), (1, True, "med"), (2, True, "high")],
    ids=["None", "Low", "Medium", "High"],
)
def test_coastline_resolution(with_views, level, visible, file):
    async def scenario(app, views):
        await set_state(app, continent_level=level)
        continent = app.source.continent
        return bool(continent.actor.visibility), continent.reader.FileName[0]

    is_visible, file_name = with_views(scenario)
    assert is_visible is visible
    if file:
        assert f"coastlines-{file}" in file_name


# -----------------------------------------------------------------------------
# Background color
# -----------------------------------------------------------------------------
def test_default_background_is_dark_gradient(with_views):
    async def scenario(app, views):
        r = views["T"].renderer
        return bool(r.gradient_background), [*r.background, *r.background2]

    gradient, colors = with_views(scenario)
    assert gradient
    assert colors == pytest.approx(DARK_GRADIENT)


def test_background_color_applies_to_every_view(with_views):
    async def scenario(app, views):
        app.view_manager.update_background([1, 1, 1])  # White
        await settle(app)
        white = {
            n: (bool(v.renderer.gradient_background), tuple(v.renderer.background))
            for n, v in views.items()
        }
        app.view_manager.update_background(DARK_GRADIENT)
        await settle(app)
        gradient = all(v.renderer.gradient_background for v in views.values())
        return white, gradient

    white, gradient = with_views(scenario)
    assert white == {"T": (False, (1, 1, 1)), "PS": (False, (1, 1, 1))}
    assert gradient


def test_new_views_use_the_chosen_background(with_views):
    async def scenario(app, views):
        app.view_manager.update_background([0.5, 0.5, 0.5])
        views = await load_variables(app, ["T", "PS", "LANDFRAC"])
        r = views["LANDFRAC"].renderer
        return bool(r.gradient_background), tuple(r.background)

    assert with_views(scenario) == (False, (0.5, 0.5, 0.5))


# -----------------------------------------------------------------------------
# Geographical region and map center
# -----------------------------------------------------------------------------
def test_latitude_and_longitude_sliders_crop_the_data(with_views):
    async def scenario(app, views):
        await set_state(app, projection=["Cyl. Equidistant"])
        full = bounds(app)
        await set_state(app, crop_latitude=[-30, 60], crop_longitude=[-90, 90])
        return full, bounds(app), app.source.data_reader._crop.LatitudeRange

    full, cropped, lat_range = with_views(scenario)
    assert list(lat_range) == [-30, 60]
    assert cropped[1] - cropped[0] < full[1] - full[0]
    assert cropped[3] - cropped[2] < full[3] - full[2]


def test_text_inputs_and_sliders_stay_in_sync(with_views):
    async def scenario(app, views):
        await set_state(app, crop_longitude=[-100, 20])
        from_slider = app.state.crop_longitude_min, app.state.crop_longitude_max
        await set_state(app, crop_latitude_min=-45, crop_latitude_max=45)
        return from_slider, app.state.crop_latitude

    from_slider, lat = with_views(scenario)
    assert from_slider == (-100, 20)
    assert lat == [-45, 45]


def test_center_longitude_moves_the_longitude_range(with_views):
    """The longitude slider spans 180 degrees on each side of the center."""

    async def scenario(app, views):
        await set_state(app, spherical_center_lon=90)
        return app.state.longitude_origin, app.source.longitude_origin

    origin, source_origin = with_views(scenario)
    assert origin == -90  # left edge = center - 180
    assert source_origin == -90


def test_center_latitude_only_used_by_spherical_projection(with_views):
    async def scenario(app, views):
        cam = app.view_manager._camera
        await set_state(app, projection=["Robinson"], spherical_center_lat=45)
        flat = tuple(cam.GetPosition()), tuple(cam.GetViewUp())
        await set_state(app, projection=["Spherical"])
        globe = tuple(cam.GetPosition())
        return flat, globe

    (flat_position, flat_up), globe_position = with_views(scenario)
    # Map projections stay centered on the equator, seen from the front
    assert flat_position[:2] == pytest.approx((0, 0))
    assert flat_up == pytest.approx((0, 1, 0))
    # The globe is rotated so that 45N faces the viewer
    x, y, z = globe_position
    assert y / (x * x + y * y + z * z) ** 0.5 == pytest.approx(2**-0.5)
