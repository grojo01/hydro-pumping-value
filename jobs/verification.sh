#!/bin/bash
#SBATCH --job-name=verification
#SBATCH --partition=normal
#SBATCH --account=vivaorg_18040237
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Verification of all `hydro_pumping` keys on the study version (#16):
# preprocessing of the Alps network and 7 solves. Job 918139 took 56:50
# min with 19.6 GB peak; each solve 6-9 min and up to 3.5 GB.
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
pixi run --frozen snakemake solve_networks \
    --configfile ../configs/verification/alps.yaml \
    --cores $SLURM_CPUS_PER_TASK \
    --latency-wait 60 \
    --rerun-incomplete \
    --keep-going
