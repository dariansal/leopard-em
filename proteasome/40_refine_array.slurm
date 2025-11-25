#!/usr/bin/env bash
#SBATCH -J 20S_refine_one
#SBATCH --partition=dhvi-gpu,gpu-common,scavenger-gpu
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 12:00:00
#SBATCH -o logs/%x.%j.out
#SBATCH -e logs/%x.%j.err
#SBATCH --chdir=/work/ngs11/562/leopard20s

set -euo pipefail

# -------- env --------
source /work/ngs11/562/miniconda3/etc/profile.d/conda.sh
conda activate leopard
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1

# node-local caches to avoid Triton/NFS cleanup races
SCRATCH_ROOT="/scratch/${USER}/leopard/${SLURM_JOB_ID:-$$}"
[[ -d /scratch ]] || SCRATCH_ROOT="/tmp/${USER}/leopard/${SLURM_JOB_ID:-$$}"
mkdir -p "${SCRATCH_ROOT}"/{tmp,cache,triton,ti,compute}
export TMPDIR="${SCRATCH_ROOT}/tmp"
export XDG_CACHE_HOME="${SCRATCH_ROOT}/cache"
export TRITON_CACHE_DIR="${SCRATCH_ROOT}/triton"
export TORCHINDUCTOR_CACHE_DIR="${SCRATCH_ROOT}/ti"
export CUDA_CACHE_PATH="${SCRATCH_ROOT}/compute"

mkdir -p logs configs out/refine out/match scripts

# -------- inputs --------
STEM="xenon_131_000_0.0_DWS"   # <- change if refining a different micrograph
export STEM

TEMPLATE="data/20S_1RYP_1p059A_384.mrc"
MATCH_YAML="configs/match_${STEM}.yaml"
OUT_MATCH="out/match/${STEM}"
PEAKS_CSV="${OUT_MATCH}/${STEM}_peaks.csv"

[[ -s "${TEMPLATE}"    ]] || { echo "Missing template ${TEMPLATE}"; exit 2; }
[[ -s "${MATCH_YAML}"  ]] || { echo "Missing match YAML ${MATCH_YAML}"; exit 2; }
[[ -s "${PEAKS_CSV}"   ]] || { echo "Missing peaks CSV ${PEAKS_CSV}"; exit 2; }

# -------- build ParticleStack CSV from peaks --------
OUTDIR="out/refine/${STEM}"
mkdir -p "${OUTDIR}"
PARTICLES_DF="${OUTDIR}/${STEM}_particles.csv"

python - <<'PY'
import os, yaml, pandas as pd, sys

stem = os.environ["STEM"]
match_yaml = f"configs/match_{stem}.yaml"
peaks_csv  = f"out/match/{stem}/{stem}_peaks.csv"
out_csv    = f"out/refine/{stem}/{stem}_particles.csv"

with open(match_yaml, "r") as f:
    cfg = yaml.safe_load(f)

micrograph_path = cfg["micrograph_path"]
template_path   = cfg["template_volume_path"]

base = f"out/match/{stem}/{stem}"
paths = {
    "mip_path":                  base + "_mip.mrc",
    "scaled_mip_path":           base + "_mip_scaled.mrc",
    "psi_path":                  base + "_orient_psi.mrc",
    "theta_path":                base + "_orient_theta.mrc",
    "phi_path":                  base + "_orient_phi.mrc",
    "defocus_path":              base + "_rel_defocus.mrc",
    "correlation_average_path":  base + "_corr_avg.mrc",
    "correlation_variance_path": base + "_corr_var.mrc",
}

df = pd.read_csv(peaks_csv)

required = ["pos_x","pos_y","psi","theta","phi","relative_defocus"]
for col in required:
    if col not in df.columns:
        sys.exit(f"ERROR: peaks CSV missing required column '{col}'")

# backfill optics fields from YAML if peaks CSV lacks them
og = cfg.get("optics_group", {})
for k in ["pixel_size","voltage","spherical_aberration","amplitude_contrast_ratio",
          "phase_shift","ctf_B_factor","defocus_u","defocus_v","astigmatism_angle"]:
    if k not in df.columns:
        df[k] = og.get(k, None)

df["micrograph_path"] = micrograph_path
df["template_path"]   = template_path
for col, p in paths.items():
    df[col] = p

df.to_csv(out_csv, index=False)
print(f"Wrote ParticleStack CSV: {out_csv} (rows={len(df)})")
PY

# -------- write refine YAML (schema-compliant) --------
REFINE_YAML="configs/refine_${STEM}.yaml"
cat > "${REFINE_YAML}" <<YAML
template_volume_path: ${TEMPLATE}

particle_stack:
  df_path: ${PARTICLES_DF}
  extracted_box_size: [518, 518]
  original_template_size: [384, 384]

orientation_refinement_config:
  enabled: true
  base_grid_method: uniform
  psi_step_coarse:   1.5
  psi_step_fine:     0.10
  theta_step_coarse: 2.5
  theta_step_fine:   0.20
  phi_step_coarse:   2.5
  phi_step_fine:     0.20

defocus_refinement_config:
  enabled: true
  defocus_min: -100.0
  defocus_max:  100.0
  defocus_step:  20.0

pixel_size_refinement_config:
  enabled: false
  pixel_size_min: 0.0
  pixel_size_max: 0.0
  pixel_size_step: 0.001   # must be > 0.0 even if disabled

preprocessing_filters:
  whitening_filter:
    enabled: true
    do_power_spectrum: true
    max_freq: 0.5
    num_freq_bins: null
  bandpass_filter:
    enabled: false
  phase_randomization_filter:
    enabled: false
  arbitrary_curve_filter:
    enabled: false

computational_config:
  gpu_ids: [0]
  num_cpus: 8
  backend: batched
YAML

echo "Refine YAML written: ${REFINE_YAML}"

# -------- write a real Python driver (no STDIN) --------
DRIVER="scripts/run_refine_${STEM}.py"
cat > "${DRIVER}" <<'PY'
import os
from leopard_em.pydantic_models.managers import RefineTemplateManager

def main():
    stem = os.environ["STEM"]
    refine_yaml = f"configs/refine_{stem}.yaml"
    out_csv     = f"out/refine/{stem}/{stem}_refined_peaks.csv"
    batch       = int(os.environ.get("CORR_BATCH_SIZE","32"))

    rt = RefineTemplateManager.from_yaml(refine_yaml)
    rt.run_refine_template(
        output_dataframe_path=out_csv,
        correlation_batch_size=batch
    )
    print(f"Wrote refined CSV: {out_csv}")

if __name__ == "__main__":
    # Ensure spawn-safe entrypoint for multiprocessing
    main()
PY

# -------- run it --------
export CORR_BATCH_SIZE="${CORR_BATCH_SIZE:-32}"
python "${DRIVER}"

echo "Refine complete for ${STEM}"
