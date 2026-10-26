#!/bin/bash
#SBATCH --job-name=hp_verify
#SBATCH --partition=edu
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=03:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Verification #1, overnight 2050: core checks (9 runs), then the re-dispatch
# smoke tests (4 runs). Both use the preprocessed Alps network in the shared
# resources; configs in configs/verification/.
cd /workdir/bt713593/hydro-pumping-value/workflows/pypsa-eur
CFG=../../configs/verification
pixi run snakemake solve_networks \
    --configfile $CFG/base.yaml $CFG/core.yaml \
    --cores $SLURM_CPUS_PER_TASK \
    --latency-wait 60 \
    --rerun-incomplete \
    --keep-going
pixi run snakemake solve_operations_networks \
    --configfile $CFG/base.yaml $CFG/operations.yaml \
    --cores $SLURM_CPUS_PER_TASK \
    --latency-wait 60 \
    --rerun-incomplete \
    --keep-going
