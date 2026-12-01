#!/bin/bash
#SBATCH --job-name=reference_test
#SBATCH --partition=normal
#SBATCH --account=vivaorg_18040237
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Test of the reference setup (#18): Europe-wide preprocessing for 2019
# and 4 expansion solves. The Europe-wide test of #14 (40 nodes, 3 h,
# barrier without crossover) solved in 4-7 min with up to 11 GB; its
# preprocessing peaked at 25 GB (job 855736). Job 921053 took 32:50 min
# with 30.1 GB peak; solves 5-7 min with up to 11.5 GB each.
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
pixi run --frozen snakemake solve_networks \
    --configfile ../configs/reference/base.yaml ../configs/reference/test.yaml \
    --cores $SLURM_CPUS_PER_TASK \
    --latency-wait 60 \
    --rerun-incomplete \
    --keep-going
