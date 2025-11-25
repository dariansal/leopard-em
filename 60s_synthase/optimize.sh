#!/bin/bash
#SBATCH --account=h200ea
#SBATCH --job-name=leopard
#SBATCH --time=3-00:00:00
#SBATCH --partition=h200ea
#SBATCH --gres=gpu:h200:1
#SBATCH --mem=32G
#SBATCH --cpus-per-task=6
#SBATCH --output=outputs/test/out-%A-%a.log
#SBATCH --error=outputs/test/out-%A-%a.log

# Load Conda
source /opt/apps/rhel9/Anaconda3-2024.02/etc/profile.d/conda.sh
conda activate Leapord

python -u optimize_template.py