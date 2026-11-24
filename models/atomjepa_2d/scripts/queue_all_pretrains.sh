#!/usr/bin/env bash
# Atom-JEPA-2D GPU queue: all remaining pretrains, serialized (one GPU job).
# Waits for the running joint arm to exit, then runs, in order:
#   1. shuffle-label full arm (rigor control)        ~24 h
#   2. mini arms on the 100k head corpus (proxy shootout), ~45 min each:
#        recipe-B views (joint objective)
#        atom-only objective (recipe A)
#        substructure-only objective (recipe A)
# Each step logs to output/<name>/train_log.txt (flushed by train.py).
set -uo pipefail
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh
TRAIN=/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles
BASE_ARGS=(--data "$TRAIN" --batch-size 256 --lr 4.84e-4 --num-workers 8
           --seed 42 --dtype fp16 --ckpt-every 100000 --metric-every 4000)

echo "[queue] $(date) waiting for joint arm to finish..."
while pgrep -f "atomjepa2d.train.*pretrain_joint" >/dev/null 2>&1; do sleep 120; done
echo "[queue] $(date) joint arm done; launching shuffle full arm"
mkdir -p output/pretrain_shuffle

conda run -n chemeleon --no-capture-output python -m atomjepa2d.train \
  "${BASE_ARGS[@]}" --outdir output/pretrain_shuffle --run-name atomjepa2d_shuffle \
  --steps 684000 --shuffle-targets \
  > output/pretrain_shuffle/console.log 2>&1
echo "[queue] $(date) shuffle arm exit=$?"

# ---- mini arms (100k head corpus, 20k steps = 5M samples ~= 50 epochs) ----
for spec in "minib:--p-recipe-b 1.0 --lambda-atom 1.0 --lambda-sub 1.0" \
            "mini_atomonly:--p-recipe-b 0.0 --lambda-atom 1.0 --lambda-sub 0.0" \
            "mini_subonly:--p-recipe-b 0.0 --lambda-atom 0.0 --lambda-sub 1.0"; do
  name="${spec%%:*}"; args="${spec#*:}"
  echo "[queue] $(date) launching mini arm $name"
  mkdir -p "output/$name"
  # shellcheck disable=SC2086
  conda run -n chemeleon --no-capture-output python -m atomjepa2d.train \
    "${BASE_ARGS[@]}" $args --smiles-limit 100000 --steps 20000 \
    --ckpt-every 5000 --outdir "output/$name" --run-name "$name" \
    > "output/$name/console.log" 2>&1
  echo "[queue] $(date) mini arm $name exit=$?"
done
echo "[queue] $(date) ALL PRETRAINS DONE"
