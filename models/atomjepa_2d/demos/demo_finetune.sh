#!/usr/bin/env bash
# DEMO 2 (fine-tune): the H.1.4 recipe on any benchmark, from the champion
# encoder. Thin wrapper around the production entry point train_finetune.py
# (byte-identical recipe defaults: encoder lr 5e-5, head x10, AdamW,
# cosine + 10ep warmup, frozen-encoder 10ep, dropout 0.1, grad-clip 10,
# EMA 0.99, Huber reg / BCE cls, 50ep/patience 10, 10% val carve).
#
#   ./demo_finetune.sh /path/to/encoder_step52238.pt tdcommons/dili 42
#
# Smoke on CPU in minutes:  ./demo_finetune.sh <ckpt> tdcommons/dili 42 \
#                              --max-epochs 2
set -eu
CKPT=${1:?encoder_step52238.pt path}; shift
BENCH=${1:?benchmark, e.g. tdcommons/dili}; shift
SEED=${1:-42}; shift || true
WDIR=$(cd "$(dirname "$0")/.." && pwd)
cd "$WDIR"
mkdir -p output/demos
exec ~/miniforge3/envs/chemeleon/bin/python train_finetune.py \
  --benchmark "$BENCH" --seed "$SEED" --impl pretrained --ckpt "$CKPT" \
  --out "output/demos/finetune_${BENCH##*/}_s${SEED}.json" "$@"
