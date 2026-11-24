#!/usr/bin/env bash
# Atom-JEPA 2D phase D: checkpoint-axis proxy validation pass.
#
# Question: does downstream transfer peak at an EARLY pretraining checkpoint
# (training loss bottomed ~100-200k steps, rose to 0.0054 by 684k -> suspected
# corpus-level overfitting)? Decides which encoder_step the full 58-benchmark
# sweep freezes to.
#
# Grid: 5 proxies x 7 checkpoints x seed 42, max_epochs 20, frozen phase-C
# family config (atomjepa2d_sweep_config.yaml) — identical proxy fast-pass
# protocol to phase C (scripts/finetune_proxy.sh), just on the real ckpts.
# Proxies: tdcommons/dili, tdcommons/bbb-martins, tdcommons/herg (cls);
# tdcommons/lipophilicity-astrazeneca, polaris/adme-fang-solu-1 (reg).
#
# Delegates to scripts/run_finetune_sweep.py (sequential single-GPU,
# resumable via per_seed, failures.jsonl, frozen-config merge). ONE out-dir
# per checkpoint (output/finetune/ckpt_axis_<step>) because the per-seed cell
# filename is <bench>__seed<seed>.json and carries no ckpt. Sweep tag
# ckpt_axis_<step> -> ledger source finetune_pretrained:ckpt_axis_<step>
# (section="finetune", extra.ckpt = the exact encoder_step file).
#
# Pass 2 re-runs every out-dir; resume skips completed cells, so failed cells
# get exactly ONE retry, then the grid continues (no silent drops — anything
# still missing after pass 2 is recorded by the summarizer).
#
# Metric convention (phase C smoke table): cls = val AUROC (metrics.val_auroc,
# higher better); reg = val MAE on the train-fold carve in raw units
# (metrics.val_mae, lower better). See scripts/summarize_ckpt_axis.py.
set -u
cd "$(dirname "$0")/.."
PY=${PY:-/home/jackson/miniforge3/envs/chemeleon/bin/python}
SEED=${SEED:-42}
MAXEPOCHS=${MAXEPOCHS:-20}
TIMEOUT=${TIMEOUT:-900}
PROXIES="tdcommons/dili tdcommons/bbb-martins tdcommons/herg \
tdcommons/lipophilicity-astrazeneca polaris/adme-fang-solu-1"
STEPS="100000 200000 300000 400000 500000 600000 684000"

for pass in 1 2; do
  for s in $STEPS; do
    echo "=== ckpt-axis pass=$pass step=$s ==="
    $PY scripts/run_finetune_sweep.py --benchmark-set polaris \
      --benchmarks $PROXIES --seeds "$SEED" --impl pretrained \
      --ckpt "output/pretrain_joint/encoder_step${s}.pt" \
      --out-dir "output/finetune/ckpt_axis_${s}" \
      --params-yaml atomjepa2d_sweep_config.yaml \
      --max-epochs "$MAXEPOCHS" --patience 10 --timeout "$TIMEOUT" \
      --tag "ckpt_axis_${s}"
  done
done
echo "=== ckpt-axis grid done ==="
