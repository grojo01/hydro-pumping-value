#!/bin/bash
#SBATCH --job-name=reference_test_duals
#SBATCH --partition=normal
#SBATCH --account=vivaorg_18040237
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Solves rt-co2-130-x20000 of the reference test (#18) again with
# `assign_all_duals` under `solving: options`; in job 921053 the key sat
# one level too high and was ignored. Only this run needs the shadow
# prices of the pump dispatch.
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
pixi run --frozen snakemake results/rt-co2-130-x20000/networks/solved_2030.nc \
    --configfile ../configs/reference/base.yaml ../configs/reference/test.yaml \
    --forcerun solve_network \
    --rerun-triggers mtime \
    --cores $SLURM_CPUS_PER_TASK \
    --latency-wait 60 \
    --rerun-incomplete
