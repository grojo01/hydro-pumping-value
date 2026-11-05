#!/bin/bash
#SBATCH --job-name=rolling_horizon_test
#SBATCH --partition=edu
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# grojo01/pypsa-eur#12 on upstream PyPSA-Eur (worktree of the fix branch at
# upstream master): the test config config/test/config.electricity.yaml over
# one week (job 850934 with week.yaml, now replaced by
# config/test/config.rolling-horizon.yaml in the fork), and over one year
# with CO2 limit 0 and above 0 (configs/rolling-horizon/). Environment of
# the submodule (same pixi.lock).
# Overnight solve and rolling-horizon operation-solve, then the diagnostic
# slice solves.
cd /workdir/bt713593/pypsa-eur-rolling-horizon
PIXI="pixi run --manifest-path /workdir/bt713593/hydro-pumping-value/workflows/pypsa-eur/pixi.toml"
CFG=/workdir/bt713593/hydro-pumping-value/configs/rolling-horizon
for run in year-co2-0 year-co2-cap; do
    $PIXI snakemake solve_operations_networks \
        --configfile config/test/config.electricity.yaml $CFG/$run.yaml \
        --cores $SLURM_CPUS_PER_TASK \
        --latency-wait 60 \
        --rerun-incomplete \
        --keep-going
    $PIXI python /workdir/bt713593/hydro-pumping-value/jobs/rolling_horizon_diagnosis.py rh-$run
done
