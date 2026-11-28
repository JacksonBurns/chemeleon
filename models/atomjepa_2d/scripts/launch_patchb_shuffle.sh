#!/usr/bin/env bash
# Atom-JEPA 2D phase G step 4: SHUFFLED-TARGET control on the PATCH-B recipe
# (rigor control for the patch arm). Launch exactly like
# scripts/queue_all_pretrains.sh did for the shuffle joint arm — the outdir
# MUST be created before the redirect (that killed the first shuffle launch).
#
# Usage: bash scripts/launch_patchb_shuffle.sh   (prints the PID)
set -uo pipefail
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh
TRAIN=/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles
OUT=output/pretrain_patchb_shuffle
mkdir -p "$OUT"
conda run -n chemeleon --no-capture-output python -m atomjepa2d.train \
  --data "$TRAIN" --outdir "$OUT" --run-name atomjepa2d_patchb_shuffle \
  --steps 684000 --batch-size 256 --lr 4.84e-4 --num-workers 8 --seed 42 \
  --dtype fp16 --p-recipe-b 1.0 --lambda-atom 1.0 --lambda-sub 1.0 \
  --shuffle-targets --ckpt-every 100000 --metric-every 4000 \
  > "$OUT/console.log" 2>&1 &
echo "LAUNCHED_PID=$!"
