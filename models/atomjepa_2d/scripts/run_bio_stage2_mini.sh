#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# Chemprop-JEPA-BIO stage-2 MINI gate run — 100k-mol head of train.smiles,
# bs 256, fp16, seed 42, LR = 7e-5*sqrt(256/32) = 1.9799e-4 (train2.py
# stage2_lr, --lr 0 computes exactly this). Head subset uses the dataset's
# --smiles-limit (finite stream, shuffle off for the head, line i = label
# row i; label guard allows smiles shorter than labels).
#
# STEPS/seed/budget follow the PRE-REGISTERED gate in train2.py:
# "bio-mini (100k mols, 5000 steps, seed 42) vs the ego-684k baseline" —
# fixed, no gate-tuning after results.
#
# Pre-registered gate (train2.py docstring): bio-mini vs the ego-684k
# baseline ckpt on the frozen proxy family via scripts/finetune_proxy.sh.
# See BIO_RUNBOOK.md for the ladder + projected runtimes.
#
# Launch (detached, survives shell exit):
#   cd <worktree>/models/atomjepa_2d
#   setsid nohup scripts/run_bio_stage2_mini.sh \
#     > output/pretrain_bio_mini/console.log 2>&1 &
#   tail -f output/pretrain_bio_mini/train_log.txt
# Resume after a crash: RESTART=1 scripts/run_bio_stage2_mini.sh (same path)
set -euo pipefail

cd "$(dirname "$0")/.."   # models/atomjepa_2d

source ~/miniforge3/etc/profile.d/conda.sh

OUTDIR=${OUTDIR:-output/pretrain_bio_mini}
mkdir -p "$OUTDIR"

# hard GPU pin: exactly one visible GPU (the campaign's shared RTX 6000)
export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}

STEPS=${STEPS:-5000}           # pre-registered mini gate budget (train2.py)
SMILES_LIMIT=${SMILES_LIMIT:-100000}
CKPT_EVERY=${CKPT_EVERY:-5000}
EVAL_EVERY=${EVAL_EVERY:-1000}
VAL_LIMIT=${VAL_LIMIT:-20000}

RESUME_FLAGS=()
if [ "${RESTART:-0}" = "1" ]; then RESUME_FLAGS=(--resume); fi

exec conda run -n chemeleon --no-capture-output python -m atomjepa2d.train2 \
  --outdir "$OUTDIR" \
  --run-name bio2d_stage2_mini \
  --steps "$STEPS" \
  --smiles-limit "$SMILES_LIMIT" \
  --batch-size 256 \
  --lr 0 \
  --num-workers 8 \
  --seed 42 \
  --dtype fp16 \
  --sup-weight 10.0 \
  --num-tasks 1089 \
  --predictor-warmup-steps 1000 \
  --encoder-ckpt /home/jwburns/model-development/chemeleon/models/atomjepa_2d/output/pretrain_joint/encoder_step684000.pt \
  --state-ckpt /home/jwburns/model-development/chemeleon/models/atomjepa_2d/output/pretrain_joint/latest.pt \
  --ckpt-every "$CKPT_EVERY" \
  --eval-every "$EVAL_EVERY" \
  --val-limit "$VAL_LIMIT" \
  --metric-every 4000 \
  "${RESUME_FLAGS[@]}" \
  "$@"   # extra flags, e.g. --resume
