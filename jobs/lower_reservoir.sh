#!/bin/bash
#SBATCH --job-name=lower_reservoir
#SBATCH --partition=edu
#SBATCH --cpus-per-task=16
#SBATCH --mem=16G
#SBATCH --time=02:30:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Verification of the lower reservoir (grojo01/pypsa-eur#18) on the
# preprocessed Alps network of #1 in the shared resources (solves of #1:
# about 9 min and 3 GB each at 16 threads).
# 1. New topology, submodule on branch hydro-pumping-with-lower-reservoir
#    (7 runs).
# 2. Old topology, worktree /workdir/bt713593/pypsa-eur-lr-old at fork
#    commit 253d2bf0 with data/, cutouts/ and resources/ linked to the
#    submodule (3 runs). Snakemake there sees the rules under another path
#    as changed code, so only mtime triggers a rerun, and only compose and
#    solve rules may run.
PIXI="pixi run --manifest-path /workdir/bt713593/hydro-pumping-value/workflows/pypsa-eur/pixi.toml"
CFG=/workdir/bt713593/hydro-pumping-value/configs

cd /workdir/bt713593/hydro-pumping-value/workflows/pypsa-eur
$PIXI snakemake solve_networks \
    --configfile $CFG/verification/base.yaml $CFG/lower-reservoir/new.yaml \
    --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete --keep-going

cd /workdir/bt713593/pypsa-eur-lr-old
$PIXI snakemake solve_networks \
    --configfile $CFG/verification/base.yaml $CFG/lower-reservoir/old.yaml \
    --rerun-triggers mtime \
    --allowed-rules process_cost_data compose_network solve_network solve_networks \
    --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete --keep-going
