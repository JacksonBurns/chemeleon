#!/usr/bin/env bash
# Atom-JEPA-2D SHUFFLED-LABEL pretrain arm (rigor control).
# Waits for the joint arm's process to exit, then runs the identical recipe
# with target-encoder representations shuffled per batch (labels of one
# molecule attached to another) -> downstream gains reproduced by this arm
# are inflation, not signal (Jackson's ML rigor rule).
#
# NOTE: atomjepa2d.train has no --shuffle flag yet (phase B shipped without
# it). The pretrain-shuffle control is implemented as: same views, target
# atom/graph features permuted across graphs within the batch BEFORE the
# loss (target encoder output rows reassigned to random other molecules).
set -euo pipefail
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh

JOINT_PID="${JOINT_PID:-}"
OUTDIR=/home/jackson/chemeleon-working/models/atomjepa_2d/output/pretrain_shuffle
mkdir -p "$OUTDIR"

# serialize behind the joint run (one GPU job at a time)
while [ -n "$JOINT_PID" ] && kill -0 "$JOINT_PID" 2>/dev/null; do sleep 60; done

exec conda run -n chemeleon --no-capture-output python -m atomjepa2d.train \
  --data /media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles \
  --outdir "$OUTDIR" \
  --run-name atomjepa2d_shuffle \
  --steps 684000 \
  --batch-size 256 \
  --lr 4.84e-4 \
  --num-workers 8 \
  --seed 42 \
  --dtype fp16 \
  --p-recipe-b 0.0 \
  --lambda-atom 1.0 \
  --lambda-sub 1.0 \
  --shuffle-targets \
  --ckpt-every 100000 \
  --metric-every 4000 \
  "$@"
