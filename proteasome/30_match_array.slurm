#!/usr/bin/env bash
#SBATCH -J 20S_match
#SBATCH --partition=dhvi-gpu,gpu-common,scavenger-gpu
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 24:00:00
#SBATCH -o logs/%x.%A_%a.out
#SBATCH -e logs/%x.%A_%a.err
#SBATCH --array=1-28
#SBATCH --chdir=/work/ngs11/562/leopard20s

set -euo pipefail

#########################
# Conda env
#########################
source /work/ngs11/562/miniconda3/etc/profile.d/conda.sh
conda activate leopard

#########################
# RUNTIME ENV (LOCAL SCRATCH)
#########################
export OMP_NUM_THREADS=1

SCRATCH_ROOT="/scratch/${USER}/leopard/${SLURM_JOB_ID:-$$}"
if [[ ! -d /scratch ]]; then
  SCRATCH_ROOT="/tmp/${USER}/leopard/${SLURM_JOB_ID:-$$}"
fi
mkdir -p "${SCRATCH_ROOT}"/{tmp,cache,triton,ti,compute}

export TMPDIR="${SCRATCH_ROOT}/tmp"
export XDG_CACHE_HOME="${SCRATCH_ROOT}/cache"
export TRITON_CACHE_DIR="${SCRATCH_ROOT}/triton"
export TORCHINDUCTOR_CACHE_DIR="${SCRATCH_ROOT}/ti"
export CUDA_CACHE_PATH="${SCRATCH_ROOT}/compute"

# If kernels still fail to compile, uncomment to disable JIT compilers:
# export TORCHDYNAMO_DISABLE=1
# export TORCHINDUCTOR_DISABLE=1
# export TORCH_COMPILE_DISABLE=1

#########################
# Directories
#########################
mkdir -p /work/ngs11/562/leopard20s/{tmp,out/match,configs,scripts,logs}

# --- microlist (one absolute path per line) ---
# e.g. each line like:
# /work/ngs11/562/leopard20s/data/Micrographs/24_Mar11_13.30.44_1_0.mrc
MICROLIST=data/microlist.txt
if [[ ! -s "$MICROLIST" ]]; then
  echo "microlist is missing or empty: $MICROLIST"; exit 1
fi

# Robust 1-based indexing from SLURM_ARRAY_TASK_ID
mapfile -t FILES < "$MICROLIST"
IDX=$((SLURM_ARRAY_TASK_ID - 1))
if (( IDX < 0 || IDX >= ${#FILES[@]} )); then
  echo "No micrograph at index ${SLURM_ARRAY_TASK_ID}; microlist has ${#FILES[@]} entries"
  exit 0
fi
MICRO="${FILES[$IDX]}"

# Per-image outputs
STEM=$(basename "${MICRO%.*}")
OUTDIR="out/match/${STEM}"
mkdir -p "$OUTDIR"

#########################
# Build YAML for this micrograph
#########################
cat > "configs/match_${STEM}.yaml" <<EOF
template_volume_path: /work/ngs11/562/leopard20s/data/20S_1RYP_1p059A_384.mrc
micrograph_path:      ${MICRO}

match_template_result:
  allow_file_overwrite: true
  mip_path:                  /work/ngs11/562/leopard20s/${OUTDIR}/${STEM}_mip.mrc
  scaled_mip_path:           /work/ngs11/562/leopard20s/${OUTDIR}/${STEM}_mip_scaled.mrc
  orientation_psi_path:      /work/ngs11/562/leopard20s/${OUTDIR}/${STEM}_orient_psi.mrc
  orientation_theta_path:    /work/ngs11/562/leopard20s/${OUTDIR}/${STEM}_orient_theta.mrc
  orientation_phi_path:      /work/ngs11/562/leopard20s/${OUTDIR}/${STEM}_orient_phi.mrc
  relative_defocus_path:     /work/ngs11/562/leopard20s/${OUTDIR}/${STEM}_rel_defocus.mrc
  correlation_average_path:  /work/ngs11/562/leopard20s/${OUTDIR}/${STEM}_corr_avg.mrc
  correlation_variance_path: /work/ngs11/562/leopard20s/${OUTDIR}/${STEM}_corr_var.mrc

optics_group:
  label: ${STEM}
  voltage: 300.0
  pixel_size: 1.059
  defocus_u: 5200.0
  defocus_v: 4950.0
  astigmatism_angle: 25.0
  spherical_aberration: 2.7
  amplitude_contrast_ratio: 0.07
  ctf_B_factor: 0.0

defocus_search_config:
  enabled: true
  defocus_min: -1200.0
  defocus_max:  1200.0
  defocus_step: 200.0

orientation_search_config:
  base_grid_method: uniform
  psi_step:   1.5
  theta_step: 2.5

preprocessing_filters:
  whitening_filter:
    enabled: true
    do_power_spectrum: true
    max_freq: 0.35
    num_freq_bins: null

computational_config:
  gpu_ids: [0]
  num_cpus: 8
EOF

#########################
# Python runner
#########################
cat > "scripts/run_match_${STEM}.py" <<'PY'
import os, multiprocessing as mp
mp.set_start_method("fork", force=True)  # safer on HPC linux

from leopard_em.pydantic_models.managers import MatchTemplateManager

def main():
    stem = os.environ["STEM"]
    cfg  = f"configs/match_{stem}.yaml"
    out  = f"out/match/{stem}/{stem}_peaks.csv"

    mt = MatchTemplateManager.from_yaml(cfg)
    batch = int(os.environ.get("ORIENTATION_BATCH_SIZE", "1"))
    mt.run_match_template(orientation_batch_size=batch, do_result_export=True)

    df = mt.results_to_dataframe(locate_peaks_kwargs={"false_positives": 1.0})
    df.to_csv(out, index=False)
    print("Wrote", out)

if __name__ == "__main__":
    main()
PY

export STEM="${STEM}"

# Set a higher default orientation batch size, but allow override via sbatch --export
export ORIENTATION_BATCH_SIZE="${ORIENTATION_BATCH_SIZE:-2}"

python "scripts/run_match_${STEM}.py"
