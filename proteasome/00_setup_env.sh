#!/usr/bin/env bash
set -euo pipefail

BASE=/work/ngs11/562/leopard20s
PREFIX=/work/ngs11/562/miniconda3
mkdir -p "$BASE" "$BASE"/{data,configs,out,logs,tmp}

if [ ! -x "$PREFIX/bin/conda" ]; then
  cd /work/ngs11/562
  wget -q https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh -O miniconda.sh
  bash miniconda.sh -b -p "$PREFIX"
  rm -f miniconda.sh
fi

source "$PREFIX/etc/profile.d/conda.sh"
conda activate base
conda config --set env_prompt '({name})'

# Create Leopard env
if ! conda env list | grep -q '^leopard '; then
  conda create -y -n leopard python=3.11
fi
conda activate leopard

# Torch + Leopard-EM (+ ttsim3d)
# If your GPUs are CUDA 11.x, change 12.1 -> 11.8
conda install -y -c pytorch -c nvidia pytorch torchvision pytorch-cuda=12.1
pip install --upgrade leopard-em ttsim3d mrcfile pandas

python - <<'PY'
import torch, sys
print("Torch:", torch.__version__, "CUDA OK?", torch.cuda.is_available())
PY
