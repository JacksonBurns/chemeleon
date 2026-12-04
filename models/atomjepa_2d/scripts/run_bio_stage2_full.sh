#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# Chemprop-JEPA-BIO stage-2 FULL run — 10 epochs over all 1,337,298 train
# mols (52,238 steps @ bs 256, drop_last), bs 256, fp16, seed 42,
# LR = 7e-5*sqrt(256/32) = 1.9799e-4 (frozen train2.py stage2_lr
# arithmetic; --lr 0 computes exactly this). Checkpoints every 5000 steps:
#   encoder_step<N>.pt (pure BondMessagePassing state_dict — strict-loads
#   into the phase-C driver, identity verified in tests/test_bio2d.py)
#   head_step<N>.pt    (supervised head + UW)
#   latest.pt          (full resumable state: optimizer/scaler/RNG/step)
# Launch ONLY after the mini gate PASSES (BIO_RUNBOOK.md).
#
# Launch (detached, survives shell exit):
#   cd <worktree>/models/atomjepa_2d
#   setsid nohup scripts/run_bio_stage2_full.sh \
#     > output/pretrain_bio_full/console.log 2>&1 &
#   tail -f output/pretrain_bio_full/train_log.txt
# Resume after a crash: RESTART=1 scripts/run_bio_stage2_full.sh (same path)
set -euo pipefail

cd "$(dirname "$0")/.."   # models/atomjepa_2d

source ~/miniforge3/etc/profile.d/conda.sh

OUTDIR=${OUTDIR:-output/pretrain_bio_full}
mkdir -p "$OUTDIR"

export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}

STEPS=${STEPS:-52238}         # 10 x floor(1,337,298/256) = 10 x 5223
CKPT_EVERY=${CKPT_EVERY:-5000}
EVAL_EVERY=${EVAL_EVERY:-1000}
VAL_LIMIT=${VAL_LIMIT:-20000}

RESUME_FLAGS=()
if [ "${RESTART:-0}" = "1" ]; then RESUME_FLAGS=(--resume); fi

exec conda run -n chemeleon --no-capture-output python -m atomjepa2d.train2 \
  --outdir "$OUTDIR" \
  --run-name bio2d_stage2_full \
  --steps "$STEPS" \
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
