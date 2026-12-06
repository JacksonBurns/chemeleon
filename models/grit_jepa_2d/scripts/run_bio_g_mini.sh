#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# GRIT-BIO stage-2 MINI gate run — 100k-mol head of train.smiles, bs 256,
# fp16, seed 42, LR = 7e-5*sqrt(256/32) = 1.9799e-4 (train2_g.stage2_lr;
# --lr 0 computes exactly this). Pre-registered budget: 5000 steps
# (--mini preset). Head subset: finite stream, shuffle off, line i = label
# row i (the repaired label guard allows smiles shorter than labels).
#
# Baseline for the gate = the ego GRIT ckpt that initialized the mini
# (P4-selected encoder_step<N>.pt; P5/P6 frozen proxy recipe). PASS iff
# bio-g-mini beats the baseline on >= 2 of the 6 data-rich proxies by more
# than 2x the per-proxy sigma (scripts/bio_mini_g_gate.py). See
# BIO_G_RUNBOOK.md.
#
# Launch (detached, survives shell exit; GPU must be FREE — the GRIT
# stage-1 pretrain owns it until ~Dec 6):
#   cd <worktree>/models/grit_jepa_2d
#   mkdir -p output/pretrain_bio_grit_mini
#   setsid nohup scripts/run_bio_g_mini.sh \
#     > output/pretrain_bio_grit_mini/console.log 2>&1 &
#   tail -f output/pretrain_bio_grit_mini/train_log.txt
# Resume after a crash: RESTART=1 scripts/run_bio_g_mini.sh (same path)
set -euo pipefail

cd "$(dirname "$0")/.."   # models/grit_jepa_2d

source ~/miniforge3/etc/profile.d/conda.sh

OUTDIR=${OUTDIR:-output/pretrain_bio_grit_mini}
mkdir -p "$OUTDIR"

# hard GPU pin: exactly one visible GPU (the campaign's shared RTX 6000).
# CPU-only validation runs OVERRIDE to "" (never touch the pretrain).
export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}
export PYTORCH_CUDA_ALLOC_CONF=${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}

# stage-1 init: P4 selects the ckpt; default placeholder = 684000 (the
# full-budget recipe). GRIT_CKPT overrides; probes (100000, 200000, ...)
# exist DURING pretraining for pipeline tests.
GRIT_STEP=${GRIT_STEP:-684000}
MAIN=/home/jackson/chemeleon-working/models/grit_jepa_2d/output/pretrain_grit_joint
ENC=${GRIT_CKPT:-$MAIN/encoder_step${GRIT_STEP}.pt}
STATE=${GRIT_STATE:-$MAIN/latest.pt}

STEPS=${STEPS:-5000}           # pre-registered mini gate budget
SMILES_LIMIT=${SMILES_LIMIT:-100000}
CKPT_EVERY=${CKPT_EVERY:-5000}
EVAL_EVERY=${EVAL_EVERY:-1000}
VAL_LIMIT=${VAL_LIMIT:-20000}

RESUME_FLAGS=()
if [ "${RESTART:-0}" = "1" ]; then RESUME_FLAGS=(--resume); fi

exec conda run -n chemeleon --no-capture-output python -m gritjepa2d.train2_g \
  --mini \
  --outdir "$OUTDIR" \
  --run-name bio_g_stage2_mini \
  --steps "$STEPS" \
  --smiles-limit "$SMILES_LIMIT" \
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
  "${RESUME_FLAGS[@]}" \
  "$@"   # extra flags, e.g. --shuffle-targets
