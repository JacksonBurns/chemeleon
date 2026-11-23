#!/usr/bin/env bash
# Atom-JEPA 2D leaderboard sweep (phase C): 28 polaris x 5 seeds + 30
# MoleculeACE x 5 seeds, FROZEN per-family configs
# (atomjepa2d_sweep_config.yaml), sequential single-GPU, resumable.
#
# Usage: CKPT=output/pretrain_joint/encoder_step684000.pt scripts/run_finetune_sweep.sh [impl]
#   impl = pretrained (default) | scratch
# The pretraining job shares the GPU: run_finetune_sweep.py gates each
# launch on nvidia-smi headroom (--max-gpu-used-mib).
set -u
cd "$(dirname "$0")/.."
PY=${PY:-/home/jackson/miniforge3/envs/chemeleon/bin/python}
CKPT=${CKPT:?set CKPT=output/pretrain_joint/encoder_step<N>.pt}
IMPL=${1:-pretrained}
SEEDS=${SEEDS:-"42 117 709 1701 9001"}
SWEEP=scripts/run_finetune_sweep.py

if [ "$IMPL" = "scratch" ]; then
  OUT=output/finetune/leaderboard_scratch
  TAG=leaderboard_scratch
  CKPTARG=""
else
  OUT=output/finetune/leaderboard_pretrained
  TAG=leaderboard_pretrained
  CKPTARG="--ckpt $CKPT"
fi

echo "=== 1/4 polaris eval (28 x 5) ==="
$PY $SWEEP --benchmark-set polaris --out-dir "$OUT" $CKPTARG \
  --seeds $SEEDS --impl "$IMPL" --params-yaml atomjepa2d_sweep_config.yaml \
  --mode eval --tag "$TAG" --timeout 1800

echo "=== 2/4 moleculeace eval (30 x 5) ==="
$PY $SWEEP --benchmark-set moleculeace --out-dir "$OUT" $CKPTARG \
  --seeds $SEEDS --impl "$IMPL" --params-yaml atomjepa2d_sweep_config.yaml \
  --mode eval --tag "$TAG" --timeout 1800

echo "=== 3/4 polaris shuffled-label control (seed 42) ==="
$PY $SWEEP --benchmark-set polaris --out-dir "$OUT" $CKPTARG \
  --seeds 42 --impl "$IMPL" --params-yaml atomjepa2d_sweep_config.yaml \
  --mode shuffled --tag "${TAG}_shuf42" --timeout 1800

echo "=== 4/4 moleculeace shuffled-label control (seed 42) ==="
$PY $SWEEP --benchmark-set moleculeace --out-dir "$OUT" $CKPTARG \
  --seeds 42 --impl "$IMPL" --params-yaml atomjepa2d_sweep_config.yaml \
  --mode shuffled --tag "${TAG}_shuf42" --timeout 1800

echo "=== verify + summarize ==="
$PY scripts/verify_sweep.py "$OUT" polaris "$IMPL" "$TAG"
$PY scripts/verify_sweep.py "$OUT" moleculeace "$IMPL" "$TAG"
$PY scripts/summarize_benchmarks.py "$OUT" --benchmark-set polaris --impl "$IMPL"
$PY scripts/summarize_benchmarks.py "$OUT" --benchmark-set moleculeace --impl "$IMPL"
