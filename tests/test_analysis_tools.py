
"""Tests for NOAA temperature analysis functions."""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.analysis_tools import (
    subset_dataset,
    validate_months,
    spatial_monthly_mean,
    annual_area_mean,
    period_difference_map,
)


def demo_data():
    """Create a small sample dataset for testing."""
    times = pd.date_range(
        "2006-01-01", periods=3, freq="MS"
    )

    values = np.array([
        [[0., 10.], [0., 10.]],
        [[20., 30.], [20., 30.]],
        [[40., 50.], [40., 50.]],
    ])

    return xr.Dataset(
        {
            "tavg": (
                ("time", "lat", "lon"),
                values,
                {"units": "degree_Celsius"},
            )
        },
        coords={
            "time": times,
            "lat": [40., 39.],
            "lon": [-87., -86.],
        },
    )


def test_normal_subset_and_valid_months():
    """Test normal subsetting and monthly coverage."""
    subset = subset_dataset(
        demo_data(),
        start="2006-01-01",
        end="2006-03-31",
    )

    assert subset.sizes == {
        "time": 3,
        "lat": 2,
        "lon": 2,
    }

    report = validate_months(
        subset, "2006-01", "2006-03"
    )

    assert report["expected"] == 3
    assert report["actual"] == 3


def test_invalid_date_order_raises():
    """Test that invalid date order raises an error."""
    with pytest.raises(ValueError, match="start"):
        subset_dataset(
            demo_data(),
            start="2006-03-01",
            end="2006-01-01",
        )


def test_missing_month_raises():
    """Test detection of a missing month."""
    missing_feb = demo_data().isel(time=[0, 2])

    with pytest.raises(
        ValueError, match="Invalid monthly coverage"
    ):
        validate_months(
            missing_feb, "2006-01", "2006-03"
        )


def test_vectorized_spatial_and_annual_calculation():
    """Test vectorized monthly and annual averages."""
    ds = demo_data()

    monthly = spatial_monthly_mean(ds)

    np.testing.assert_allclose(
        monthly.values, [5., 25., 45.]
    )

    annual = annual_area_mean(ds)

    expected = (
        5 * 31 + 25 * 28 + 45 * 31
    ) / (31 + 28 + 31)

    np.testing.assert_allclose(
        annual.values, [expected]
    )


def test_vectorized_period_difference_map():
    """Test spatial temperature differences."""
    ds = demo_data()

    ds2 = xr.concat(
        [
            ds.isel(time=[0]).assign_coords(
                time=pd.to_datetime(["2006-01-01"])
            ),
            ds.isel(time=[1]).assign_coords(
                time=pd.to_datetime(["2007-01-01"])
            ),
        ],
        dim="time",
    )

    change = period_difference_map(
        ds2,
        earlier=(2006, 2006),
        later=(2007, 2007),
    )

    np.testing.assert_allclose(
        change.values,
        np.full((2, 2), 20.),
    )
