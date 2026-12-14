# Data sources and downloads

The input files are kept local and omitted from GitHub due to their size.

## NOAA nClimGrid Monthly

- Source: NOAA NCEI nClimGrid-Monthly, `tavg`, monthly average temperature.
- In NetCDF Subset Service request 2006-01-01 to 2025-12-31, Indiana area lat 37.5 to 42.0, lon -88.3 to -84.6.
- File path expected: `data/indiana_tavg_2006_2025.nc`.
- The source service may return Jan 2026 as an extra time record; the notebook selects Jan 2006 to Dec 2025 explicitly.
- Source URL: https://www.ncei.noaa.gov/thredds/ncss/grid/data-in-development/nclimgrid/nclimgrid_tavg.nc/dataset.html

## Indiana state outline

- Source: U.S. Census Bureau, **2024 Cartographic Boundary Files**, States, 1:500,000, shapefile.
- Direct ZIP: https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_500k.zip
- Source page: https://www.census.gov/geographies/mapping-files/2024/geo/carto-boundary-file.html
- Download the ZIP and place it (unextracted) at `data/cb_2024_us_state_500k.zip`.
- The shapefile contains all states; the analysis extracts `NAME=Indiana` / `STATEFP=18`.
- Boundary approach: include only climate grid cells whose **centers** are inside the polygon.

Rerun notebook from the top. Keep both input datasets local, or link to their official download pages.
