#!/usr/bin/env bash
# Atom-JEPA 2D phase G: checkpoint-axis proxy validation on the PATCH-VIEWS
# (recipe-B) arm's checkpoints.
#
# Identical grid to phase D (scripts/ckpt_axis_proxy.sh): 5 proxies x 7
# checkpoints x seed 42, max_epochs 20, frozen phase-C family config
# (atomjepa2d_sweep_config.yaml). The ONLY changes: CKPT_DIR
# (output/pretrain_patchb) and the sweep tag (ckpt_axis_patchb_<step> ->
# distinct ledger source finetune_pretrained:ckpt_axis_patchb_<step>,
# section=finetune, extra.ckpt = encoder_step<step>.pt).
#
# Question: where does the patch arm's transfer peak, and does the mid-run
# RankMe drift (246.9@100k -> 262.1@300k -> 208.2@600k -> 218.5@684k;
# 248@364k -> 197@564k -> 219@684k per campaign notes) show up as a
# transfer deficit at 684k? The full 58-benchmark pass is the arbiter.
#
# Pass 2 re-runs every out-dir; resume skips completed cells, so failed
# cells get exactly ONE retry (no silent drops — the summarizer records
# anything still missing).
set -u
cd "$(dirname "$0")/.."
PY=${PY:-/home/jackson/miniforge3/envs/chemeleon/bin/python}
CKPT_DIR=${CKPT_DIR:-output/pretrain_patchb}
SWEEP_TAG=${SWEEP_TAG:-ckpt_axis_patchb}
SEED=${SEED:-42}
MAXEPOCHS=${MAXEPOCHS:-20}
TIMEOUT=${TIMEOUT:-900}
PROXIES="tdcommons/dili tdcommons/bbb-martins tdcommons/herg \
tdcommons/lipophilicity-astrazeneca polaris/adme-fang-solu-1"
STEPS="100000 200000 300000 400000 500000 600000 684000"

for pass in 1 2; do
  for s in $STEPS; do
    echo "=== ckpt-axis(patchb) pass=$pass step=$s ==="
    $PY scripts/run_finetune_sweep.py --benchmark-set polaris \
      --benchmarks $PROXIES --seeds "$SEED" --impl pretrained \
      --ckpt "$CKPT_DIR/encoder_step${s}.pt" \
      --out-dir "output/finetune/${SWEEP_TAG}_${s}" \
      --params-yaml atomjepa2d_sweep_config.yaml \
      --max-epochs "$MAXEPOCHS" --patience 10 --timeout "$TIMEOUT" \
      --tag "${SWEEP_TAG}_${s}"
  done
done
echo "=== ckpt-axis(patchb) grid done ==="
