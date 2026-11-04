#!/bin/bash
#SBATCH --job-name=rolling_horizon_alps
#SBATCH --partition=edu
#SBATCH --cpus-per-task=16
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# grojo01/pypsa-eur#12 in the verification scope of #1: diagnostic slice
# solves on the existing rolling-horizon runs of the fork (model code
# c5d88296, the submodule), without `hydro_pumping` (StorageUnit hydro) and
# with it (store-link hydro). Gurobi threads 16 as in
# configs/verification/base.yaml.
cd /workdir/bt713593/hydro-pumping-value/workflows/pypsa-eur
for run in ops-ref-rh ops-x5000-rh; do
    pixi run python ../../jobs/rolling_horizon_diagnosis.py $run
done
