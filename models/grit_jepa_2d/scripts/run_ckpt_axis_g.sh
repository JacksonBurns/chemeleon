#!/usr/bin/env bash
# GRIT-JEPA 2D P4: checkpoint-axis proxy validation pass.
#
# Question: at which pretraining step does downstream transfer peak (and has
# it peaked YET)? The GRIT 684k pretrain (local box, PID 142302, ETA ~Dec 6)
# exports encoder_step{100000,200000,...}.pt every 100k. This script runs the
# 5-proxy fast pass over the ckpts THAT EXIST NOW, one grid per ckpt, seed 42,
# max_epochs 20, frozen gritjepa2d_sweep_config.yaml (H.1.4 verbatim transfer
# — identical protocol to the D-MPNN phase-D ckpt axis,
# models/atomjepa_2d/scripts/ckpt_axis_proxy.sh).
#
# Grid: 5 proxies x AVAILABLE ckpts (100k/200k/300k + any later step files
# discovered) x seed 42. Proxies: tdcommons/dili, tdcommons/bbb-martins,
# tdcommons/herg (cls); tdcommons/lipophilicity-astrazeneca,
# polaris/adme-fang-solu-1 (reg).
#
# Delegates to scripts/run_finetune_sweep_g.py (sequential single-GPU, one
# cell per child subprocess, resumable via per_seed JSONs, failures.jsonl,
# frozen-config merge, per-ckpt sub-dir output/finetune_g/ckpt_axis/ckpt_<slug>/).
# Atomic per-cell writes (temp+rename) + nvidia-smi pool headroom gate inside.
#
# GPU: runs on estes GPU1 (main session launches there); the local RTX 6000
# is fully booked by the pretrain — do NOT run this locally.
#
# Env knobs:
#   CKPT_DIR   where encoder_step*.pt live (default the P3 output dir)
#   CKPTS      explicit space-separated ckpt PATH list (default: auto-discover
#              CKPT_DIR/encoder_step{N}.pt for the steps in STEPS)
#   STEPS      step list when auto-discovering (default "100000 200000 300000
#              400000 500000 600000 684000" — missing files are skipped;
#              latest-so-far = the largest step present)
#   OUTDIR     root out dir (default output/finetune_g/ckpt_axis)
#   SEED, MAXEPOCHS, TIMEOUT, PROXIES, PY
#
# Two passes: pass 1 runs the grid; pass 2 re-invokes the driver, whose
# resume skips completed cells so failures get exactly ONE retry (no silent
# drops — anything still missing lands in failures.jsonl). Metrics per cell:
# cls = val AUROC, reg = val MAE (phase-C convention; the D-MPNN
# scripts/summarize_ckpt_axis.py parses the same per_seed JSON shape).
set -u
cd "$(dirname "$0")/.."
PY=${PY:-/home/jackson/miniforge3/envs/chemeleon/bin/python}
SEED=${SEED:-42}
MAXEPOCHS=${MAXEPOCHS:-20}
TIMEOUT=${TIMEOUT:-1800}
OUTDIR=${OUTDIR:-output/finetune_g/ckpt_axis}
CKPT_DIR=${CKPT_DIR:-/home/jackson/chemeleon-working/models/grit_jepa_2d/output/pretrain_grit_joint}
PROXIES=${PROXIES:-"tdcommons/dili tdcommons/bbb-martins tdcommons/herg tdcommons/lipophilicity-astrazeneca polaris/adme-fang-solu-1"}

# --- resolve the ckpt list (auto-discover available steps, sorted) ---------
declare -a CKPT_ARR
if [ -n "${CKPTS:-}" ]; then
  read -r -a CKPT_ARR <<< "$CKPTS"
else
  STEPS=${STEPS:-"100000 200000 300000 400000 500000 600000 684000"}
  for s in $STEPS; do
    f="$CKPT_DIR/encoder_step${s}.pt"
    [ -f "$f" ] && CKPT_ARR+=("$f")
  done
fi
if [ ${#CKPT_ARR[@]} -eq 0 ]; then
  echo "no encoder_step*.pt found under $CKPT_DIR — abort" >&2
  exit 2
fi
echo "=== GRIT ckpt-axis: ${#CKPT_ARR[@]} ckpts (seed=$SEED max_epochs=$MAXEPOCHS out=$OUTDIR) ==="
printf '  %s\n' "${CKPT_ARR[@]}"

run_grid () {
  local tag="$1"
  $PY scripts/run_finetune_sweep_g.py --benchmark-set polaris \
      --benchmarks $PROXIES --seeds "$SEED" --impl pretrained \
      --ckpts "${CKPT_ARR[@]}" \
      --out-dir "$OUTDIR" \
      --params-yaml gritjepa2d_sweep_config.yaml \
      --max-epochs "$MAXEPOCHS" --patience 10 --timeout "$TIMEOUT" \
      --tag "$tag"
}

run_grid "ckpt_axis_g";  rc1=$?
echo "=== pass 1 rc=$rc1 — retry pass (resume skips completed cells) ==="
run_grid "ckpt_axis_g_retry"; rc2=$?
echo "=== GRIT ckpt-axis grid done (rc pass1=$rc1 pass2=$rc2): results under $OUTDIR/ckpt_<step>/ ==="
