#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# GRIT-JEPA-2D P3 full pretraining — JOINT arm, recipe A (ego views,
# p_recipe_b=0), bs 256, lr 1e-4 (Jackson's decision 2026-11-30 — NOT the
# D-MPNN arm's 4.84e-4; do not change), seed 42, 684k steps
# = 175.1M samples = data-matched to the Atom-JEPA 3D paper budget
# (1.364M x 128). fp16 + GradScaler(init_scale=4096) is the measured fast
# path on the Turing RTX 6000 (bf16 is emulated). ckpt every 100k steps ->
# encoder_step<N>.pt + latest.pt, reproducing the 7-ckpt grid P4 needs
# (100k..684k).
#
# P1 smoke (output/p1_smoke): 1.511 steps/s stable, 13.0 GB / 24 GB peak,
# loss 0.062 -> 0.0116, 0 inf-skips. Projected wall: 684000 / 1.511
# = 125.7 h ~= 5.24 days.
#
# Conventions (Jackson, non-negotiable):
#   * Idle-check the GPU FIRST — nvidia-smi must show ~700-900 MiB used with
#     no training compute-apps. If a job is running, DO NOT launch.
#   * mkdir -p $OUTDIR before the redirect; long output to a file, NEVER
#     `conda run ... | tee`.
#   * NVMe at /media/jackson/pciedisk hosts the corpus and unmounts on
#     headless reboot — the script hard-fails if the smiles file is missing.
#
# Launch (detached, survives logout/gateway restart):
#   cd ~/chemeleon-working/models/grit_jepa_2d
#   mkdir -p output/pretrain_grit_joint
#   setsid nohup bash scripts/run_pretrain_full.sh \
#     > output/pretrain_grit_joint/launch.out 2>&1 &
#
# Resume from a checkpoint (latest.pt is auto-found in $OUTDIR):
#   CKPT=/path/to/latest.pt OUTDIR=output/pretrain_grit_joint \
#     bash scripts/run_pretrain_full.sh --resume
# (the CKPT path is copied into $OUTDIR/latest.pt and --resume is added).
set -euo pipefail

MODEL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY=~/miniforge3/envs/chemeleon/bin/python
DATA=/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles
OUTDIR="${OUTDIR:-$MODEL_DIR/output/pretrain_grit_joint}"
CKPT="${CKPT:-}"

mkdir -p "$OUTDIR"

if [[ ! -f "$DATA" ]]; then
  echo "FATAL: corpus not found at $DATA (NVMe unmounted? remount via udisksctl)" >&2
  exit 1
fi

RESUME_ARGS=()
if [[ -n "$CKPT" ]]; then
  if [[ ! -f "$CKPT" ]]; then
    echo "FATAL: CKPT=$CKPT not found" >&2
    exit 1
  fi
  cp -f "$CKPT" "$OUTDIR/latest.pt"
  RESUME_ARGS+=(--resume)
  echo "== resuming from $CKPT (copied to $OUTDIR/latest.pt) =="
fi

echo "== GPU idle check (expect <= ~900 MiB used) =="
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv

exec "$PY" "$MODEL_DIR/gritjepa2d/train.py" \
  --arch grit \
  --data "$DATA" \
  --outdir "$OUTDIR" \
  --run-name grit_jointA_full \
  --steps 684000 \
  --batch-size 256 \
  --lr 1e-4 \
  --seed 42 \
  --dtype fp16 \
  --p-recipe-b 0.0 \
  --lambda-atom 1.0 \
  --lambda-sub 1.0 \
  --ckpt-every 100000 \
  --num-workers 8 \
  --ledger --ledger-source final --ledger-benchmark grit_jepa_2d/p3_pretrain_full \
  ${RESUME_ARGS[@]+"${RESUME_ARGS[@]}"} \
  "$@" \
  > "$OUTDIR/console.log" 2>&1
