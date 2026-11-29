#!/bin/bash
#SBATCH --job-name=update_alps_4a6edf62
#SBATCH --partition=edu
#SBATCH --account=posix_stud
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=01:30:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# The runs of update_alps.sh on fork commit 4a6edf62 (before the update to
# v2026.11.1), in the worktree /workdir/bt713593/pypsa-eur-4a6edf62 with
# its own pixi environment and resources/. The downloaded data/ folders
# link to the submodule. update_alps.sh took 23 min and 20.8 GB.
CFG=/workdir/bt713593/hydro-pumping-value/configs/update-v2026.11.1
cd /workdir/bt713593/pypsa-eur-4a6edf62
pixi run --frozen snakemake solve_networks \
    --configfile $CFG/alps.yaml $CFG/alps_4a6edf62.yaml \
    --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete --keep-going
