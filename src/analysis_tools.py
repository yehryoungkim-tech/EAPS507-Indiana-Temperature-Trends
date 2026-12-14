
"""Reusable functions for NOAA monthly temperature analysis."""

import numpy as np
import pandas as pd
import xarray as xr


def subset_dataset(
    ds,
    start="2006-01-01",
    end="2025-12-31",
    lat_bounds=(37.5, 42.0),
    lon_bounds=(-88.3, -84.6),
):
    """Select the study period and Indiana-area bounding box."""
    for coord in ("time", "lat", "lon"):
        if coord not in ds.coords:
            raise ValueError(f"Missing coordinate: {coord}")

    if pd.Timestamp(start) > pd.Timestamp(end):
        raise ValueError("Study start must not be after study end")

    if lat_bounds[0] >= lat_bounds[1] or lon_bounds[0] >= lon_bounds[1]:
        raise ValueError("Latitude and longitude bounds must be ascending")

    result = ds.sortby("time").sortby("lat").sortby("lon").sel(
        time=slice(start, end),
        lat=slice(*lat_bounds),
        lon=slice(*lon_bounds),
    )

    if any(result.sizes[c] == 0 for c in ("time", "lat", "lon")):
        raise ValueError("Subset is empty; check bounds")

    return result


def validate_months(ds, start="2006-01", end="2025-12"):
    """Validate that every expected month appears exactly once."""
    expected = pd.period_range(start, end, freq="M")
    actual = pd.to_datetime(ds.time.values).to_period("M")

    missing = expected.difference(actual)
    unexpected = actual.difference(expected)
    duplicates = actual[actual.duplicated()].unique()

    report = {
        "expected": len(expected),
        "actual": len(actual),
        "missing": [str(x) for x in missing],
        "unexpected": [str(x) for x in unexpected],
        "duplicates": [str(x) for x in duplicates],
    }

    if (
        report["missing"]
        or report["unexpected"]
        or report["duplicates"]
        or len(actual) != len(expected)
    ):
        raise ValueError(f"Invalid monthly coverage: {report}")

    return report


def spatial_monthly_mean(ds, variable="tavg"):
    """Calculate latitude-area-weighted monthly mean temperature."""
    if variable not in ds:
        raise ValueError(f"Missing variable: {variable}")

    weights = np.cos(np.deg2rad(ds.lat))

    result = ds[variable].weighted(weights).mean(
        dim=("lat", "lon")
    )

    result.name = "monthly_area_mean_temperature"
    result.attrs["units"] = ds[variable].attrs.get(
        "units", "unknown"
    )

    return result


def annual_area_mean(ds, variable="tavg"):
    """Calculate annual mean temperature using days per month."""
    monthly = spatial_monthly_mean(ds, variable)
    days = monthly.time.dt.days_in_month.astype(float)

    weighted_sum = (monthly * days).resample(
        time="YS"
    ).sum(min_count=1)

    valid_days = days.where(
        monthly.notnull()
    ).resample(time="YS").sum()

    result = (
        weighted_sum / valid_days
    ).rename("annual_area_mean_temperature")

    result.attrs["units"] = monthly.attrs["units"]
    return result


def seasonal_area_means(
    ds, first_year, last_year, variable="tavg"
):
    """Calculate day-weighted seasonal means for a period."""
    selected = ds.sel(
        time=slice(
            f"{first_year}-01-01",
            f"{last_year}-12-31"
        )
    )

    if selected.sizes["time"] == 0:
        raise ValueError("No months found for the requested period")

    monthly = spatial_monthly_mean(selected, variable)

    result = {}

    for season in ("DJF", "MAM", "JJA", "SON"):
        months = monthly.where(
            monthly.time.dt.season == season,
            drop=True,
        )

        if months.sizes["time"] == 0:
            raise ValueError(f"No data for {season}")

        days = months.time.dt.days_in_month.astype(float)

        weighted = (
            (months * days).sum(skipna=True)
            / days.where(months.notnull()).sum()
        )

        result[season] = float(weighted.values)

    return result


def period_mean_map(
    ds, first_year, last_year, variable="tavg"
):
    """Calculate the mean temperature map for a period."""
    selected = ds.sel(
        time=slice(
            f"{first_year}-01-01",
            f"{last_year}-12-31"
        )
    )

    if selected.sizes["time"] == 0:
        raise ValueError("No months found for the requested period")

    days = selected.time.dt.days_in_month.astype(float)

    result = selected[variable].weighted(days).mean(
        dim="time"
    )

    result.attrs["units"] = ds[variable].attrs.get(
        "units", "unknown"
    )

    return result


def period_difference_map(
    ds,
    earlier=(2006, 2015),
    later=(2016, 2025),
    variable="tavg",
):
    """Calculate temperature change between two periods."""
    early = period_mean_map(
        ds, earlier[0], earlier[1], variable
    )

    late = period_mean_map(
        ds, later[0], later[1], variable
    )

    result = (late - early).rename("temperature_change")

    result.attrs["units"] = ds[variable].attrs.get(
        "units", "unknown"
    )

    return result
