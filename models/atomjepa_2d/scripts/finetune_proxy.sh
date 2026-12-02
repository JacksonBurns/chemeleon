#!/usr/bin/env bash
# Atom-JEPA 2D proxy dev protocol (phase C): 8 proxies x 1 seed, fast pass
# (max_epochs 20) against the EARLIEST available checkpoint. Plumbing gate
# for the leaderboard sweep; the main session reruns with full-pretrain ckpts.
#
# Usage: CKPT=output/smoke_b/encoder_step500.pt scripts/finetune_proxy.sh [seed]
# Strictly sequential single-GPU (shared card — one child at a time).
set -u
cd "$(dirname "$0")/.."
PY=${PY:-/home/jackson/miniforge3/envs/chemeleon/bin/python}
CKPT=${CKPT:-output/smoke_b/encoder_step500.pt}
SEED=${1:-42}
OUT=${OUT:-output/finetune/proxies_step500}
TAG=${TAG:-proxies_step500}
MAXEPOCHS=${MAXEPOCHS:-20}
TIMEOUT=${TIMEOUT:-900}

PROXIES=${PROXIES:-"tdcommons/dili tdcommons/bbb-martins tdcommons/herg \
tdcommons/lipophilicity-astrazeneca polaris/adme-fang-solu-1 \
CHEMBL1862_Ki CHEMBL4005_Ki CHEMBL234_Ki"}

mkdir -p "$OUT"
echo "=== proxies: seed=$SEED ckpt=$CKPT out=$OUT max_epochs=$MAXEPOCHS ===" | tee -a "$OUT/proxy.log"
for b in $PROXIES; do
  echo "--- $b ---" >> "$OUT/proxy.log"
  $PY evaluate.py --impl pretrained --ckpt "$CKPT" --benchmarks "$b" \
      --seeds "$SEED" --max-epochs "$MAXEPOCHS" --patience 10 \
      --out "$OUT" --sweep-tag "$TAG" >> "$OUT/proxy.log" 2>&1
  rc=$?
  echo "rc=$rc $b" >> "$OUT/proxy.log"
done
echo "=== done ===" >> "$OUT/proxy.log"
