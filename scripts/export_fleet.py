"""
Write the optimal capacities of a solved capacity expansion as a fleet file
for `electricity: fixed_capacities` (#19): every asset that is extendable in
the expansion, the `hydro pump` links included.

Run from pypsa-eur/:

    pixi run python ../scripts/export_fleet.py \\
        results/<prefix>/<run>/networks/solved_<horizon>.nc <fleet>.csv
"""

import os
import sys

import pypsa

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pypsa-eur"))
from scripts.fixed_capacities import NOMINAL, get_capacities  # noqa: E402

network, fleet = sys.argv[1:]
n = pypsa.Network(network)
for c in ["Line", "Transformer"]:
    if n.c[c].static.s_nom_extendable.any():
        sys.exit(f"Extendable {c} cannot be fixed by `electricity: fixed_capacities`.")
assets = {c: n.c[c].static.index[n.c[c].static[f"{a}_extendable"]] for c, a in NOMINAL.items()}
get_capacities(n, assets).to_csv(fleet, index=False)
print(f"{sum(len(i) for i in assets.values())} capacities written to {fleet}")
