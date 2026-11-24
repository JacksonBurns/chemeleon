#!/usr/bin/env bash
# Atom-JEPA-2D full benchmark sweep — frozen config (phase D validated).
# ckpt: encoder_step684000.pt (best mean rank 2.00 on ckpt-axis pass).
# Requires the GPU queue (pretrains) to be drained; gates on headroom.
set -euo pipefail
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh

CKPT="${CKPT:-output/pretrain_joint/encoder_step684000.pt}"
SEEDS="${SEEDS:-42 117 709 1701 9001}"
OUT="${OUT:-output/sweep_joint_full}"

python - <<'EOF'
import subprocess, sys
r = subprocess.run(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],capture_output=True,text=True)
if int(r.stdout.strip().split("\n")[0]) > 4000:
    sys.exit("GPU busy — sweep waits")
EOF

exec conda run -n chemeleon --no-capture-output python scripts/run_finetune_sweep.py \
  --impl pretrained --ckpt "$CKPT" --seeds $SEEDS \
  --benchmarks all --out "$OUT" --sweep-tag joint_full \
  --config atomjepa2d_sweep_config.yaml
