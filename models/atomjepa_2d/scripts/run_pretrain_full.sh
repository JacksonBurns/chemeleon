#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# Atom-JEPA-2D full pretraining — JOINT arm (lambda_atom=1, lambda_sub=1),
# recipe A (ego views), bs 256, 684k steps (= 175M samples ~= 9.2 epochs
# over the 18.94M-mol train corpus; paper budget 1.364M x 128).
#
# dtype fp16: measured in smoke (output/smoke_b*) — the RTX 6000 (Turing)
# emulates bf16 at 1.9 steps/s (100 h full run) while fp16+GradScaler runs
# at 8.2-8.3 steps/s (~23 h, inside the 12-36 h design window) with an
# identical loss trajectory and zero overflows. bf16 stays the default flag
# for Ampere+ boxes.
# Checkpoints every 100k steps: encoder_step<N>.pt (pure BondMessagePassing
# state_dict for phase C) + latest.pt (resumable train_state).
#
# Launch (background, detached):
#   cd ~/chemeleon-working/models/atomjepa_2d
#   nohup scripts/run_pretrain_full.sh > output/pretrain_joint/console.log 2>&1 &
set -euo pipefail

cd "$(dirname "$0")/.."   # models/atomjepa_2d

source ~/miniforge3/etc/profile.d/conda.sh

OUTDIR=/home/jackson/chemeleon-working/models/atomjepa_2d/output/pretrain_joint
mkdir -p "$OUTDIR"

exec conda run -n chemeleon --no-capture-output python -m atomjepa2d.train \
  --data /media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles \
  --outdir "$OUTDIR" \
  --run-name atomjepa2d_joint \
  --steps 684000 \
  --batch-size 256 \
  --lr 4.84e-4 \
  --num-workers 8 \
  --seed 42 \
  --dtype fp16 \
  --p-recipe-b 0.0 \
  --lambda-atom 1.0 \
  --lambda-sub 1.0 \
  --ckpt-every 100000 \
  --metric-every 4000 \
  "$@"   # extra flags, e.g. --resume
