"""
Annual wind and solar capacity factors and the modelled hydro inflow per
country for the candidate weather years of #17.

Capacity factors are computed with atlite on the Europe cutouts, using the
PyPSA-Eur default turbines and panel, with a uniform layout over each
country (onshore wind and solar) or its offshore shape (offshore wind). The
inflow repeats `build_hydro_profile` with the default config (EIA
normalisation, no capacity correction, `clip_min_inflow: 1.0`).

Writes results/weather-years/capacity_factors.csv and inflow.csv. Run by
jobs/weather_years.sh.
"""

import os
import sys

import atlite
import geopandas as gpd
import pandas as pd

REPO = "/workdir/bt713593/hydro-pumping-value"
PE = os.path.join(REPO, "pypsa-eur")
sys.path.insert(0, PE)
from scripts.build_hydro_profile import get_eia_annual_hydro_generation  # noqa: E402

YEARS = [int(y) for y in os.environ.get("YEARS", "2008 2009 2010 2012 2013 2019 2020 2021 2022 2023").split()]
CUTOUT = os.path.join(PE, "data/cutout/archive/v1.0/europe-{year}-sarah3-era5.nc")
# country and offshore shapes of the 34 PyPSA-Eur countries from an earlier
# Europe-wide run; the shared resources currently hold the Alps network
SHAPES = os.path.join(PE, "resources/chair-europe")
OUT = os.path.join(REPO, "results/weather-years")
os.makedirs(OUT, exist_ok=True)

onshore = gpd.read_file(os.path.join(SHAPES, "country_shapes.geojson")).set_index("name").geometry
offshore = gpd.read_file(os.path.join(SHAPES, "offshore_shapes.geojson")).set_index("name").geometry
onshore.index.name = offshore.index.name = "countries"
countries = list(onshore.index)

eia = get_eia_annual_hydro_generation(os.path.join(PE, "data/eia_hydro_annual_generation.csv"), countries)

cf, inflow = [], []
for year in YEARS:
    cutout = atlite.Cutout(CUTOUT.format(year=year))
    series = {
        "onwind": cutout.wind(turbine="Vestas_V112_3MW", shapes=onshore, per_unit=True, add_cutout_windspeed=True),
        "offwind": cutout.wind(
            turbine="NREL_ReferenceTurbine_2020ATB_5.5MW", shapes=offshore, per_unit=True, add_cutout_windspeed=True
        ),
        "solar": cutout.pv(panel="CSi", orientation={"slope": 35.0, "azimuth": 180.0}, shapes=onshore, per_unit=True),
    }
    for carrier, da in series.items():
        s = da.to_pandas().mean()
        cf.append(pd.DataFrame({"year": year, "carrier": carrier, "country": s.index, "cf": s.values}))

    ro = cutout.runoff(shapes=onshore, smooth=True, lower_threshold_quantile=True, normalize_using_yearly=eia)
    ro = ro.where(ro > 1.0, 0)  # clip_min_inflow
    total = ro.to_pandas().sum() / 1e6  # hourly MW -> TWh/a
    inflow.append(pd.DataFrame({"year": year, "country": total.index, "inflow_TWh": total.values,
                                "eia_TWh": eia.loc[year, total.index].values / 1e6}))
    print(f"{year} done", flush=True)

pd.concat(cf).to_csv(os.path.join(OUT, "capacity_factors.csv"), index=False)
pd.concat(inflow).to_csv(os.path.join(OUT, "inflow.csv"), index=False)
