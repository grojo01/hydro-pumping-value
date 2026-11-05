"""
Extent of grojo01/pypsa-eur#12: rolling-horizon operation-solve of the overnight
network of one run (configs/rolling-horizon/<run>.yaml on the upstream test
config). Usage, from the PyPSA-Eur checkout that produced the run:

    python rolling_horizon_diagnosis.py rh-year

The network is prepared as in `solve_operations_network`
(`fix_optimal_capacities`, then `prepare_network(..., rolling_horizon=True)`)
and solved with the arguments of `collect_kwargs` (e.g. `transmission_losses`);
`extra_functionality` is left out because all its constraints act on
extendable components only. The
slice loop copies PyPSA 1.2.4 `optimize_with_rolling_horizon` but records
status and objective per slice. With Gurobi, `DualReductions=0` tells
infeasible and unbounded apart; HiGHS reports them separately anyway.

Cases (horizon and overlap from the config unless stated):
- workflow: the rule's own output and log
- replica: the workflow loop (start empty, failed slices keep the dispatch
  of the overnight solve); must match the workflow slice by slice
- isolated-empty / isolated-pf: each slice alone, starting empty or at the
  level of the overnight solve
- chained-pf: slice 1 starts at the level of the overnight solve, then
  chained; stops at the first failed slice
- shed-empty / shed-pf: chained with load shedding at every AC bus, starting
  empty or at the level of the overnight solve
- year-empty / year-shed: one window over the whole year, non-cyclic,
  starting empty, without and with load shedding

Each slice also reports its CO2 emissions (generators only, as in an
electricity-only network), to compare the sum over the slices with the
annual `CO2Limit-upper`, which every slice gets in full.

Tables go to results/rolling-horizon/<run>/ in the study repo.
"""

import logging
import re
import sys
from pathlib import Path

import pandas as pd
import pypsa

sys.path.insert(0, ".")
from scripts.solve_network import collect_kwargs, prepare_network  # noqa: E402

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

RUN = sys.argv[1]
HORIZON = next(Path(f"results/{RUN}/networks").glob("solved_*.nc")).stem[7:]
VOLL = 1e5  # EUR/MWh, load shedding cost; only needs to exceed every other cost
OUT = Path(__file__).resolve().parents[1] / "results" / "rolling-horizon" / RUN
OUT.mkdir(parents=True, exist_ok=True)

solved = pypsa.Network(f"results/{RUN}/networks/solved_{HORIZON}.nc")
config = solved.meta
solving = config["solving"]
ops = solving["operations"]
H, OVERLAP = ops["horizon"], ops["overlap"]
model_kwargs, solve_kwargs = collect_kwargs(config, solving, HORIZON)
kwargs = {**model_kwargs, **solve_kwargs, "log_to_console": False}
if solving["solver"]["name"] == "gurobi":
    kwargs["solver_options"] = {**kwargs["solver_options"], "DualReductions": 0}


def levels(n):
    """Storage levels of the overnight solve: (stores e, storage units soc)."""
    return n.stores_t.e.copy(), n.storage_units_t.state_of_charge.copy()


PF_E, PF_SOC = levels(solved)


def prepared():
    n = solved.copy()
    n.optimize.fix_optimal_capacities()
    prepare_network(
        n,
        config=config,
        solve_opts=solving["options"],
        foresight=config["foresight"],
        planning_horizons=HORIZON,
        co2_sequestration_potential=config["sector"]["co2_sequestration_potential"],
        limit_max_growth=config["sector"]["limit_max_growth"],
        rolling_horizon=True,
    )
    return n


def add_shedding(n):
    buses = n.buses.index[n.buses.carrier == "AC"]
    n.add(
        "Generator",
        buses + " load shedding",
        bus=buses,
        carrier="load shedding",
        p_nom=1e6,
        marginal_cost=VOLL,
    )


def start_at_pf(n, i):
    """Initial levels = level of the overnight solve before snapshot i."""
    prev = n.snapshots[i - 1]  # i = 0 gives the last snapshot (cyclic solve)
    n.stores.e_initial = PF_E.loc[prev, n.stores.index]
    n.storage_units.state_of_charge_initial = PF_SOC.loc[prev, n.storage_units.index]


def carry(n, prev):
    n.stores.e_initial = n.stores_t.e.loc[prev, n.stores.index]
    n.storage_units.state_of_charge_initial = n.storage_units_t.state_of_charge.loc[
        prev, n.storage_units.index
    ]


def starts(n):
    return list(range(0, len(n.snapshots), H - OVERLAP))


def emissions(n, sns):
    """CO2 emissions of the generators in sns (t)."""
    w = n.snapshot_weightings.generators.loc[sns]
    co2 = n.generators.carrier.map(n.carriers.co2_emissions).fillna(0)
    co2 = co2[co2 != 0]
    co2 = co2 / n.generators.efficiency[co2.index]
    return n.generators_t.p.loc[sns, co2.index].mul(w, axis=0).sum() @ co2


