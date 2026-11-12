#!/bin/bash
#SBATCH --job-name=<name>
#SBATCH --partition=edu
#SBATCH --account=posix_stud
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Template: copy to jobs/<experiment>.sh, set the job name, size the
# resources from `sacct` of comparable runs and set solver threads in the
# run config to --cpus-per-task.
cd /workdir/bt713593/hydro-pumping-value/workflows/pypsa-eur
pixi run snakemake solve_networks \
    --configfile ../../configs/<experiment>/<config>.yaml \
    --cores $SLURM_CPUS_PER_TASK \
    --latency-wait 60 \
    --rerun-incomplete \
    --keep-going
