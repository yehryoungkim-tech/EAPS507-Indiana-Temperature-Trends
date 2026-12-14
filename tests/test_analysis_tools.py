"""Tests for the EAPS 507 analysis utilities (run: python -m pytest -q)."""
import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.analysis_tools import (
    subset_dataset, validate_months, spatial_monthly_mean,
    annual_area_mean, period_difference_map, polygon_center_mask, state_masked_dataset, load_indiana_geometry,
)


def demo_data():
    times = pd.date_range("2006-01-01", periods=3, freq="MS")
    # Dimensions: 3 months, 2 latitudes, 2 longitudes.
    vals = np.array([[[0., 10.], [0., 10.]],
                     [[20., 30.], [20., 30.]],
                     [[40., 50.], [40., 50.]]])
    return xr.Dataset(
        {"tavg": (("time", "lat", "lon"), vals, {"units": "degree_Celsius"})},
        coords={"time": times, "lat": [40., 39.], "lon": [-87., -86.]},
    )


def test_normal_subset_and_valid_months():
    subset = subset_dataset(demo_data(), start="2006-01-01", end="2006-03-31")
    assert subset.sizes == {"time": 3, "lat": 2, "lon": 2}
    report = validate_months(subset, "2006-01", "2006-03")
    assert report["expected"] == report["actual"] == 3


def test_invalid_date_order_raises():
    with pytest.raises(ValueError, match="start"):
        subset_dataset(demo_data(), start="2006-03-01", end="2006-01-01")


def test_missing_month_raises():
    missing_feb = demo_data().isel(time=[0, 2])
    with pytest.raises(ValueError, match="Invalid monthly coverage"):
        validate_months(missing_feb, "2006-01", "2006-03")


def test_vectorized_spatial_and_annual_calculation():
    ds = demo_data()
    monthly = spatial_monthly_mean(ds)
    np.testing.assert_allclose(monthly.values, [5., 25., 45.])
    annual = annual_area_mean(ds)
    # Jan 31 d, Feb 28 d, Mar 31 d (three months only, for this test).
    expected = (5 * 31 + 25 * 28 + 45 * 31) / (31 + 28 + 31)
    np.testing.assert_allclose(annual.values, [expected])


def test_vectorized_period_difference_map():
    ds = demo_data()
    # Temporarily treat Jan 2006 and Feb-Mar 2006 as two non-overlapping
    # selections using the same year range? Here use two distinct years instead.
    ds2 = xr.concat([ds.isel(time=[0]).assign_coords(time=pd.to_datetime(["2006-01-01"])),
                     ds.isel(time=[1]).assign_coords(time=pd.to_datetime(["2007-01-01"]))], dim="time")
    change = period_difference_map(ds2, earlier=(2006, 2006), later=(2007, 2007))
    np.testing.assert_allclose(change.values, np.full((2, 2), 20.))

# State-mask tests: independent of the actual downloaded NOAA and Census files.

def test_polygon_mask_excludes_neighbor_cells():
    from shapely.geometry import box
    ds = demo_data()
    boundary = box(-87.2, 38.5, -86.8, 40.5)
    mask = polygon_center_mask(ds, boundary)
    assert mask.sizes == {'lat': 2, 'lon': 2}
    np.testing.assert_array_equal(mask.values, [[True, False], [True, False]])

    clipped = state_masked_dataset(ds, mask)
    assert bool(clipped.tavg.sel(lon=-86.).isnull().all().item())
    np.testing.assert_allclose(spatial_monthly_mean(clipped), [0., 20., 40.])


def test_empty_mask_raises():
    from shapely.geometry import box
    with pytest.raises(ValueError, match='no grid centers'):
        polygon_center_mask(demo_data(), box(-90, 42, -89, 43))


def test_missing_boundary_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match='Census state boundary ZIP'):
        load_indiana_geometry(tmp_path / 'missing.zip')


def test_read_indiana_polygon_from_shapefile_zip(tmp_path):
    # Small synthetic shapefile tests the reader; it is NOT the actual Indiana shape.
    from shapely.geometry import box
    import shapefile
    from zipfile import ZipFile
    from pathlib import Path

    base = tmp_path / 'states'
    with shapefile.Writer(str(base), shapeType=shapefile.POLYGON) as writer:
        writer.field('NAME', 'C', size=60)
        writer.field('STATEFP', 'C', size=2)
        writer.poly([[(-88., 38.), (-84., 38.), (-84., 42.), (-88., 42.), (-88., 38.)]])
        writer.record('Indiana', '18')

    zip_path = tmp_path / 'states.zip'
    with ZipFile(zip_path, 'w') as archive:
        for suffix in ('.shp', '.shx', '.dbf'):
            archive.write(str(base) + suffix, arcname='states' + suffix)
    geom = load_indiana_geometry(zip_path)
    assert geom.geom_type == 'Polygon'
    assert geom.area > 0