def record(case, i, sns, status, condition, n):
    w = n.snapshot_weightings.generators.loc[sns]
    row = dict(
        case=case,
        slice=i + 1,
        start=sns[0],
        end=sns[-1],
        status=status,
        condition=condition,
        objective=n.objective if status == "ok" else float("nan"),
        co2_t=emissions(n, sns) if status == "ok" else float("nan"),
    )
    shed = n.generators.index[n.generators.carrier == "load shedding"]
    if len(shed) and status == "ok":
        p = n.generators_t.p.loc[sns, shed]
        row["shed_MWh"] = p.mul(w, axis=0).sum().sum()
        row["shed_peak_MW"] = p.sum(axis=1).max()
        row["shed_snapshots"] = int((p.sum(axis=1) > 1e-3).sum())
    logger.warning("%s slice %s: %s %s", case, i + 1, status, condition)
    return row


def chained(case, start_pf=False, shed=False, stop_on_failure=False):
    n = prepared()
    if shed:
        add_shedding(n)
    if start_pf:
        start_at_pf(n, 0)
    rows = []
    for i, s in enumerate(starts(n)):
        sns = n.snapshots[s : min(len(n.snapshots), s + H)]
        if i:
            carry(n, n.snapshots[s - 1])
        status, condition = n.optimize(sns, **kwargs)
        rows.append(record(case, i, sns, status, condition, n))
        if status != "ok" and stop_on_failure:
            break
    return rows, n


def isolated(case, start_pf):
    rows = []
    for i, s in enumerate(starts(solved)):
        n = prepared()
        if start_pf:
            start_at_pf(n, s)
        sns = n.snapshots[s : min(len(n.snapshots), s + H)]
        status, condition = n.optimize(sns, **kwargs)
        rows.append(record(case, i, sns, status, condition, n))
    return rows


def whole_year(case, shed):
    n = prepared()
    if shed:
        add_shedding(n)
    status, condition = n.optimize(**kwargs)
    return [record(case, 0, n.snapshots, status, condition, n)]


def workflow():
    """Slice status and objective from the rule's log; output vs overnight."""
    log = Path(f"results/{RUN}/logs/solve_operations_network/python_{HORIZON}.log")
    rows, i = [], -1
    for line in log.read_text().splitlines():
        if "Optimizing network for snapshot horizon" in line:
            i += 1
            rows.append(dict(case="workflow", slice=i + 1, status="ok"))
        elif m := re.search(r"failed with status (\S+) and condition (\S+)", line):
            rows[i].update(status=m[1], condition=m[2])
        elif m := re.match(r"Objective: (\S+)", line):
            rows[i]["objective"] = float(m[1])
    op = pypsa.Network(f"results/{RUN}/networks/operations_{HORIZON}.nc")
    e, soc = levels(op)
    same = pd.concat([e.sub(PF_E).abs() < 1, soc.sub(PF_SOC).abs() < 1], axis=1)
    k = pd.Series(range(len(op.snapshots)), index=op.snapshots) // (H - OVERLAP)
    share = same.all(axis=1).groupby(k.values).mean()
    for r in rows:
        r["share_equal_to_overnight"] = share.get(r["slice"] - 1)
        sns = op.snapshots[k.values == r["slice"] - 1]
        r["co2_t"] = emissions(op, sns)
    logger.warning("workflow n.objective = %s", op.objective)
    return rows, op.objective


rows, ops_objective = workflow()
replica, _ = chained("replica")
rows += replica
rows += isolated("isolated-empty", start_pf=False)
rows += isolated("isolated-pf", start_pf=True)
rows += chained("chained-pf", start_pf=True, stop_on_failure=True)[0]
shed_empty, n_shed = chained("shed-empty", shed=True)
shed_pf, _ = chained("shed-pf", start_pf=True, shed=True)
rows += shed_empty + shed_pf
rows += whole_year("year-empty", shed=False)
rows += whole_year("year-shed", shed=True)

slices = pd.DataFrame(rows)
slices.to_csv(OUT / "slices.csv", index=False)

co2_sum = slices.groupby("case").co2_t.sum(min_count=1)
summary = pd.Series(
    {
        "co2_limit_t": solved.global_constraints.constant.get("CO2Limit-upper", float("nan")),
        "co2_overnight_t": emissions(solved, solved.snapshots),
        **{f"co2_sum_{c}_t": v for c, v in co2_sum.items()},
        "workflow_n_objective": ops_objective,
        "failed_slices_workflow": int((slices.query("case == 'workflow'").status != "ok").sum()),
    }
)
summary.to_csv(OUT / "summary.csv", header=["value"])

# storage levels at the slice ends: overnight solve vs shed-empty
ends = [solved.snapshots[min(len(solved.snapshots), s + H) - 1] for s in starts(solved)]
lv = {
    "overnight": PF_E.T.groupby(solved.stores.carrier).sum().T.join(
        PF_SOC.T.groupby(solved.storage_units.carrier).sum().T.add_prefix("SU ")
    ),
    "shed-empty": n_shed.stores_t.e.T.groupby(n_shed.stores.carrier).sum().T.join(
        n_shed.storage_units_t.state_of_charge.T.groupby(n_shed.storage_units.carrier)
        .sum()
        .T.add_prefix("SU ")
    ),
}
pd.concat({k: v.loc[ends] for k, v in lv.items()}, axis=1).to_csv(
    OUT / "levels_at_slice_ends.csv"
)

pd.set_option("display.width", 200)
print(slices.to_string())
print(summary.to_string())
