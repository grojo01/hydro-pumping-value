"""
Carry the capacities of a solved capacity expansion over to another weather
year and solve that year with them fixed (#19).

The target run is a scenario of the study configs with its own snapshots,
cutout and prefix, and with the busmap of the expansion run
(`clustering: mode: custom_busmap`), so that component names match. Its
composed network comes from Snakemake (`compose_networks`) and holds all
weather-dependent data of the target year, including the `inflow`, `spill`
and `release` components of `hydro_pumping`.

Every extendable asset of that network except the `hydro pump` links is set
to the optimal capacity of the same asset in the solved expansion network and
made non-extendable. The pumps keep the `hydro_pumping` settings of the
target run. The network is then solved by `scripts/solve_network.py` of
pypsa-eur with the config of the target run.

Run from pypsa-eur/:

    pixi run python ../scripts/carry_capacities.py \\
        --configfile ../configs/<experiment>/<config>.yaml [...] \\
        --run <target run> \\
        --fleet results/<prefix>/<run>/networks/solved_<horizon>.nc

Writes resources/<prefix>/<run>/networks/fixed_<horizon>.nc (composed
network with fixed capacities) and results/<prefix>/<run>/networks/fixed_<horizon>.nc
(solved), logs in results/<prefix>/<run>/logs/carry_capacities/.
"""

import argparse
import logging
import os
import runpy
import sys

import pandas as pd
import pypsa

PE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pypsa-eur")
PE = os.path.normpath(PE)
sys.path.insert(0, PE)
from scripts._helpers import mock_snakemake  # noqa: E402

logger = logging.getLogger(__name__)

NOMINAL = {
    "Generator": "p_nom",
    "Link": "p_nom",
    "Line": "s_nom",
    "Transformer": "s_nom",
    "Store": "e_nom",
    "StorageUnit": "p_nom",
}
KEEP_CARRIERS = ["hydro pump"]  # set by `hydro_pumping` of the target run


def carried(static: pd.DataFrame, attr: str) -> pd.Index:
    """Extendable assets whose capacity comes from the expansion network."""
    keep = static.get("carrier", pd.Series("", static.index)).isin(KEEP_CARRIERS)
    ext = static[f"{attr}_extendable"] & ~keep
    return static.index[ext]


def fix_capacities(n: pypsa.Network, fleet: pypsa.Network) -> None:
    """
    Fix the extendable capacities of `n` to the optimum of `fleet`.

    Raises if the buses differ or if the extendable assets of `n` and
    `fleet` (without the pumps) do not match by name.
    """
    if not n.buses.index.sort_values().equals(fleet.buses.index.sort_values()):
        raise ValueError(
            "Buses differ between the target and the expansion network: "
            f"{list(n.buses.index.symmetric_difference(fleet.buses.index))}. "
            "Use the busmap of the expansion run (`clustering: mode: custom_busmap`)."
        )
    for c, attr in NOMINAL.items():
        static, fleet_static = n.c[c].static, fleet.c[c].static
        ext, fleet_ext = carried(static, attr), carried(fleet_static, attr)
        if not ext.sort_values().equals(fleet_ext.sort_values()):
            raise ValueError(
                f"Extendable {c} differ, only in target: "
                f"{list(ext.difference(fleet_ext))}, only in expansion: "
                f"{list(fleet_ext.difference(ext))}."
            )
        static.loc[ext, attr] = fleet_static.loc[ext, f"{attr}_opt"]
        static.loc[ext, f"{attr}_extendable"] = False

        # fixed capacities in both networks; they differ only where they
        # depend on the weather year, e.g. `p_nom` of `hydro release`
        both = static.index[~static[f"{attr}_extendable"]].intersection(
            fleet_static.index
        ).difference(ext)
        diff = both[(static.loc[both, attr] - fleet_static.loc[both, attr]).abs() > 1e-6]
        logger.info(
            f"{c}: {len(ext)} capacities fixed "
            f"({static.loc[ext, attr].sum():.0f} {'MWh' if c == 'Store' else 'MW'}); "
            f"{len(diff)} existing capacities differ from the expansion network"
            + (f" (e.g. {list(diff[:5])})" if len(diff) else "")
        )


def repath(io, name: str, path: str) -> None:
    """Point the named entry of a Snakemake input/output/log list to `path`."""
    i, _ = io._names[name]
    io[i] = path
    io._set_name(name, i)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--configfile", nargs="+", required=True)
    parser.add_argument("--run", required=True, help="target run (scenario name)")
    parser.add_argument("--fleet", required=True, help="solved expansion network")
    parser.add_argument("--horizon", default="2030")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    if os.path.abspath(os.getcwd()) != PE:
        sys.exit(f"Run from {PE}; config paths are relative to it.")

    snakemake = mock_snakemake(
        "solve_network", configfiles=args.configfile, run=args.run, horizon=args.horizon
    )
    composed = snakemake.input.network
    fixed = composed.replace("composed_", "fixed_")
    solved = snakemake.output.network.replace("solved_", "fixed_")
    for name in snakemake.log.keys():
        log = snakemake.log[name].replace("solve_network", "carry_capacities")
        os.makedirs(os.path.dirname(log), exist_ok=True)
        repath(snakemake.log, name, log)

    n = pypsa.Network(composed)
    fleet = pypsa.Network(os.path.abspath(args.fleet))
    fix_capacities(n, fleet)
    n.meta["carry_capacities"] = {"fleet": os.path.abspath(args.fleet)}
    n.export_to_netcdf(fixed)
    del fleet

    repath(snakemake.input, "network", fixed)
    repath(snakemake.output, "network", solved)
    runpy.run_path(
        os.path.join(PE, "scripts", "solve_network.py"),
        init_globals={"snakemake": snakemake},
        run_name="__main__",
    )
