"""Reusable analysis utilities for monthly gridded NOAA temperature data.

The initial subset is a rectangle. For statewide estimates, obtain the Indiana
Census boundary and mask cells outside the polygon before any spatial averaging.
"""

import numpy as np
import pandas as pd
import xarray as xr


def subset_dataset(ds, start="2006-01-01", end="2025-12-31",
                   lat_bounds=(37.5, 42.0), lon_bounds=(-88.3, -84.6)):
    """Select the study dates and a latitude/longitude rectangle.

    Parameters
    ----------
    ds : xarray.Dataset
        Raw dataset containing time, lat and lon coordinates.
    start, end : str
        Inclusive study-date boundaries (YYYY-MM-DD).
    lat_bounds, lon_bounds : tuple(float, float)
        Coordinates in ascending order (south, north) and (west, east).

    Returns
    -------
    xarray.Dataset
        Subset with coordinates sorted in ascending order.
    """
    for coord in ("time", "lat", "lon"):
        if coord not in ds.coords:
            raise ValueError(f"Missing coordinate: {coord}")
    if pd.Timestamp(start) > pd.Timestamp(end):
        raise ValueError("Study start must not be after study end")
    if lat_bounds[0] >= lat_bounds[1] or lon_bounds[0] >= lon_bounds[1]:
        raise ValueError("Latitude and longitude bounds must be ascending")

    result = ds.sortby("time").sortby("lat").sortby("lon").sel(
        time=slice(start, end),
        lat=slice(lat_bounds[0], lat_bounds[1]),
        lon=slice(lon_bounds[0], lon_bounds[1]),
    )
    if any(result.sizes[coord] == 0 for coord in ("time", "lat", "lon")):
        raise ValueError("Subset is empty; check date or spatial bounds")
    return result


def validate_months(ds, start="2006-01", end="2025-12"):
    """Check that a dataset has each expected calendar month exactly once.

    Returns a report dictionary; raises ValueError for invalid coverage.
    """
    expected = pd.period_range(start, end, freq="M")
    actual = pd.to_datetime(ds["time"].values).to_period("M")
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
    if report["missing"] or report["unexpected"] or report["duplicates"] or len(actual) != len(expected):
        raise ValueError(f"Invalid monthly coverage: {report}")
    return report


def spatial_monthly_mean(ds, variable="tavg"):
    """Return a latitude-area-weighted monthly mean of available grid cells.

    The function respects pre-existing NaN cells from a state-boundary mask.
    """
    if variable not in ds:
        raise ValueError(f"Missing variable: {variable}")
    weights = np.cos(np.deg2rad(ds["lat"]))
    result = ds[variable].weighted(weights).mean(dim=("lat", "lon"))
    result.name = "monthly_area_mean_temperature"
    result.attrs["units"] = ds[variable].attrs.get("units", "unknown")
    return result


def annual_area_mean(ds, variable="tavg"):
    """Calculate annual mean temperature with latitude and month-length weights.

    Returns one value per calendar year, indexed by January 1 of that year.
    """
    monthly = spatial_monthly_mean(ds, variable)
    days = monthly.time.dt.days_in_month.astype(float)
    weighted_sum = (monthly * days).resample(time="YS").sum(min_count=1)
    valid_days = days.where(monthly.notnull()).resample(time="YS").sum()
    result = (weighted_sum / valid_days).rename("annual_area_mean_temperature")
    result.attrs["units"] = monthly.attrs["units"]
    return result


def seasonal_area_means(ds, first_year, last_year, variable="tavg"):
    """Return four day-weighted seasonal means for the given calendar years.

    DJF groups Dec, Jan and Feb months within the selected calendar-year range;
    this summarizes seasons across years, not individual winter-year trends.
    """
    selected = ds.sel(time=slice(f"{first_year}-01-01", f"{last_year}-12-31"))
    if selected.sizes["time"] == 0:
        raise ValueError("No months found for the requested period")
    monthly = spatial_monthly_mean(selected, variable)
    result = {}
    for season in ("DJF", "MAM", "JJA", "SON"):
        months = monthly.where(monthly.time.dt.season == season, drop=True)
        if months.sizes["time"] == 0:
            raise ValueError(f"No data for {season}")
        days = months.time.dt.days_in_month.astype(float)
        weighted = (months * days).sum(skipna=True) / days.where(months.notnull()).sum()
        result[season] = float(weighted.values)
    return result


def period_mean_map(ds, first_year, last_year, variable="tavg"):
    """Calculate day-weighted mean temperature at each grid cell in a period."""
    selected = ds.sel(time=slice(f"{first_year}-01-01", f"{last_year}-12-31"))
    if selected.sizes["time"] == 0:
        raise ValueError("No months found for the requested period")
    days = selected.time.dt.days_in_month.astype(float)
    result = selected[variable].weighted(days).mean(dim="time")
    result.attrs["units"] = ds[variable].attrs.get("units", "unknown")
    return result


