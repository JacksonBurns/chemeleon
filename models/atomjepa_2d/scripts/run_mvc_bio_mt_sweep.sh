#!/bin/bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# Bio (Chemprop-JEPA-BIO) MT arm sweep on MVC — Estes edition.
#
# 6 assay families x 25 folds (150 fits) of studies/atomjepa2dbio, arm
# bio2d_mt: masked multitask Huber + Kendall UW per assay family, same
# frozen recipe + encoder as the ST arm. Run AFTER the ST sweep (the
# watchdog sequences them). Resumable, atomic writes, ledgered.
# Pool width 2, GPU 0 only (idle-check like the ST launcher).
set -u
cd "$(dirname "$0")/.."                      # models/atomjepa_2d

export CUDA_VISIBLE_DEVICES=0
export AJ_NUM_WORKERS=0
E=${MVC_BIO_PY:-$HOME/miniconda3/envs/chemeleon/bin/python}
D=scripts/mvc_finetune.py
S=${MVC_BIO_STUDY:-$HOME/src/model-validation-central/studies/atomjepa2dbio}
CKPT=${MVC_BIO_CKPT:-output/pretrain_bio_full/encoder_step52238.pt}
SHA=${MVC_BIO_SHA:-2bc1819b03f1aed9f9c4b3cfd6816b4d634006bb09191d31c6d62bcef41daf61}
cd "$S"; mkdir -p logs
cd "$(dirname "$0")/.."

JOBS="biogen:permeability biogen:metabolism biogen:physchem_binding \
      expansion:permeability expansion:metabolism expansion:physchem_binding"

N=${1:-2}

gpu_free() {
  local used
  used=$(nvidia-smi -i 0 --query-gpu=memory.used --format=csv,noheader,nounits)
  [ "${used:-99999}" -lt 20000 ]
}

count_drivers() {
  local pids n p pid ppid
  pids=$(pgrep -f "mvc_finetune.py --study-dir" 2>/dev/null | tr '\n' ' ')
  n=0
  for pid in $pids; do
    ppid=$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')
    local is_parent=0
    for p in $pids; do [ "$p" = "$ppid" ] && is_parent=1; done
    [ "$is_parent" -eq 0 ] && n=$((n+1))
  done
  echo $n
}

run_one() {
  local spec=$1
  local ds=${spec%%:*} unit=${spec##*:}
  while ! gpu_free; do
    echo "IDLE CHECK FAIL gpu0 at $spec; sleep 120 $(date '+%H:%M')" >> "$S/logs/sweep_status_bio_mt.txt"
    sleep 120
  done
  local t0=$(date +%s)
  $E "$D" --study-dir "$S" --ds "$ds" --mode mt --unit "$unit" \
      --ckpt "$CKPT" --ckpt-sha "$SHA" --method-mt bio2d_mt \
      > "$S/logs/mt_${ds}_${unit}.log" 2>&1
  local rc=$?
  local secs=$(( $(date +%s) - t0 ))
  echo "family $ds/$unit rc=$rc ${secs}s $(date '+%H:%M')" >> "$S/logs/sweep_status_bio_mt.txt"
  if [ $rc -ne 0 ]; then
    $E "$D" --study-dir "$S" --ds "$ds" --mode mt --unit "$unit" \
        --ckpt "$CKPT" --ckpt-sha "$SHA" --method-mt bio2d_mt \
        > "$S/logs/mt_${ds}_${unit}_retry.log" 2>&1
    rc=$?
    echo "retry $ds/$unit rc=$rc $(date '+%H:%M')" >> "$S/logs/sweep_status_bio_mt.txt"
  fi
  echo "$rc" > "$S/logs/done_mt_${ds}_${unit}.rc"
}

for spec in $JOBS; do
  while [ "$(count_drivers)" -ge "$N" ]; do sleep 15; done
  ds=${spec%%:*} unit=${spec##*:}
  rcfile="$S/logs/done_mt_${ds}_${unit}.rc"
  if [ -f "$rcfile" ] && [ "$(cat $rcfile)" = "0" ]; then
    echo "skip completed $spec" >> "$S/logs/sweep_status_bio_mt.txt"
    continue
  fi
  run_one "$spec" &
done
wait
echo "MT SWEEP DONE $(date)" >> "$S/logs/sweep_status_bio_mt.txt"
