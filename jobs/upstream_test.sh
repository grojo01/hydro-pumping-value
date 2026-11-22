#!/bin/bash
#SBATCH --job-name=upstream_test
#SBATCH --partition=edu
#SBATCH --cpus-per-task=48
#SBATCH --mem=160G
#SBATCH --time=03:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Test of hydro_pumping on the updated upstream (#14), Europe-wide, 3 runs.
# Preprocessing from scratch (availability matrices and profiles for 34
# countries); the earlier Europe demo needed 25 GB peak in its partial
# preprocessing and 21 GB per solve (31 min at 16 threads). The 3 solves
# run in parallel at 16 threads each.
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
pixi run --frozen snakemake solve_networks \
    --configfile ../configs/upstream-test/europe.yaml \
    --cores $SLURM_CPUS_PER_TASK \
    --resources mem_mb=150000 \
    --latency-wait 60 \
    --rerun-incomplete \
    --keep-going
