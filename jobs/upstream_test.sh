#!/bin/bash
#SBATCH --job-name=upstream_test
#SBATCH --partition=edu
#SBATCH --cpus-per-task=48
#SBATCH --mem=96G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Test of hydro_pumping on the updated upstream (#14), Europe-wide, 3 runs.
# Job 891516 did the preprocessing in 12 min at 28 GB peak and timed out
# in the crossover of ut-off (barrier 4.5 min). solve_network reserves
# 128 GB per run by default, so only one solve ran at a time; 30 GB each
# lets the 3 solves run in parallel at 16 threads each.
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
pixi run --frozen snakemake solve_networks \
    --configfile ../configs/upstream-test/europe.yaml \
    --cores $SLURM_CPUS_PER_TASK \
    --resources mem_mb=90000 \
    --set-resources solve_network:mem_mb=30000 \
    --latency-wait 60 \
    --rerun-incomplete \
    --keep-going
