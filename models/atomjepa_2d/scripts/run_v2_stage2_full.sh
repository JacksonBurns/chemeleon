#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# AtomJEPA-2D-Bio-v2 STAGE 2 — supervised PCBA-bio + continued tri-objective
# JEPA on top of the v2 stage-1 encoder.
#
# Recipe = v1 bio stage-2 verbatim (run_bio_stage2_full.sh): 10 epochs over
# 1,337,298 train mols (52,238 steps @ bs 256, drop_last), lr 0 (frozen
# stage2_lr arithmetic = 1.9799e-4), fp16, seed 42, sup-weight 10,
# predictor-warmup 1000, eval every 1000 on 20k val.  Changes ONLY:
#   ATOMJEPA_D_H=768
#   --lambda-global 1.0
#   --encoder-ckpt / --state-ckpt point at output/pretrain_joint_v2
# Launch (detached):
#   RESTART=1: setsid nohup scripts/run_v2_stage2_full.sh \
#     > output/pretrain_bio_v2/console.log 2>&1 &
set -euo pipefail
cd "$(dirname "$0")/.."        # models/atomjepa_2d

source ~/miniforge3/etc/profile.d/conda.sh

export ATOMJEPA_D_H=768
# local bio2d corpus (Estes path is the train2.py default; box runs local)
export AJ_BIO_DIR=${AJ_BIO_DIR:-/media/jackson/pciedisk/pcba/bio2d}
OUTDIR=${OUTDIR:-output/pretrain_bio_v2}
mkdir -p "$OUTDIR"
export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}

STEPS=${STEPS:-52238}
CKPT_EVERY=${CKPT_EVERY:-5000}
EVAL_EVERY=${EVAL_EVERY:-1000}
VAL_LIMIT=${VAL_LIMIT:-20000}
S1=output/pretrain_joint_v2

RESUME_FLAGS=()
if [ "${RESTART:-0}" = "1" ]; then RESUME_FLAGS=(--resume); fi

exec conda run -n chemeleon --no-capture-output python -m atomjepa2d.train2 \
  --outdir "$OUTDIR" \
  --run-name bio2d_v2_stage2_full \
  --steps "$STEPS" \
  --batch-size 256 \
  --lr 0 \
  --num-workers 8 \
  --seed 42 \
  --dtype fp16 \
  --sup-weight 10.0 \
  --num-tasks 1089 \
  --lambda-global 1.0 \
  --predictor-warmup-steps 1000 \
  --encoder-ckpt "$S1/encoder_step684000.pt" \
  --state-ckpt "$S1/latest.pt" \
  --ckpt-every "$CKPT_EVERY" \
  --eval-every "$EVAL_EVERY" \
  --val-limit "$VAL_LIMIT" \
  --metric-every 4000 \
  "${RESUME_FLAGS[@]}" \
  "$@"
