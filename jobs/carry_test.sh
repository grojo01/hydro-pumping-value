#!/bin/bash
#SBATCH --job-name=carry_test
#SBATCH --partition=normal
#SBATCH --account=vivaorg_18040237
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Test of the capacity carry-over (#19) on the Alps network: expansion in
# 2019, its capacities fixed in 2019 and 2022 with 0 and 5000 MW of pumps.
# Sized from the Alps verification (job 918139: 56:50 min, 19.6 GB peak,
# 7 solves of 6-9 min).
set -euo pipefail
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
C=../configs
BASE="$C/reference/base.yaml $C/carry-capacities/test.yaml"
SMK="pixi run --frozen snakemake --cores $SLURM_CPUS_PER_TASK --latency-wait 60 --rerun-incomplete"
FLEET=results/carry-test-2019/exp/networks/solved_2030.nc

$SMK compose_networks $FLEET --configfile $BASE $C/carry-capacities/test_2019.yaml
mkdir -p data/busmaps
cp resources/carry-test-2019/busmap_cluster_network.csv data/busmaps/simplified_12_osm.csv
$SMK compose_networks --configfile $BASE $C/carry-capacities/test_2022.yaml

for year in 2019 2022; do
    for run in x0 x5000; do
        pixi run --frozen python ../scripts/carry_capacities.py \
            --configfile $BASE $C/carry-capacities/test_$year.yaml \
            --run $run --fleet $FLEET
    done
done
