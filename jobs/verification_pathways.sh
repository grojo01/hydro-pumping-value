#!/bin/bash
#SBATCH --job-name=hp_verify_pathways
#SBATCH --partition=edu
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Verification #1: smoke tests for `foresight: myopic` (2 runs) and
# `foresight: perfect` (1 run) over 2030, 2040, 2050. Submit after
# verification.sh with --dependency=afterany, so both do not write the
# shared resources at the same time.
cd /workdir/bt713593/hydro-pumping-value/workflows/pypsa-eur
CFG=../../configs/verification
for EXP in myopic perfect; do
    pixi run snakemake solve_networks \
        --configfile $CFG/base.yaml $CFG/$EXP.yaml \
        --cores $SLURM_CPUS_PER_TASK \
        --latency-wait 60 \
        --rerun-incomplete \
        --keep-going
done
