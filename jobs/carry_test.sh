#!/bin/bash
#SBATCH --job-name=carry_test
#SBATCH --partition=normal
#SBATCH --account=vivaorg_18040237
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Test of the capacity carry-over (#19) on the Alps network: expansions in
# 2019 with 0 and 5000 MW of pumps, their fleets fixed through
# `electricity: fixed_capacities` in 2019 and 2022, and the clustering of
# 2022 without the busmap of 2019. Sized from the Alps verification (job
# 918139: 56:50 min, 19.6 GB peak, 7 solves of 6-9 min).
set -euo pipefail
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
C=../configs/carry-capacities
BASE="../configs/reference/base.yaml $C/test.yaml"
SMK="pixi run --frozen snakemake --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete"
R=results/carry-test-2019

$SMK $R/exp-x0/networks/solved_2030.nc $R/exp-x5000/networks/solved_2030.nc \
    --configfile $BASE $C/test_2019.yaml
for x in x0 x5000; do
    pixi run --frozen python ../scripts/export_fleet.py \
        $R/exp-$x/networks/solved_2030.nc ../results/carry-capacities/test_fleet_$x.csv
done
mkdir -p data/busmaps
cp resources/carry-test-2019/busmap_cluster_network.csv data/busmaps/simplified_12_osm.csv

$SMK solve_networks --configfile $BASE $C/test_2019.yaml
$SMK solve_networks --configfile $BASE $C/test_2022.yaml
$SMK resources/carry-test-2022-kmeans/busmap_cluster_network.csv \
    --configfile $BASE $C/test_2022.yaml $C/test_2022_kmeans.yaml
