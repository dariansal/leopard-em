#!/bin/bash
#SBATCH --account=h200ea
#SBATCH --job-name=LSU_refine
#SBATCH --time=3-00:00:00
#SBATCH --partition=h200ea
#SBATCH --gres=gpu:h200:1
#SBATCH --mem=32G
#SBATCH --cpus-per-task=6
#SBATCH --ntasks=1                     # RELION GPU runs usually 1 MPI rank + threads
#SBATCH --output=outputs/3d/out-%A-%a.log
#SBATCH --error=outputs/3d/out-%A-%a.log

# ================================================================
# Load RELION
# (Choose any version your system provides; 4.0.2 recommended)
# ================================================================
source /opt/apps/rhel9/Anaconda3-2024.02/etc/profile.d/conda.sh
conda activate Leapord
module load Relion/4.0.2

export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK}

cd "${SLURM_SUBMIT_DIR}"

# ================================================================
# USER INPUT
# ================================================================
COORD_STAR="2dtm_hits.star"  
REF_MAP="60S_1.06_bscale0.5.mrc"

ANGPIX=1.06               # adjust if needed
PARTICLE_DIAMETER=280     # Å
BOX_SIZE=360              # your extraction box size
SYMMETRY="C1"
INI_HIGH=40               # initial low-pass for reference

EXTRACT_DIR="Extract"
EXTRACT_OUT="${EXTRACT_DIR}/particles.star"

REFINE_DIR="Refine3D_LSU"
REFINE_ROOT="${REFINE_DIR}/run"

# ================================================================
# STEP 1 — Extract particles from 2DTM coordinate STAR
# ================================================================
mkdir -p "${EXTRACT_DIR}"

echo "=== EXTRACTING PARTICLES ==="

srun relion_preprocess \
    --i "${COORD_STAR}" \
    --coord_star \
    --extract \
    --extract_size ${BOX_SIZE} \
    --bg_radius $((BOX_SIZE/2 - 20)) \
    --angpix ${ANGPIX} \
    --norm \
    --invert_contrast \
    --o "${EXTRACT_DIR}/" \
    --do_extract

# After this step, RELION writes Extract/particles.star

# ================================================================
# STEP 2 — 3D AUTOREFINE
# ================================================================
mkdir -p "${REFINE_DIR}"

echo "=== RUNNING 3D AUTO-REFINE ==="

srun relion_refine \
    --o "${REFINE_ROOT}" \
    --i "${EXTRACT_OUT}" \
    --ref "${REF_MAP}" \
    --firstiter_cc \
    --ini_high ${INI_HIGH} \
    --ctf \
    --auto_refine \
    --particle_diameter ${PARTICLE_DIAMETER} \
    --angpix ${ANGPIX} \
    --sym ${SYMMETRY} \
    --healpix_order 3 \
    --offset_range 5 \
    --offset_step 2 \
    --tau2_fudge 4 \
    --j ${SLURM_CPUS_PER_TASK} \
    --gpu

echo "=== DONE ==="
