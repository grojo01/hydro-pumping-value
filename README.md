# hydro-pumping-value

Study on adding pumping capacity to existing reservoir hydropower and its value for the power system, based on PyPSA-Eur.

The model code lives in the submodule `pypsa-eur`, a fork of [PyPSA-Eur](https://github.com/PyPSA/pypsa-eur) with the `hydro_pumping` feature (branch `hydro-pumping`, see [grojo01/pypsa-eur#1](https://github.com/grojo01/pypsa-eur/issues/1)). This repository holds what is specific to the study: run configs, job scripts, analysis notebooks, key results and the report. Work is tracked in the issues of this repository.

## Structure

- `configs/` run configs and scenario files, one folder per experiment
- `jobs/` SLURM job scripts
- `scripts/` scripts that work on the networks of the workflow, run from `pypsa-eur/`
- `notebooks/` analysis notebooks
- `results/` small result tables and figures exported by the notebooks (no network files)
- `report/` report and notes
- `pypsa-eur/` PyPSA-Eur fork as git submodule

## Setup

```sh
git clone --recurse-submodules https://github.com/grojo01/hydro-pumping-value
cd hydro-pumping-value/pypsa-eur
pixi install
```

Input data is downloaded by the workflow into `pypsa-eur/data/` on the first run (about 7 GB for Europe, mostly the weather cutout).

## Running

Snakemake runs inside the submodule, so config paths are relative to it:

```sh
cd pypsa-eur
pixi run snakemake solve_networks --configfile ../configs/<experiment>/<config>.yaml -n
```

On the cluster, submit the job scripts from `jobs/`, e.g. `cd jobs && sbatch <experiment>.sh`. Solved networks end up in `pypsa-eur/results/<run>/`; the notebooks read them from there and export key numbers to `results/`.
