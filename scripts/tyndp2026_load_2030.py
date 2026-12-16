"""
Annual electricity demand 2030 per model country from TYNDP 2026 National Trends (#33).

Downloads the TYNDP 2026 demand profiles and methodology tables into
`data/tyndp-2026/`, checks size and MD5, and writes

- `results/load-2030/annual_totals.csv`: `country`, `demand_TWh`, the input of
  `load: annual_totals_per_country` (grojo01/pypsa-eur#21);
- `results/load-2030/tyndp2026_nodes.csv`: annual sums per TYNDP node and
  demand type, loss share and country.

demand = (market + prosumer + fixed EV) x (1 + loss share of T39), mean of the
2030 weather scenarios with the weights of T35. Behind-the-meter fixed load is
reported per node but not included.

Run from the repo root:
    pixi run --manifest-path pypsa-eur/pixi.toml python scripts/tyndp2026_load_2030.py
"""

import base64
import hashlib
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "tyndp-2026"
RESULTS = ROOT / "results" / "load-2030"
YEAR = 2030

MIRROR = "https://storage.googleapis.com/open-tyndp-data-store/2026/2026-11-11"
# file: (url, size in bytes, MD5 in base64 as given by the mirror)
SOURCES = {
    "Demand.zip": (
        "https://2026-data.entsos-tyndp-scenarios.eu/input/model-input/national-trends/Demand.zip",
        438_211_370,
        "jTX6XeYYh+xBt8JPTSPxAA==",
    ),
    "TYNDP_2026_Scenario_Methodology_DataTables.xlsx": (
        f"{MIRROR}/additional/TYNDP_2026_Scenario_Methodology_DataTables.xlsx",
        5_585_024,
        "bsNBNQrPvI88A85JSE8x8A==",
    ),
    "TYNDP_2026_Scenario_Report_Data_Figures.xlsx": (
        f"{MIRROR}/additional/TYNDP_2026_Scenario_Report_Data_Figures.xlsx",
        1_285_031,
        "7pSlMQpi2snLukoj7Vd4nw==",
    ),
}

# demand type: file in Demand.zip, included in the total
DEMAND_TYPES = {
    "market": ("ELECTRICITY_MARKET", True),
    "prosumer": ("ELECTRICITY_PROSUMER", True),
    "ev_market": ("EV_FIXED_LOAD_PROFILES_ELECTRICITY_MARKET", True),
    "ev_prosumer": ("EV_FIXED_LOAD_PROFILES_ELECTRICITY_PROSUMER", True),
    "btm": ("ELECTRICITY_PROSUMER_BEHIND_THE_METER_FIXED_LOAD", False),
}

EU27 = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()


def md5_b64(path: Path) -> str:
    md5 = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            md5.update(chunk)
    return base64.b64encode(md5.digest()).decode()


def retrieve(name: str) -> Path:
    url, size, md5 = SOURCES[name]
    path = DATA / name
    if not path.exists():
        print(f"Downloading {url}")
        DATA.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, path)
    if path.stat().st_size != size or md5_b64(path) != md5:
        raise ValueError(f"{path} does not match size {size} and MD5 {md5}; delete it and rerun.")
    return path


def table(path: Path, sheet: str) -> list[list[str]]:
    """Rows of a methodology table as stripped strings, empty cells dropped."""
    rows = pd.read_excel(path, sheet_name=sheet, header=None, dtype=str).fillna("")
    rows = [[c.strip() for c in row if c.strip()] for row in rows.values.tolist()]
    return [r for r in rows if r]


def weather_weights(path: Path) -> pd.Series:
    """Representative weather scenarios and weights for YEAR (T35)."""
    rows = [r for r in table(path, "T35") if r[0] == str(YEAR)]
    weights = pd.Series({r[2]: float(r[3]) for r in rows})
    assert abs(weights.sum() - 1) < 1e-9, weights
    return weights


def loss_shares(path: Path) -> pd.Series:
    """Transmission and distribution losses as a share of net demand per node (T39)."""
    rows = table(path, "T39")
    i = next(i for i, r in enumerate(rows) if r[0] == "Year")
    col = rows[i].index(str(YEAR))
    return pd.Series({r[0]: float(r[col]) for r in rows[i + 1 :]})


def annual_sums(demand_dir: Path, file: str, weights: pd.Series) -> pd.Series:
    """Weighted annual sum in TWh per node of one demand file."""
    sheets = pd.read_excel(
        demand_dir / f"{file} {YEAR}.xlsx",
        sheet_name=None,
        header=10,
        usecols=lambda c: c in weights.index,
    )
    for node, df in sheets.items():
        assert len(df) == 8760, (file, node, len(df))
    return pd.Series({node: (df[weights.index].sum() * weights).sum() / 1e6 for node, df in sheets.items()})


def model_countries() -> list[str]:
    config = yaml.safe_load(open(ROOT / "pypsa-eur" / "config" / "config.default.yaml"))
    return config["countries"]


if __name__ == "__main__":
    demand_zip = retrieve("Demand.zip")
    methodology = retrieve("TYNDP_2026_Scenario_Methodology_DataTables.xlsx")
    report = retrieve("TYNDP_2026_Scenario_Report_Data_Figures.xlsx")

    demand_dir = DATA / "Demand" / str(YEAR)
    if not demand_dir.exists():
        with zipfile.ZipFile(demand_zip) as z:
            z.extractall(DATA, [m for m in z.namelist() if m.startswith(f"Demand/{YEAR}/")])

    weights = weather_weights(methodology)
    print(f"Weather scenarios {YEAR}: {weights.to_dict()}")

    nodes = pd.DataFrame({t: annual_sums(demand_dir, f, weights) for t, (f, _) in DEMAND_TYPES.items()}).fillna(0.0)
    included = [t for t, (_, inc) in DEMAND_TYPES.items() if inc]
    nodes["net"] = nodes[included].sum(axis=1)
    nodes["loss_share"] = loss_shares(methodology).reindex(nodes.index)
    nodes["losses"] = nodes.net * nodes.loss_share.fillna(0.0)
    nodes["demand"] = nodes.net + nodes.losses
    nodes["country"] = nodes.index.str[:2].str.replace("UK", "GB")
    countries = model_countries()
    nodes["in_model"] = nodes.country.isin(countries)
    nodes.index.name = "node"

    totals = nodes[nodes.in_model].groupby("country").demand.sum().rename("demand_TWh")
    missing = sorted(set(countries) - set(totals.index))

    # EU27 native demand (market + prosumer) against report figure 35
    fig35 = pd.read_excel(report, sheet_name="35", header=None)
    native = fig35[fig35.apply(lambda r: r.astype(str).str.contains("Native Demand").any(), axis=1)]
    year_col = fig35.columns[fig35.eq(YEAR).any()][0]
    eu = nodes[nodes.country.isin(EU27)]

    RESULTS.mkdir(parents=True, exist_ok=True)
    nodes.round(4).to_csv(RESULTS / "tyndp2026_nodes.csv")
    totals.round(4).to_csv(RESULTS / "annual_totals.csv")

    print(f"EU27 market + prosumer: {eu[['market', 'prosumer']].sum().sum():.1f} TWh, "
          f"report figure 35 native demand: {native[year_col].iloc[0]} TWh")
    print(f"Nodes without loss share (T39): {', '.join(nodes.index[nodes.in_model & nodes.loss_share.isna()])}")
    print(f"Nodes outside the model: {', '.join(nodes.index[~nodes.in_model])}")
    print(f"Model countries without TYNDP demand: {', '.join(missing) or 'none'}")
    print(f"Total of model countries: {totals.sum():.1f} TWh")