def period_difference_map(ds, earlier=(2006, 2015), later=(2016, 2025), variable="tavg"):
    """Map the later-minus-earlier temperature difference (same spatial grid)."""
    early = period_mean_map(ds, earlier[0], earlier[1], variable)
    late = period_mean_map(ds, later[0], later[1], variable)
    result = (late - early).rename("temperature_change")
    result.attrs["units"] = ds[variable].attrs.get("units", "unknown")
    return result

# -- Official state boundary and reproducible grid-center mask --

from io import BytesIO
from pathlib import Path
import zipfile

import shapefile  # pip install pyshp
from shapely import contains_xy
from shapely.geometry import shape


def load_indiana_geometry(census_zip):
    """Read Indiana's polygon from the 2024 Census 1:500,000 states ZIP.

    Parameters
    ----------
    census_zip : str or pathlib.Path
        Original cb_2024_us_state_500k.zip from census.gov.

    Returns
    -------
    shapely.geometry.base.BaseGeometry
        Indiana boundary geometry in geographic longitude/latitude coordinates.

    Notes
    -----
    The Census cartographic boundary is simplified for thematic mapping.
    The file is loaded locally; no network call occurs inside the notebook.
    """
    census_zip = Path(census_zip)
    if not census_zip.is_file():
        raise FileNotFoundError(
            f"Census state boundary ZIP was not found: {census_zip}\n"
            "Download cb_2024_us_state_500k.zip from the Census Bureau "
            "and place it inside data/ without extracting it."
        )

    
    with zipfile.ZipFile(census_zip) as archive:
        # Find the actual shapefile and ignore macOS metadata
        shape_names = [
            n for n in archive.namelist()
            if n.lower().endswith(".shp")
            and "__MACOSX" not in n.upper()
            and not Path(n).name.startswith("._")
        ]

        if len(shape_names) != 1:
            raise ValueError(
                f"Expected one valid .shp file, found: {shape_names}"
            )

        shp_name = shape_names[0]

        base = shp_name[:-4]
        # The .dbf encodes names/identifiers; the .shx is the shape index.
        def file_bytes(ext):
            target = next((n for n in archive.namelist()
                           if n.lower() == (base + ext).lower()), None)
            if target is None:
                raise ValueError(f'Missing {ext} component in Census ZIP')
            return BytesIO(archive.read(target))

        reader = shapefile.Reader(
            shp=file_bytes('.shp'), shx=file_bytes('.shx'), dbf=file_bytes('.dbf')
        )
        try:
            for record in reader.iterShapeRecords():
                attrs = record.record.as_dict()
                if attrs.get('NAME') == 'Indiana' or attrs.get('STATEFP') == '18':
                    geometry = shape(record.shape.__geo_interface__)
                    if geometry.is_empty:
                        raise ValueError('Indiana boundary polygon is empty')
                    if not geometry.is_valid:
                        raise ValueError('Indiana boundary polygon is invalid')
                    return geometry
        finally:
            reader.close()

    raise ValueError('Indiana (STATEFP=18) was not found in Census boundary file')


def polygon_center_mask(ds, boundary):
    """Return a 2-D boolean mask for cells whose centers are inside a polygon.

    The rule is *grid-cell center inside Indiana*, not fractional area overlap.
    This is an approximation for finite-resolution climate grids.
    """
    if 'lat' not in ds.coords or 'lon' not in ds.coords:
        raise ValueError('Dataset must have lat and lon coordinates')
    lon_grid, lat_grid = np.meshgrid(ds.lon.values, ds.lat.values)
    inside = contains_xy(boundary, lon_grid, lat_grid)
    result = xr.DataArray(
        inside.astype(bool), dims=('lat', 'lon'),
        coords={'lat': ds.lat, 'lon': ds.lon}, name='inside_indiana'
    )
    if not bool(result.any().item()):
        raise ValueError('Indiana mask selected no grid centers')
    return result


def state_masked_dataset(ds, inside_mask):
    """Mask all gridded variables outside Indiana, keeping original coordinates."""
    if set(inside_mask.dims) != {'lat', 'lon'}:
        raise ValueError('Mask must contain exactly lat and lon dimensions')
    return ds.where(inside_mask)


def draw_boundary(ax, geometry, color='black', linewidth=1.3):
    """Overlay a Polygon or MultiPolygon state outline on a lon-lat plot."""
    polygons = [geometry] if geometry.geom_type == 'Polygon' else list(geometry.geoms)
    for polygon in polygons:
        x, y = polygon.exterior.xy
        ax.plot(x, y, color=color, linewidth=linewidth, zorder=10)
        for interior in polygon.interiors:
            x, y = interior.xy
            ax.plot(x, y, color=color, linewidth=linewidth, zorder=10)

