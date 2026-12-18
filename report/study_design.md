# Study design

## Question

Many reservoir hydropower plants in Europe have a dam, an upper reservoir and turbines, but no pumps. With pumps added, they become storage that can also take up electricity. This study asks what that retrofit is worth in power systems with a high share of wind and solar, where it is worth most, and what kind of value it provides.

The model is PyPSA-Eur with the `hydro_pumping` feature (fork grojo01/pypsa-eur, submodule `pypsa-eur`); [`modelling.md`](modelling.md) describes the workflow and the changes in the fork. Each result states the fork commit it was computed with.

## Measuring the value

In each run the total pump capacity `total_capacity` is fixed, and the optimisation allocates it between the reservoirs, up to the turbine capacity of each reservoir. A sweep of `total_capacity` gives the value curve: the saving in system cost relative to `total_capacity: 0`. The sweep points are 0, 5, 10, 25, 50, 75 and 100 % of the reservoir turbine capacity (sum of `p_nom_max` of the pumps, about 107 GW in Europe), plus the points where the shadow price reaches 0.

The slope of the value curve is the shadow price of `total_capacity` in EUR/MW/a, the value of one more MW of pumps. The shadow price holds only locally, so the study also reports the capacity at which it reaches 0 and compares places by the mean saving per MW up to a common capacity. Every run keeps the shadow prices of the pump dispatch, which give the value per pump. Above the capacity at which the shadow price reaches 0, the allocation of the pumps is not unique.

The saving is split by cost item: investment and operation per carrier, and load shedding. Physical indicators show how the pumps achieve it: pumped energy, full-load hours of the pumps, additional turbine output, curtailment, load shedding and the renewable share of the fleet.

Two run types measure different parts of the value:

| Type | Fixed | Measures |
| --- | --- | --- |
| A, fixed fleet | all capacities except the pumps | operational value of pumping |
| B, expansion | only `total_capacity` | value including the change in investment, such as fewer batteries |

In the weather year of the expansion, B saves at least as much as A at every `total_capacity`, since it has more freedom. The difference is the part of the value that comes from investment.

The expansion fleet is swept with type B runs in its expansion year. A pump capacity chosen from that sweep then runs with the whole fleet fixed, pumps included, in the other weather years.

## Reference setup

