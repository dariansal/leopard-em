#!/bin/bash
#SBATCH --job-name=leopard
#SBATCH --time=03:00:00
#SBATCH --partition=gpu-common
#SBATCH --mem=32G
#SBATCH --cpus-per-task=8
#SBATCH --output=outputs/tests/out-%A.log
#SBATCH --error=outputs/tests/out-%A.log

# Load Conda
source /opt/apps/rhel9/Anaconda3-2024.02/etc/profile.d/conda.sh
conda activate Leapord

python -u mip.py