#!/bin/bash
#SBATCH --account=h200ea
#SBATCH --job-name=arxiv
#SBATCH --time=3-00:00:00
#SBATCH --partition=h200ea
#SBATCH --gres=gpu:h200:1
#SBATCH --mem=32G
#SBATCH --cpus-per-task=6
#SBATCH --output=outputs/test/out-%A.log
#SBATCH --error=outputs/test/out-%A.log

# Load Conda
source /opt/apps/rhel9/Anaconda3-2024.02/etc/profile.d/conda.sh
conda activate Leapord

# Use SLURM_ARRAY_TASK_ID to index the array of seeds
#768 swe batch size with Flatten=False L=128, 6000 with Flatten=True and L=16;
python -u constrainedmatchtemp.py --batch-size 55