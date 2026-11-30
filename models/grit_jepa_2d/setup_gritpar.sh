#!/usr/bin/env bash
# Route-A parity env: fresh conda env `gritpar` with the SAME torch as chemeleon
# (2.14.0+cu130) + torch_geometric + torch_scatter + opt_einsum + yacs.
# Parity runs are CPU-fp32, so fallback to CPU wheels is acceptable.
set -u
CONDA=~/miniforge3/bin/conda
PY=~/miniforge3/envs/gritpar/bin/python
LOG=/home/jackson/chemeleon-working/models/grit_jepa_2d/output/gritpar_setup.log
mkdir -p "$(dirname "$LOG")"

echo "== create env =="
$CONDA create -n gritpar python=3.11 -y >>"$LOG" 2>&1 || { echo "conda create FAILED"; exit 1; }

echo "== torch =="
$PY -m pip install torch==2.14.0 --index-url https://download.pytorch.org/whl/cu130 >>"$LOG" 2>&1 || { echo "torch install FAILED"; exit 2; }

echo "== pyg ecosystem =="
$PY -m pip install pyg -f https://data.pyg.org/whl/torch-2.14.0+cu130.html >>"$LOG" 2>&1
$PY -m pip install torch-geometric >>"$LOG" 2>&1 || { echo "pyg install FAILED"; exit 3; }
$PY -m pip install torch-scatter -f https://data.pyg.org/whl/torch-2.14.0+cu130.html >>"$LOG" 2>&1
if ! $PY -c "import torch_scatter" >>"$LOG" 2>&1; then
  echo "== torch_scatter cu130 wheel failed; trying CPU wheels =="
  $PY -m pip install torch-scatter -f https://data.pyg.org/whl/torch-2.14.0+cpu.html >>"$LOG" 2>&1
fi
if ! $PY -c "import torch_scatter" >>"$LOG" 2>&1; then
  echo "== torch_scatter pip wheel failed; trying source build (needs nvcc-free CPU build) =="
  $PY -m pip install torch-scatter >>"$LOG" 2>&1
fi
$PY -m pip install opt_einsum yacs >>"$LOG" 2>&1 || { echo "aux install FAILED"; exit 4; }

echo "== verify =="
$PY - <<'EOF'
import torch, torch_geometric, opt_einsum, yacs
import torch_scatter
print("torch", torch.__version__)
print("pyg", torch_geometric.__version__)
print("torch_scatter", torch_scatter.__version__)
from torch_geometric.graphgym.register import act_dict
print("act_dict OK")
EOF
echo "GRITPAR_SETUP_DONE"