All study runs share one set of assumptions, so that they differ only in fleet, weather year and pump capacity ([#18](https://github.com/grojo01/hydro-pumping-value/issues/18), `configs/reference/base.yaml`).

| Item | Setting |
| --- | --- |
| Scope | Electricity only, overnight optimisation for 2030 |
| Spatial resolution | 40 nodes, one per country and synchronous sub-network; the busmap is the same in every weather year |
| Temporal resolution | 3 h; one comparison at 1 h for the batteries |
| Costs | Technology data and fuel prices 2030 for all fleets, the historical fleet included |
| CO2 | Price of 130 EUR/t, no limit; a limit makes other weather years infeasible or distorted. The expansion fleet is also built at 80 and 200 EUR/t |
| Load shedding | 3 000 EUR/MWh on the AC buses, sensitivity 10 000 EUR/MWh |
| Grid | Current grid (`transmission_limit: v1.0`), no line expansion that competes with pumping. Transmission projects belong to the fleet: included for the 2030 fleets, left out for the historical fleet |
| Lower reservoir | `lower_reservoir_share: 1`, the upper bound of the value, since no data on lower reservoirs exist ([#7](https://github.com/grojo01/hydro-pumping-value/issues/7)). The volume each reservoir needs is evaluated afterwards from the flows; sensitivity 0.1 at one point |
| Solver | Gurobi barrier without crossover, `BarConvTol: 1e-6` |

To decide: which transmission projects form the 2030 grid ([#35](https://github.com/grojo01/hydro-pumping-value/issues/35)). The default list contains AC lines commissioned up to 2037, and new DC links enter with 0 MW.

## 1. Verification

All keys of `hydro_pumping` are checked on the model version used for the study, on a small network on which every mechanism is active: the Alps at 12 nodes, pumping in CH and AT ([#16](https://github.com/grojo01/hydro-pumping-value/issues/16)). The later stages rely on the feature doing what its config says.

## 2. Europe: where pumping has value

The value of pumps depends on the fleet they operate in and on the weather, which drives demand, wind, solar and inflow. Europe is therefore screened along both dimensions with fixed capacities: type A runs for the historical and the TYNDP fleet, and the expansion fleet with its chosen pump capacity.

### Fleets

Three fleets cover the range from today to a system with a high share of renewables:

| Fleet | Origin | Role |
| --- | --- | --- |
| Historical 2023 | Conventional plants from powerplantmatching, wind and solar capacities of 2023, no expansion | Today's fleet under the 2030 prices of all runs |
| 2030 expansion | Overnight capacity expansion for 2030 in the average weather year, `total_capacity: 0` | A fleet consistent with the model |
| 2030 TYNDP | Capacities per country and technology from TYNDP 2026 National Trends 2030; within a country split in proportion to the existing capacity, else to the potential | A fleet as planned by the system operators |

The expansion fleet is cost-optimal within the model and depends on its assumptions. The TYNDP fleet comes from outside the model and is not optimal within it.

Both 2030 fleets run with the electricity demand of 2030: the load of each weather year, scaled per country to the annual demand of TYNDP 2026 National Trends 2030 ([#33](https://github.com/grojo01/hydro-pumping-value/issues/33)). In the 2030 runs the annual demand per country is therefore the same in every weather year, and only the hourly profile follows the weather. The historical fleet runs with the unscaled historical load of each weather year.

### Weather years

A fleet is built once and then operates in many years, so each fleet runs with fixed capacities in a dry, an average and a wet year. A year is classed by its inflow index: the EIA hydro generation of the year relative to the median 1994–2023, averaged over the countries and weighted by reservoir turbine capacity, which is the capacity that can be retrofitted. Candidate years have a prebuilt cutout and EIA hydro data (2008–2010, 2012, 2013, 2019–2023) ([#17](https://github.com/grojo01/hydro-pumping-value/issues/17)).

| Region | Dry | Average | Wet |
| --- | --- | --- | --- |
| Europe | 2022 (0.91) | 2019 (0.98) | 2013 (1.10) |
| Sweden | 2013 (0.92) | 2023 (1.00) | 2012 (1.19) |
| Iberia | 2022 (0.60) | 2021 (1.04) | 2010 (1.45) |

Within one Europe year the countries differ: 2022 is the driest candidate year in Iberia and a wet year in Sweden. Results per country are therefore read against the country's own index and its wind and solar capacity factors in that year. The historical fleet also runs in the alternative years 2012 and 2021, which shows how much the results depend on the choice of year.

### Fixed capacities in other weather years

The capacities of a fleet are written to a file and fixed in the network of each target year (`electricity: fixed_capacities`), so all weather-dependent data come from that year ([#19](https://github.com/grojo01/hydro-pumping-value/issues/19)). The same file format takes the TYNDP capacities per country. Each weather year has its own preprocessing under its own `run: prefix`. At one node per country the busmap is the same in every year; at higher resolution the target years use the busmap of the fleet run.

To decide: the run that the fixed expansion fleet with pumps is compared with in each year, the same fleet without pumps or the expansion at `total_capacity: 0`, also fixed ([#23](https://github.com/grojo01/hydro-pumping-value/issues/23)).

### Inflow and the historical case

The pumps work with the inflow. Before the Europe runs, the modelled hydro generation of the historical fleet is therefore compared with observed data for 2019–2023: monthly reservoir and run-of-river generation and the weekly reservoir filling from ENTSO-E ([#11](https://github.com/grojo01/hydro-pumping-value/issues/11)). The annual inflow is scaled to EIA in the model, so a correction would address the monthly profile, the split between run-of-river and reservoir, or the reservoir energy. A correction, if needed, applies to all runs.

The same runs, with historical load and year-specific fuel and CO2 prices, plus a pump sweep, show the value of pumping in the weather and market that occurred, such as the gas crisis of 2022.

### Result of the screening

The screening gives the value per country for each fleet and weather year, set against the electricity mix of the countries. The saving is a Europe-wide figure; sweeps with pumps in one country only (`countries: [X]`) for a shortlist of countries give the value per country. A run at higher spatial resolution checks whether the results at one node per country hold when the grid within the countries is resolved ([#32](https://github.com/grojo01/hydro-pumping-value/issues/32)).

## 3. Regions: why pumping has value

With one node per country, the screening cannot resolve grid limits within a country, the allocation between reservoirs or the exchange with neighbours, and these decide why pumping has value in a place. Two regions are therefore studied at higher spatial resolution, with weather years chosen for each region (table above). They are chosen from the screening by

- mean saving per MW of pumps up to a common `total_capacity`,
- robustness of that value across fleets and weather years,
- retrofit potential (reservoir turbine capacity),
- contrast between the two systems (electricity mix, interconnection), so that they can show different mechanisms.

Preliminary choice: Sweden (reservoir hydro, wind and nuclear, strongly connected to Norway) and Iberia (solar and wind, weakly connected to France, large variation in inflow between years).

The regional network is all of Europe at 40 nodes with the region at higher resolution, so that the exchange at the borders stays consistent with the Europe runs. A new busmap needs its own fleets: all three fleets are rebuilt on each regional network, the expansion fleet in 2019. Pumps are added only in the region.

## 4. Analyses: what kind of value

Once the mechanisms are known, three analyses ask what kind of value the retrofit provides:

- Long-duration storage: over which time scales do the pumps shift energy? Each run covers one year with cyclic reservoirs, so the runs cannot show storage across years ([#9](https://github.com/grojo01/hydro-pumping-value/issues/9)).
- Extreme weather: what value do the pumps have in long periods of low wind and solar output and in droughts? The inputs are the runs in the dry year. In hours with load shedding the value scales with the value of lost load. The share from avoided load shedding is therefore reported separately and checked with the sensitivity value of lost load ([#26](https://github.com/grojo01/hydro-pumping-value/issues/26)).
- Batteries: does pumping replace battery capacity, and how does its value depend on the cost of batteries? Battery capacity can only change in type B runs, so the answer comes from them. At 3 h, batteries cycling within the day are smoothed; one case is compared at 1 h ([#27](https://github.com/grojo01/hydro-pumping-value/issues/27)).

## Out of scope

Limited foresight, sector coupling, pathway runs.

## Tracking

The work is tracked in the issues of this repository; the tracking issue [#28](https://github.com/grojo01/hydro-pumping-value/issues/28) lists the steps in order.
