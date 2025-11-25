#!/bin/bash
#SBATCH --account=h200ea
#SBATCH --job-name=leopard
#SBATCH --time=3-00:00:00
#SBATCH --partition=h200ea
#SBATCH --gres=gpu:h200:1
#SBATCH --mem=32G
#SBATCH --cpus-per-task=6
#SBATCH --array=12-16
#SBATCH --output=outputs/synthase_tests/out-%A-%a.log
#SBATCH --error=outputs/synthase_tests/out-%A-%a.log

# Load Conda
source /opt/apps/rhel9/Anaconda3-2024.02/etc/profile.d/conda.sh
conda activate Leapord

# Use SLURM array index as micrograph number
MICRO_NUM=${SLURM_ARRAY_TASK_ID}
export MICRO_NUM   # so envsubst can see it

# Paths for YAML template and per-job YAML
TEMPLATE_YAML="config/synthase-template.yaml"
JOB_YAML="config/synthase-${MICRO_NUM}.yaml"

# Create a job-specific YAML by substituting ${MICRO_NUM} in the template
envsubst < "${TEMPLATE_YAML}" > "${JOB_YAML}"

# Run your Python script
python -u synthasematch.py --micrograph_num "${MICRO_NUM}"
