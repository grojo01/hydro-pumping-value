#!/bin/bash
#SBATCH --job-name=landlocked
#SBATCH --partition=edu
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# grojo01/pypsa-eur#9: AT, CH, CZ without `hydro_pumping`, up to solve_network.
cd /workdir/bt713593/hydro-pumping-value/workflows/pypsa-eur
pixi run snakemake solve_networks \
    --configfile ../../configs/landlocked/landlocked.yaml \
    --cores $SLURM_CPUS_PER_TASK \
    --latency-wait 60 \
    --rerun-incomplete \
    --keep-going
