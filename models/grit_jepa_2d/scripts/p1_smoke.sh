#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# GRIT-JEPA-2D P1 GPU integration smoke: 500 steps @ bs 256, real Uni-Mol
# corpus stream, recipe A (ego), fp16+GradScaler, AdamW 1e-4, ckpt every
# 250, metrics every 100, ledgered.
#
# Conventions (Jackson, non-negotiable):
#   * Idle-check the GPU FIRST — nvidia-smi must show ~0-900 MiB used. If a
#     training job is running, DO NOT launch.
#   * mkdir -p $OUTDIR before the redirect; long output to a file, NEVER
#     `conda run ... | tee`.
#   * One GPU job at a time on this shared box.
set -euo pipefail

MODEL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY=~/miniforge3/envs/chemeleon/bin/python
OUT="$MODEL_DIR/output/p1_smoke"
mkdir -p "$OUT"

echo "== GPU idle check (expect <= ~900 MiB used) =="
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv

"$PY" "$MODEL_DIR/gritjepa2d/train.py" \
  --arch grit \
  --data /media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles \
  --outdir "$OUT" \
  --steps 500 \
  --batch-size 256 \
  --lr 1e-4 \
  --num-workers 6 \
  --seed 42 \
  --dtype fp16 \
  --p-recipe-b 0.0 \
  --lambda-atom 1.0 \
  --lambda-sub 1.0 \
  --ckpt-every 250 \
  --metric-every 100 \
  --ledger \
  > "$OUT/console.log" 2>&1

echo "== P1 smoke wrote $OUT/console.log =="
tail -n 30 "$OUT/console.log"
