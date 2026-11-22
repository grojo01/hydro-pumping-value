#!/bin/bash
#SBATCH --job-name=test_elec
#SBATCH --partition=edu
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Installation check after moving the submodule to pypsa-eur/ and updating
# it to fork 4a6edf62: the electricity test run from the PyPSA-Eur docs
# (Belgium, HiGHS, objective checked against `check_objective`). Downloads
# costs v0.16.0, OSM 0.8 and powerplants 0.9.1 (small CSV files).
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
pixi run --frozen snakemake -call results/test-elec/networks/solved_2050.nc \
    --configfile config/test/config.electricity.yaml \
    --cores $SLURM_CPUS_PER_TASK \
    --latency-wait 60 \
    --rerun-incomplete
