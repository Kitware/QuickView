"""docs/guides/simulation_data.md#chunking -- the ``quickview-chunk`` command."""

import shutil
import subprocess
import sys

import netCDF4
import numpy as np
import pytest
from helpers import N_COL

from e3sm_quickview.cli import chunk


@pytest.fixture
def source(simulation, tmp_path):
    path = tmp_path / "monthly.nc"
    shutil.copy(simulation, path)
    return path


def test_output_is_written_next_to_the_input(source):
    chunk.convert(source)
    assert (source.parent / "monthly.chunked.nc").exists()


def test_output_name_can_be_given(source, tmp_path):
    out = tmp_path / "custom.nc"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "e3sm_quickview.cli.chunk",
            "--input",
            str(source),
            "--output",
            str(out),
        ],
        check=True,
        capture_output=True,
        timeout=120,
    )
    assert out.exists()


def test_existing_output_is_overwritten(source):
    out = source.parent / "monthly.chunked.nc"
    out.write_text("stale")
    chunk.convert(source)
    with netCDF4.Dataset(out) as ds:
        assert "T" in ds.variables


def test_ncol_variables_are_rechunked_slice_by_slice(source):
    chunk.convert(source)
    with netCDF4.Dataset(source.parent / "monthly.chunked.nc") as ds:
        t = ds["T"]
        assert t.dimensions == ("time", "lev", "ncol")
        assert t.chunking() == [1, 1, min(chunk.NCOL_CHUNK, N_COL)]
        assert ds["PS"].chunking() == [1, min(chunk.NCOL_CHUNK, N_COL)]
        assert not t.filters().get("zlib")  # not compressed


def test_values_and_other_variables_are_copied(source):
    chunk.convert(source)
    with (
        netCDF4.Dataset(source) as src,
        netCDF4.Dataset(source.parent / "monthly.chunked.nc") as dst,
    ):
        assert set(src.variables) == set(dst.variables)
        for name in ("T", "PS", "lev", "time"):
            np.testing.assert_array_equal(src[name][:], dst[name][:])
        assert dst["lev"].units == "hPa"
        assert dst["lev"].chunking() == "contiguous"
