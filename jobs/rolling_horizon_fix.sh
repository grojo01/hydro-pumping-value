#!/bin/bash
#SBATCH --job-name=rolling_horizon_fix
#SBATCH --partition=edu
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=00:45:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Test of the fix for grojo01/pypsa-eur#12 (branch fix-rolling-horizon).
# 1. Upstream master plus the fix: the new test config
#    config/test/config.rolling-horizon.yaml (HiGHS, 1 thread as in the
#    test config) and the year runs of the diagnosis (HiGHS, 16 threads).
# 2. The fix on top of the fork (local branch rh-alps-test): the
#    operation-solves of the verification of #1 on their solved networks
#    (Gurobi, 16 threads); only `solve_operations_network` runs.
PIXI="pixi run --manifest-path /workdir/bt713593/hydro-pumping-value/workflows/pypsa-eur/pixi.toml"
CFG=/workdir/bt713593/hydro-pumping-value/configs

cd /workdir/bt713593/pypsa-eur-rolling-horizon
$PIXI snakemake solve_operations_networks \
    --configfile config/test/config.rolling-horizon.yaml \
    --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete --keep-going
for run in year-co2-0 year-co2-cap; do
    $PIXI snakemake solve_operations_networks \
        --configfile config/test/config.electricity.yaml $CFG/rolling-horizon/$run.yaml \
        --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete --keep-going
done

cd /workdir/bt713593/pypsa-eur-rh-alps
$PIXI snakemake solve_operations_networks \
    --configfile $CFG/verification/base.yaml $CFG/verification/operations.yaml \
    $CFG/rolling-horizon/alps-worktree.yaml \
    --allowed-rules solve_operations_network solve_operations_networks \
    --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete --keep-going
