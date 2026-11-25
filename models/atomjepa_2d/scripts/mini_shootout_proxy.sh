#!/usr/bin/env bash
# Atom-JEPA 2D phase E: mini-arm view/objective shoot-out on the proxies.
#
# Question (FINDINGS analysis, NOT the sweep config): at the matched mini
# budget (100k corpus x 20k steps), do recipe-B patch views beat recipe-A ego
# views, and do the single objectives (atom-only / sub-only) beat joint?
# The full sweep stays on recipe-A joint encoder_step684000.pt (frozen,
# phase-D validated) -- this pass is for the FINDINGS note only.
#
# Grid: 5 proxies x 4 mini ckpts x seed 42, max_epochs 20, frozen phase-C
# family config (atomjepa2d_sweep_config.yaml) -- identical protocol to
# scripts/ckpt_axis_proxy.sh (phase D), arms instead of steps.
# Proxies: tdcommons/dili, tdcommons/bbb-martins, tdcommons/herg (cls);
# tdcommons/lipophilicity-astrazeneca, polaris/adme-fang-solu-1 (reg).
# Arms (all encoder_step20000.pt): mini_jointA (ego, joint), minib
# (patch-views, joint), mini_atomonly (ego, atom-only), mini_subonly
# (ego, sub-only).
#
# Pass 2 re-runs every out-dir; resume skips completed cells, so failed cells
# get exactly ONE retry, then the grid continues (no silent drops -- anything
# still missing after pass 2 is recorded by the summarizer).
#
# Metric convention (phase C/D smoke table): cls = val AUROC
# (metrics.val_auroc, higher better); reg = val MAE on the train-fold carve
# in raw units (metrics.val_mae, lower better). See
# scripts/summarize_mini_shootout.py.
set -u
cd "$(dirname "$0")/.."
PY=${PY:-/home/jackson/miniforge3/envs/chemeleon/bin/python}
SEED=${SEED:-42}
MAXEPOCHS=${MAXEPOCHS:-20}
TIMEOUT=${TIMEOUT:-900}
PROXIES="tdcommons/dili tdcommons/bbb-martins tdcommons/herg \
tdcommons/lipophilicity-astrazeneca polaris/adme-fang-solu-1"
ARMS="mini_jointA minib mini_atomonly mini_subonly"

for pass in 1 2; do
  for a in $ARMS; do
    echo "=== mini-shootout pass=$pass arm=$a ==="
    $PY scripts/run_finetune_sweep.py --benchmark-set polaris \
      --benchmarks $PROXIES --seeds "$SEED" --impl pretrained \
      --ckpt "output/$a/encoder_step20000.pt" \
      --out-dir "output/finetune/mini_shootout_$a" \
      --params-yaml atomjepa2d_sweep_config.yaml \
      --max-epochs "$MAXEPOCHS" --patience 10 --timeout "$TIMEOUT" \
      --tag "mini_shootout_$a"
  done
done
echo "=== mini-shootout grid done ==="
