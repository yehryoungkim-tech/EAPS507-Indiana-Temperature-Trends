# EAPS507-Indiana-Temperature-Trends

Analysis of temperature trends in Indiana from 2006 to 2025 using Python and xarray.

## Project Overview

This project investigates how average air temperature in Indiana changed between 2006 and 2025, including differences by season and across the state. It uses monthly NOAA climate data, the official U.S. Census Bureau state boundary, and reproducible Python analysis.

**Research question:** How did mean air temperature in Indiana change from 2006 to 2025, and how did that change vary by season?

## Data Sources

1. **NOAA nClimGrid-Monthly:** Monthly average air temperature (`tavg`), in degrees Celsius, for January 2006–December 2025.
2. **U.S. Census Bureau (2024):** Cartographic Boundary File for U.S. states (1:500,000), used to select climate grid cells whose centers fall inside Indiana.

The large source datasets are **not stored in this GitHub repository**. See **[data/README.md](data/README.md)** for official download links, geographic and time selections, and the required file locations.

## Methods

- Load the NOAA NetCDF dataset with `xarray` and select the 2006–2025 study period.
- Subset the temperature grid to an Indiana-area bounding box, then use the Census state boundary to mask out grid-cell centers outside Indiana.
- Validate monthly coverage, coordinates, units, missing values, and data ranges.
- Calculate statewide monthly and annual means using latitude-based area weights; account for the number of days in each month when calculating annual means.
- Compare seasonal mean temperatures between 2006–2015 and 2016–2025.
- Map spatial differences between the two 10-year periods and calculate a descriptive linear trend.

## Main Results

- **Annual temperature trend (2006–2025):** approximately **+0.392°C per decade**.
- **Mean temperature difference:** approximately **+0.63°C** in 2016–2025 compared with 2006–2015.
- **Seasonal changes (later minus earlier period):** winter **+1.456°C**, spring **+0.000°C**, summer **+0.239°C**, and fall **+0.867°C**.
- Temperature change was not spatially uniform across Indiana.

These values are descriptive results for the selected 20-year period. No statistical significance test was performed. The analysis uses gridded climate estimates and a grid-cell-center approximation of the state boundary. See Section 7 of the notebook for interpretation and limitations.

## Project Structure

```text
EAPS507-Indiana-Temperature-Trends/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   └── README.md
├── notebooks/
│   └── final_analysis.ipynb
├── src/
│   ├── __init__.py
│   └── analysis_tools.py
├── tests/
│   └── test_analysis_tools.py
└── figures/
    ├── figure0_indiana_mask_check.png
    ├── figure1_annual_temperature.png
    ├── figure2_seasonal_comparison.png
    └── figure3_spatial_change.png
```

The two downloaded input files should be placed locally in `data/`:

- `indiana_tavg_2006_2025.nc`
- `cb_2024_us_state_500k.zip` (keep this ZIP unextracted)

## Setup and Reproduction

The project was developed using **Python 3.13** and Jupyter Notebook in Visual Studio Code. Run the commands below from the project root directory.

1. Clone or download the repository and open its folder in VS Code.
2. Create and activate a virtual environment (macOS):

   ```bash
   python3.13 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Follow **[data/README.md](data/README.md)** to download the NOAA NetCDF data and Census boundary ZIP into the `data/` directory.
5. Open **`notebooks/final_analysis.ipynb`** in VS Code, select the project's `.venv` Python kernel, and choose **Restart → Run All** (or run every cell from the beginning).
6. Review the outputs in the notebook and the generated PNG files in `figures/`.

The notebook imports functions from `src/analysis_tools.py`. Keep the repository folder structure unchanged. The notebook is set up to run with the working directory at either the project root or `notebooks/`.

## Tests

Reusable data-processing and boundary-mask functions are implemented in `src/analysis_tools.py`. The tests include normal cases, expected errors, and vectorized array calculations.

From the project root, run:

```bash
python -m pytest -q
```

## Figures

- **Figure 0:** Indiana boundary and selected grid cells (quality-assurance check).
- **Figure 1:** Annual mean air temperature and descriptive linear trend, 2006–2025.
- **Figure 2:** Seasonal mean temperatures for 2006–2015 and 2016–2025.
- **Figure 3:** Spatial temperature change between the two periods within Indiana.

## Reproducibility Notes

- The original NetCDF and Census ZIP files are kept locally and excluded from Git because of file size; their sources and download steps are documented in `data/README.md`.
- `requirements.txt` records the Python dependencies.
- The project separates reusable functions, automated tests, figures, and the final analysis notebook.
- For a discussion of uncertainty, limitations, and possible next steps, see **Section 7** of `notebooks/final_analysis.ipynb`.
