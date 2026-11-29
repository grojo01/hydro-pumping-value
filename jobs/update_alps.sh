#!/bin/bash
#SBATCH --job-name=update_alps
#SBATCH --partition=edu
#SBATCH --account=posix_stud
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# hydro_pumping on fork commit 69cfec5f (upstream v2026.11.1), Alps setup
# with preprocessing, 3 runs. The verification on this setup took 1:49 h
# for 9 runs at 16 cores with 19.8 GB peak.
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
pixi run --frozen snakemake solve_networks \
    --configfile ../configs/update-v2026.11.1/alps.yaml \
    --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete --keep-going
