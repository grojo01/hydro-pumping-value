# Modelling

How the study runs PyPSA-Eur and what the fork grojo01/pypsa-eur (submodule `pypsa-eur`, branch `hydro-pumping`) adds. The study design is in [`study_design.md`](study_design.md).

Fork commit at the time of writing: `d20b60bd` (branch `hydro-pumping`).

## 1. PyPSA-Eur workflow

PyPSA-Eur is a Snakemake workflow. Each rule reads files and writes files; Snakemake runs the rules needed for the requested target. For an electricity-only overnight run, as in this study, the chain is:

```
 data/ (downloaded on the first run)
   cutout (weather), powerplants, OSM grid, load, costs, EIA hydro
        |
        v
 +----------------------+   +-----------------------------------------+
 | base_network         |   | build_renewable_profiles  (cutout)      |
 | + transmission       |   | build_hydro_profile       (cutout, EIA) |
 |   projects           |   | build_electricity_demand  (load)        |
 +----------+-----------+   | build_powerplants, process_cost_data    |
            |               +--------------------+--------------------+
            v                                    |
 +----------------------+                        |
 | simplify_network     |                        |
 +----------+-----------+                        |
            v                                    |
 +----------------------+                        |
 | cluster_network      |  n_clusters, busmap    |
 +----------+-----------+  (weights: mean load)  |
            |                                    |
            v                                    v
 +-------------------------------------------------------------------+
 | compose_network        resources/networks/composed_2030.nc        |
 |   generators, storage, load, costs, CO2 price, temporal averaging |
 +--------------------------------+----------------------------------+
                                  v
 +-------------------------------------------------------------------+
 | solve_network          results/<run>/networks/solved_2030.nc      |
 |   one LP: capacities and dispatch for the whole year              |
 +--------------------------------+----------------------------------+
                                  v  (optional)
 +-------------------------------------------------------------------+
 | solve_operations_network   operations_2030.nc                     |
 |   operation-solve: capacities of solved_2030 fixed, same year     |
 +-------------------------------------------------------------------+
```

Everything up to `compose_network` writes to `resources/`, the solves write to `results/`. The weather year enters through `snapshots` and the cutout, so profiles, inflow and load in `resources/` belong to one weather year.

### Configs, scenarios and folders

```
 config/config.default.yaml          upstream defaults
   + configs/reference/base.yaml     reference setup (hydro-pumping-value#18)
   + configs/<experiment>/*.yaml     region, weather year, run names
   + scenarios file                  one entry per run, e.g. total_capacity
```

Snakemake runs inside `pypsa-eur/`, so all study config paths start with `../configs/`. With `run: scenarios` one call solves several runs; `run: name` lists them and `run: prefix` groups them:

```
 pypsa-eur/
   resources/<prefix>/        shared preprocessing of all runs of a prefix
   resources/<prefix>/<run>/  files that differ between runs (excluded from sharing)
   results/<prefix>/<run>/    networks/solved_2030.nc, logs, benchmarks
```

`shared_resources: policy: base` lets runs of the same prefix share the preprocessing. The study uses one prefix per weather year.

## 2. Features in the fork

Where they enter the workflow:

```
 build_electricity_demand  <-- (C) load scaled to annual totals per country
            |
 cluster_network
            |
 compose_network
   add_electricity_components
   add_hydro_pumping       <-- (A) reservoir with pumps and lower reservoir
   ...adjustments
   fix_capacities          <-- (D) capacities from a CSV file
            |
 solve_network
   extra_functionality
     add_hydro_pumping_constraint  <-- (A) sum of pumps == total_capacity
            |
 solve_operations_network  <-- (F) rolling horizon fixed

 all rules: resources/<prefix>/   <-- (E) shared resources per run prefix
```

| | Feature | Config | grojo01/pypsa-eur issue / PR |
| --- | --- | --- | --- |
| A | Pumping at reservoir hydro, with lower reservoir | `hydro_pumping` | #1, #3, #4, #5, #8, #18 / #19 |
| B | Validation of the `hydro_pumping` config | `hydro_pumping` | #3, #8 |
| C | Load scaled to annual totals per country | `load: annual_totals_per_country` | #21 / #22 |
| D | Capacities fixed from a CSV file | `electricity: fixed_capacities` | #25 / #26 |
| E | Shared resources per run prefix | `run: prefix` | #23 / #24 |
| F | Rolling-horizon operation-solve | `solving: operations: rolling_horizon` | #12 / #17 |

