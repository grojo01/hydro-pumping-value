# Study design

## Question

Many reservoir hydropower plants in Europe have a dam, an upper reservoir and turbines, but no pumps. With pumps added, they become storage that can also take up electricity. This study asks what that retrofit is worth in power systems with a high share of wind and solar, where it is worth most, and what kind of value it provides.

The model is PyPSA-Eur with the `hydro_pumping` feature (fork grojo01/pypsa-eur, submodule `pypsa-eur`). Each result states the fork commit it was computed with.

## Measuring the value

In each run the total pump capacity `total_capacity` is fixed, and the optimisation allocates it between the reservoirs. A sweep of `total_capacity` from 0 to the full turbine capacity of the reservoirs gives the value curve: the saving in system cost relative to `total_capacity: 0`. Its slope is the shadow price of `total_capacity` in EUR/MW/a, the value of one more MW of pumps. The shadow price holds only locally, so the study also reports the capacity at which it reaches 0 and compares places by the mean saving per MW up to a common capacity.

The saving is split by cost item: investment and operation per carrier, and load shedding. Physical indicators show how the pumps achieve it: pumped energy, full-load hours, additional turbine output and curtailment.

Two run types measure different parts of the value:

| Type | Fixed | Measures |
| --- | --- | --- |
| A, fixed fleet | all capacities except the pumps | operational value of pumping |
| B, expansion | only `total_capacity` | value including the change in investment, such as fewer batteries |

In the weather year of the expansion, B saves at least as much as A at every `total_capacity`, since it has more freedom. The difference is the part of the value that comes from investment.

The expansion fleet is swept with type B runs in its expansion year. A pump capacity chosen from that sweep then runs with the whole fleet fixed, pumps included, in the other weather years.

## 1. Verification

All keys of `hydro_pumping` are checked on the model version used for the study, on a small network on which every mechanism is active. The later stages rely on the feature doing what its config says.

## 2. Europe: where pumping has value

The value of pumps depends on the fleet they operate in and on the weather, which drives demand, wind, solar and inflow. Europe is therefore screened along both dimensions with fixed capacities: type A runs for the historical and the TYNDP fleet, and the expansion fleet with its chosen pump capacity.

Three fleets cover the range from today to a system with a high share of renewables:

| Fleet | Origin | Role |
| --- | --- | --- |
| Historical 2023 | Existing plants and wind and solar capacities of 2023, no expansion | Today's fleet under the 2030 prices of all runs |
| 2030 expansion | Overnight capacity expansion for 2030 in the average weather year, without pumps | A fleet consistent with the model |
| 2030 TYNDP | Capacities per country and technology from the TYNDP (National Trends 2030) | A fleet as planned by the system operators |

The expansion fleet is cost-optimal within the model and depends on its assumptions. The TYNDP fleet comes from outside the model and is not optimal within it. Both 2030 fleets run with the electricity demand of 2030: the load of each weather year, scaled per country to TYNDP National Trends 2030. In the 2030 runs the annual demand per country is therefore the same in every weather year, and only the hourly profile follows the weather. The historical fleet runs with the unscaled historical load of each weather year.

A fleet is built once and then operates in many years, so each fleet runs with fixed capacities in a dry, an average and a wet year. A year is classed by its inflow index: the EIA hydro generation of the year relative to the median 1994–2023, averaged over the countries and weighted by reservoir turbine capacity, which is the capacity that can be retrofitted. Candidate years have a prebuilt cutout and EIA hydro data (2008–2010, 2012, 2013, 2019–2023). The years for Europe are 2022 (dry), 2019 (average) and 2013 (wet).

Within one Europe year the countries differ: 2022 is the driest candidate year in Iberia and a wet year in Sweden. Results per country are therefore read against the country's own index. The historical fleet also runs in two alternative years, which shows how much the results depend on the choice of year.

The capacities of a fleet are written to a file and fixed in the network of each target year (`electricity: fixed_capacities`), so all weather-dependent data come from that year. Each weather year has its own preprocessing under its own `run: prefix`. At one node per country the busmap is the same in every year; at higher resolution the target years use the busmap of the fleet run.

The pumps work with the inflow. Before the Europe runs, the modelled hydro generation of the historical fleet is therefore compared with observed data for 2019–2023. A correction, if needed, applies to all runs. The same runs, with historical load and year-specific fuel and CO2 prices, show the value of pumping in the weather and market that occurred, such as the gas crisis of 2022.

The screening gives the value per country for each fleet and weather year, set against the electricity mix of the countries.

## 3. Regions: why pumping has value

With one node per country, the screening cannot resolve grid limits within a country, the allocation between reservoirs or the exchange with neighbours, and these decide why pumping has value in a place. Two regions are therefore studied at higher spatial resolution, with the same fleets and with weather years chosen for each region. The regions are chosen from the screening by

- mean saving per MW of pumps,
- robustness of that value across fleets and weather years,
- retrofit potential (reservoir turbine capacity),
- contrast between the two systems (electricity mix, interconnection), so that they can show different mechanisms.

Preliminary choice: Sweden (reservoir hydro, wind and nuclear, strongly connected to Norway) and Iberia (solar and wind, weakly connected to France, large variation in inflow between years).

## 4. Analyses: what kind of value

Once the mechanisms are known, three analyses ask what kind of value the retrofit provides:

- Long-duration storage: over which time scales do the pumps shift energy? Each run covers one year with cyclic reservoirs, so the runs cannot show storage across years.
- Extreme weather: what value do the pumps have in long periods of low wind and solar output and in droughts? In hours with load shedding the value scales with the value of lost load. The share from avoided load shedding is therefore reported separately and checked with a second value of lost load.
- Batteries: does pumping replace battery capacity? Battery capacity can only change in type B runs, so the answer comes from them.

## Out of scope

Limited foresight, sector coupling, pathway runs.

## Tracking

The work is tracked in the issues of this repository; the tracking issue [#28](https://github.com/grojo01/hydro-pumping-value/issues/28) lists the steps in order.
