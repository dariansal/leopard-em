#!/usr/bin/env bash
#SBATCH -J plot_150_scatter
#SBATCH --partition=scavenger
#SBATCH -c 2
#SBATCH --mem=8G
#SBATCH -t 01:00:00
#SBATCH -o logs/plot_150_scatter.%A.out
#SBATCH -e logs/plot_150_scatter.%A.err
#SBATCH --chdir=/work/ngs11/562

set -euo pipefail

# Activate your conda env (same as for Leopard)
source /work/ngs11/562/miniconda3/etc/profile.d/conda.sh
conda activate leopard

# Make sure logs dir exists (safe even if it already does)
mkdir -p logs

# Path to your Python script that loops over all subfolders
PY_SCRIPT="/work/ngs11/562/structure.py"

echo "Running plotting script: $PY_SCRIPT"
python "$PY_SCRIPT"

echo "Done."
