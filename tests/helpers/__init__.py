"""Helpers shared by the server-side tests (fixtures live in conftest.py).

Synthetic data: an EAM-like simulation file and an ELM-like land file on the
ne30pg2 grid of the connectivity file shipped with the package.

Async helpers drive a running ``EAMApp`` the way the UI does.
"""

import asyncio
import time
from pathlib import Path

import netCDF4
import numpy as np

import e3sm_quickview

CONNECTIVITY = Path(e3sm_quickview.__file__).parent / "data" / "connectivity.nc"

with netCDF4.Dataset(CONNECTIVITY) as _conn:
    N_COL = len(_conn.dimensions["ncol"])
    CELL_LAT = np.array(_conn["cell_center_lat"][:])
    CELL_LON = np.array(_conn["cell_center_lon"][:])

# Layout of the synthetic simulation file -----------------------------------
TIMES = [0.0, 1.0, 2.0]
LEVS = [100.0, 300.0, 500.0, 900.0]
N_ILEV = 5
N_FILL = 100  # columns of PS set to the fill value
FILL_VALUE = -999.0


def t_value(time_idx, lev_idx):
    """Uniform value of T in a slice, so slice changes show in the averages."""
    return 200.0 + 10.0 * lev_idx + time_idx


def write_simulation(path):
    """Write an EAM-like file with variables of four different shapes.

    - ``lat``, ``lon(ncol)``: cell centers, reported by the cursor probe
    - ``area(ncol)``: non-uniform, used as weights for the averages
    - ``LANDFRAC(ncol)``: a ramp, so weighted and plain averages differ
    - ``PS(time, ncol)``: with ``_FillValue`` in the first N_FILL columns
    - ``T``, ``U(time, lev, ncol)``: ``lev`` has units and coordinate values
    - ``OMEGA(time, ilev, ncol)``: ``ilev`` has no units
    """
    area = np.linspace(1.0, 3.0, N_COL)
    ramp = np.linspace(0.0, 1.0, N_COL)
    with netCDF4.Dataset(path, "w") as ds:
        ds.createDimension("time", None)
        ds.createDimension("lev", len(LEVS))
        ds.createDimension("ilev", N_ILEV)
        ds.createDimension("ncol", N_COL)

        var = ds.createVariable("time", "f8", ("time",))
        var.units = "days since 2000-01-01 00:00:00"
        var[:] = TIMES
        var = ds.createVariable("lev", "f8", ("lev",))
        var.units = "hPa"
        var[:] = LEVS
        ds.createVariable("ilev", "f8", ("ilev",))[:] = np.arange(N_ILEV)

        ds.createVariable("lat", "f8", ("ncol",))[:] = CELL_LAT
        ds.createVariable("lon", "f8", ("ncol",))[:] = CELL_LON
        ds.createVariable("area", "f8", ("ncol",))[:] = area
        ds.createVariable("LANDFRAC", "f4", ("ncol",))[:] = ramp

        var = ds.createVariable("PS", "f4", ("time", "ncol"), fill_value=FILL_VALUE)
        values = np.full((len(TIMES), N_COL), 1000.0, dtype="f4")
        values[:, :N_FILL] = FILL_VALUE
        var[:] = values

        t = np.array(
            [[t_value(i, k) for k in range(len(LEVS))] for i in range(len(TIMES))]
        )
        ds.createVariable("T", "f4", ("time", "lev", "ncol"))[:] = np.repeat(
            t[:, :, None], N_COL, axis=2
        )
        ds.createVariable("U", "f4", ("time", "lev", "ncol"))[:] = np.zeros(
            (len(TIMES), len(LEVS), N_COL)
        )
        ds.createVariable("OMEGA", "f4", ("time", "ilev", "ncol"))[:] = np.ones(
            (len(TIMES), N_ILEV, N_COL)
        )


def write_land(path):
    """Write an ELM-like file whose horizontal dimension is ``lndgrid``."""
    with netCDF4.Dataset(path, "w") as ds:
        ds.createDimension("levgrnd", 3)
        ds.createDimension("lndgrid", N_COL)
        ds.createVariable("levgrnd", "f8", ("levgrnd",))[:] = [0.1, 0.5, 1.0]
        ds.createVariable("TSOI", "f4", ("levgrnd", "lndgrid"))[:] = np.ones((3, N_COL))
        ds.createVariable("FSH", "f4", ("lndgrid",))[:] = np.full(N_COL, 7.0)


def minimal_state(root, variables=("T",)):
    """Smallest state file content accepted by the importer."""
    return {
        "origin": {"user": "test", "created": "now", "comment": ""},
        "files": {
            "simulation": str(root / "simulation.nc"),
            "connectivity": str(root / "connectivity_ne30pg2.nc"),
        },
        "variables-selection": list(variables),
        "layout": {
            "aspect-ratio": 0.5,
            "grouped": True,
            "active": "auto_layout",
            "tools": [],
            "help": False,
        },
        "data-selection": {
            "crop_longitude": [-180, 180],
            "crop_latitude": [-90, 90],
            "projection": ["Mollweide"],
            "animation_track": "lev",
            "lev_idx": 2,
            "time_idx": 1,
        },
        "views": [],
    }


async def settle(app, views=()):
    """Let pending state changes, colormap updates and renders go through."""
    for view in views:
        await view.colormap.completion()
    await app.server.network_completion
    await asyncio.sleep(0.2)


async def set_state(app, **changes):
    """Change state the way the browser does: flushed, then settled.

    Server-side assignments outside ``with app.state:`` stay pending until the
    next flush, which is not what happens when a user acts in the UI.
    """
    with app.state:
        app.state.update(changes)
    await settle(app)


async def wait_until(predicate, timeout=60, message="condition"):
    end = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() > end:
            raise TimeoutError(f"Timed out waiting for {message}")
        await asyncio.sleep(0.1)


async def open_files(app, simulation, connectivity):
    """What the Load files button does, awaited."""
    app.file_browser.set_data_simulation(str(simulation))
    app.file_browser.set_data_connectivity(str(connectivity))
    await app.data_loading_open(str(simulation), str(connectivity))
    await settle(app)


async def load_variables(app, names):
    """Check the variables in the selection panel, then click Load."""
    await set_state(app, variables_selected=list(names))
    await app._data_load_variables()
    await settle(app)
    return {name: view_of(app, name) for name in names}


def view_of(app, name):
    var_type = app.source.variables[name].dimensions
    return app.view_manager.get_view(name, var_type)


def find_widget(app, cls):
    """First widget of type ``cls`` in the application UI tree."""
    stack = [app.ui.root]
    while stack:
        widget = stack.pop(0)
        if isinstance(widget, cls):
            return widget
        stack.extend(getattr(widget, "children", []) or [])
    raise LookupError(cls.__name__)
