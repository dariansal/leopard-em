#!/usr/bin/env bash
#SBATCH -J mip_surface
#SBATCH --partition=scavenger
#SBATCH -c 2
#SBATCH --mem=8G
#SBATCH -t 00:20:00
#SBATCH -o logs/mip_surface.%A_%a.out
#SBATCH -e logs/mip_surface.%A_%a.err
#SBATCH --chdir=/work/ngs11/562
#SBATCH --array=1-16

set -euo pipefail

########################################
# User settings — change this
########################################
PARENT_DIR="/work/ngs11/562/leopard20s/out/match_theta_defocus_sweep"

########################################
# Env
########################################
source /work/ngs11/562/miniconda3/etc/profile.d/conda.sh
conda activate leopard

########################################
# Build list of MIPs (no scaled)
########################################
TMP_LIST="mip_list_${SLURM_JOB_ID:-$$}.txt"

# Only collect original MIPs: *_mip.mrc but NOT *_mip_scaled.mrc
find "$PARENT_DIR" -type f -name "*_mip.mrc" ! -name "*_mip_scaled.mrc" | sort > "$TMP_LIST"

# Count them
TOTAL=$(wc -l < "$TMP_LIST")

if [[ ${SLURM_ARRAY_TASK_ID:-0} -eq 0 ]]; then
    echo "Found $TOTAL MIP files. Re-submit with: "
    echo "   --array=1-$TOTAL"
    exit 1
fi

########################################
# Pick MIP for this array job
########################################
MIP=$(sed -n "${SLURM_ARRAY_TASK_ID}p" "$TMP_LIST")

echo "Processing: $MIP"

########################################
# Run script
########################################
python 3d.py "$MIP" --max-size 512

echo "Done."
