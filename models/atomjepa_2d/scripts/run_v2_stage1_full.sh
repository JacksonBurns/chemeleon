#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# AtomJEPA-2D-Bio-v2 STAGE 1 (joint, from scratch, d_h=768 + global JEPA).
#
# Recipe = v1 stage-1 verbatim (queue_all_pretrains.sh BASE_ARGS): UniMol
# 4.4M, bs 256, lr 4.84e-4, 684,000 steps (39.6T samples), fp16, seed 42,
# lambda_atom=1, lambda_sub=1. ONLY changes:
#   ATOMJEPA_D_H=768          (Monroe embedding size; PRED_D_H=384 auto)
#   --lambda-global 1.0       (molecule-level JEPA term, equal weight)
# Checkpoints: encoder_step<N>.pt strict-loads into chemprop
# BondMessagePassing(d_v=52,d_e=2,d_h=768,depth=6,bias=False).
set -euo pipefail
cd "$(dirname "$0")/.."        # models/atomjepa_2d

source ~/miniforge3/etc/profile.d/conda.sh

export ATOMJEPA_D_H=768
OUTDIR=${OUTDIR:-output/pretrain_joint_v2}
mkdir -p "$OUTDIR"
export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}

TRAIN=${TRAIN:-/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles}

RESUME=()
if [ "${RESTART:-0}" = "1" ]; then RESUME=(--resume); fi

exec conda run -n chemeleon --no-capture-output python -m atomjepa2d.train \
  --data "$TRAIN" \
  --outdir "$OUTDIR" \
  --run-name atomjepa2d_joint_v2 \
  --steps 684000 \
  --batch-size 256 \
  --lr 4.84e-4 \
  --num-workers 8 \
  --seed 42 \
  --dtype fp16 \
  --lambda-atom 1.0 \
  --lambda-sub 1.0 \
  --lambda-global 1.0 \
  --ckpt-every 20000 \
  --metric-every 4000 \
  "${RESUME[@]}"
