#!/bin/bash
#SBATCH --job-name=update_tests
#SBATCH --partition=edu
#SBATCH --account=posix_stud
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Integration tests of fork commit 69cfec5f (hydro-pumping merged with
# upstream v2026.11.1): the electricity test (objective checked against
# `check_objective`) and the rolling-horizon operation-solve, as in
# `pixi run integration-tests`. test_elec took 1.5 min and 5.4 GB.
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
pixi run --frozen snakemake -call \
    --configfile config/test/config.electricity.yaml \
    --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete &&
pixi run --frozen snakemake -call solve_operations_networks \
    --configfile config/test/config.rolling-horizon.yaml \
    --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete
