#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# GRIT-BIO stage-2 FULL run — 10 epochs over all 1,337,298 train mols
# (52,238 steps @ bs 256, drop_last), bs 256, fp16, seed 42,
# LR = 7e-5*sqrt(256/32) = 1.9799e-4 (frozen train2_g.stage2_lr arithmetic;
# --lr 0 computes exactly this). Checkpoints every 5000 steps:
#   encoder_step<N>.pt (pure GRITEncoder state_dict — strict-loads into a
#     fresh GRITJEPA.encoder; the P3 resume convention, identity tested in
#     tests/test_bio_g.py)
#   head_step<N>.pt    (supervised head + UW + metadata)
#   latest.pt          (full resumable state: opt/scaler/RNG/step/head/uw)
# Launch ONLY after the MINI GATE PASSES (BIO_G_RUNBOOK.md) and the GRIT
# stage-1 pretrain is DONE (nvidia-smi shows no compute app).
#
# Launch (detached):
#   cd <worktree>/models/grit_jepa_2d
#   mkdir -p output/pretrain_bio_grit_full
#   setsid nohup scripts/run_bio_g_full.sh \
#     > output/pretrain_bio_grit_full/console.log 2>&1 &
#   tail -f output/pretrain_bio_grit_full/train_log.txt
# Resume after a crash: RESTART=1 scripts/run_bio_g_full.sh (same path)
set -euo pipefail

cd "$(dirname "$0")/.."   # models/grit_jepa_2d

source ~/miniforge3/etc/profile.d/conda.sh

OUTDIR=${OUTDIR:-output/pretrain_bio_grit_full}
mkdir -p "$OUTDIR"

export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}
export PYTORCH_CUDA_ALLOC_CONF=${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}

# P4-selected init (default: the 684k full-budget ckpt)
GRIT_STEP=${GRIT_STEP:-684000}
MAIN=/home/jackson/chemeleon-working/models/grit_jepa_2d/output/pretrain_grit_joint
ENC=${GRIT_CKPT:-$MAIN/encoder_step${GRIT_STEP}.pt}
STATE=${GRIT_STATE:-$MAIN/latest.pt}

STEPS=${STEPS:-52238}          # 10 x floor(1,337,298/256) = 10 x 5223
CKPT_EVERY=${CKPT_EVERY:-5000}
EVAL_EVERY=${EVAL_EVERY:-1000}
VAL_LIMIT=${VAL_LIMIT:-20000}

RESUME_FLAGS=()
if [ "${RESTART:-0}" = "1" ]; then RESUME_FLAGS=(--resume); fi

exec conda run -n chemeleon --no-capture-output python -m gritjepa2d.train2_g \
  --outdir "$OUTDIR" \
  --run-name bio_g_stage2_full \
  --steps "$STEPS" \
  --batch-size ${BATCH_SIZE:-256} \
  --lr 0 \
  --num-workers 8 \
  --seed 42 \
  --dtype fp16 \
  --sup-weight 10.0 \
  --grad-checkpoint \
  --num-tasks 1089 \
  --pool-heads 10 \
  --predictor-warmup-steps 1000 \
  --encoder-ckpt "$ENC" \
  --state-ckpt "$STATE" \
  --ckpt-every "$CKPT_EVERY" \
  --eval-every "$EVAL_EVERY" \
  --val-limit "$VAL_LIMIT" \
  --metric-every 4000 \
  --ledger \
  --ledger-source pretrain_bio \
  --ledger-benchmark pcba_bio2d/grit_stage2 \
  "${RESUME_FLAGS[@]}" \
  "$@"   # extra flags, e.g. --resume