Two smaller fixes: country selections without coast build (`build_nuts3_shapes`, #9 / #10), and a busmap written by `cluster_network` gives the same buses when read back with `clustering: mode: custom_busmap` (#27 / #28). Since #28 only clusters that mix AC and DC buses get the carrier in their name, so buses are named `AT0 1` instead of `AT0 1AC`.

### A. Pumping at existing reservoir hydro

Upstream models a reservoir plant as one `StorageUnit` per node: inflow in, turbine out, no pumping (`p_min_pu = 0`).

```
 Upstream: StorageUnit "hydro"

        inflow
          |
          v
   +--------------+   turbine (eta_T)
   |  reservoir   | ----------------->  AC bus
   |  max_hours*P |
   +--------------+
          |
          v
       spillage (curtailed inflow)
```

In the countries of `hydro_pumping: countries` the fork replaces it in `compose_network` by stores and links. Units are those of the reservoir, the electricity value of the water. Upstream sets the turbine efficiency `efficiency_dispatch` to 1, since the inflow is scaled to the EIA net generation (hydro-pumping-value#10). In the model `eta_T` is therefore 1, and the pump efficiency `eta_RT / eta_T` equals the PHS round-trip efficiency.

```
 Fork: store-link topology per reservoir node

                        inflow (Generator, fixed to the inflow profile)
                          |
                          v
        +-------------------------------------+
        |           upper reservoir           |  Store, e_nom = max_hours * P
        +-------------------------------------+
           |          |                  ^
     spill |  turbine |                  | pump
           |          |                  |
           |          +---> [AC bus] ----+
           |          |                  |
           v          v                  |
        +-------------------------------------+
        |           lower reservoir           |  Store, e_nom = share
        +-------------------------------------+         * max_hours * P
                          |
                          v
                       release (Generator, free, water to the river)

 Both stores are cyclic. The turbine sends electricity to the AC bus and the
 water on to the lower reservoir; the pump takes electricity from the AC bus
 and water from the lower reservoir.
```

- Turbine: link reservoir → AC with `bus2` = lower reservoir, so turbined water reaches the lower reservoir.
- Pump: link AC → reservoir, `p_nom` in MW of electricity, extendable up to the turbine capacity P of the node. The efficiency `eta_RT / eta_T` uses the PHS round-trip efficiency from the cost data. `bus2` takes the same amount of water from the lower reservoir.
- Spill: link upper → lower reservoir, bounded by the inflow, as the spillage of the StorageUnit is.
- Release: free outflow from the lower reservoir, so a full lower reservoir never blocks turbine or spillage.
- With no pump capacity the LP equals the upstream one (checked in hydro-pumping-value#16).

Total pump capacity, `total_capacity` (MW):

```
 solve_network, extra_functionality:

   sum over all extendable "hydro pump" links of p_nom  ==  total_capacity
                                                            - fixed pumps
         |
         +--> shadow price in n.global_constraints.mu
              ["hydro pump total capacity"]   (EUR/MW/a, < 0 while pumps save cost)
```

The optimisation allocates `total_capacity` between the nodes. With `total_capacity: null` the pumps are priced instead (`capital_cost` in EUR/MW/a) and the optimisation chooses the total. If all pumps are fixed (e.g. through feature D), no constraint is added.

Config:

```yaml
hydro_pumping:
  enable: true
  countries: [AT, CH, ...]   # nodes with carrier `hydro` in these countries
  total_capacity: 20000      # MW; null -> optimised with capital_cost
  capital_cost: 0            # EUR/MW/a, only with total_capacity: null
  lower_reservoir_share: 1.0 # (0, 1], lower volume / upper volume
```

### B. Config validation

The pydantic schema rejects configs that cannot be meant: empty `countries` with `enable: true`, `capital_cost > 0` together with a fixed `total_capacity`, `lower_reservoir_share` outside (0, 1]. `compose_network` raises an error if `total_capacity` exceeds the turbine capacity of the countries or no `hydro` storage unit exists there.

### C. Load scaled to annual totals per country

```
 load of the weather year (ENTSO-E / OPSD), MW per hour and country
        |
        |   x  annual total (CSV, TWh) / annual sum of the load
        v
 load with the annual demand of 2030, hourly profile of the weather year
```

`load: annual_totals_per_country` points to a CSV with `country` and `demand_TWh`. Each listed country is scaled in every snapshot year; others keep their load. Snapshot years must be complete. The study writes the CSV from TYNDP 2026 (`scripts/tyndp2026_load_2030.py`, `results/load-2030/annual_totals.csv`). Since `cluster_network` weights the clusters by this load, the scaling can move cluster boundaries at higher resolution.

### D. Capacities fixed from a CSV file

```
 expansion run (2019)                       target year (e.g. 2022)
 solved_2030.nc                             own prefix, own preprocessing
      |                                              |
      | scripts/export_fleet.py                      v
      +------------> fleet.csv ------------> compose_network
                     component, country,       fix_capacities:
                     location, carrier,        p_nom / e_nom set,
                     capacity                  *_extendable = False
                                                     |
                                                     v
                                               solve_network
```

Each row of the file fixes the assets of one carrier, either at one bus (`location`) or as a country total (empty `location`). A country total is split between the assets in proportion to their capacity before fixing, else to their potential; both do not depend on the weather year. Supported components: Generator, Link, Store, StorageUnit; links are fixed on the `bus0` side, stores in MWh. Assets not listed keep their settings.

A fleet thus runs as an ordinary `solve_network` in any weather year, with all weather-dependent data from that year. The same file format takes the TYNDP capacities per country. `solve_operations_network` instead only runs the snapshots of the expansion (fork #16, open).

### E. Shared resources per run prefix

```
 upstream                          fork
 resources/                        resources/<prefix>/
   shared by all runs,               shared only within one prefix
   whatever their weather year     resources/<prefix>/<run>/
 resources/<run>/
```

Upstream ignores `run: prefix` for shared resources, so runs with different weather years would share profiles and inflow. In the fork each prefix gets its own shared folder, and the study gives each weather year its own prefix.

### F. Rolling-horizon operation-solve

With `rolling_horizon` the operation-solve solves the year in slices. Upstream started every store empty in the first slice and only logged a warning when a slice failed. In the fork stores start from their level in the solved network, a failed slice raises an error, the objective is summed over the slices, and a warning names global constraints that every slice receives in full.

## 3. Study scripts on the networks

| Script | Purpose |
| --- | --- |
| `scripts/export_fleet.py` | Writes all capacities that are extendable in a solved expansion, pumps included, as a file for feature D |
| `scripts/tyndp2026_load_2030.py` | Builds the annual demand 2030 per country from TYNDP 2026 for feature C |

Both run from `pypsa-eur/` with `pixi run python ../scripts/<script>.py`.
