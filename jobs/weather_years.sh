#!/bin/bash
#SBATCH --job-name=weather_years
#SBATCH --partition=normal
#SBATCH --account=vivaorg_18040237
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Wind and solar capacity factors and modelled inflow per country for the
# ten candidate weather years of #17 (jobs/weather_years.py). Needs the
# cutouts from jobs/download_cutouts.sh. A test with 2013 (job 918174) took
# 1:41 min and 11.5 GB; all ten years (job 918176) 12:46 min and 23.9 GB.
cd /workdir/bt713593/hydro-pumping-value/pypsa-eur
pixi run --frozen python ../jobs/weather_years.py
