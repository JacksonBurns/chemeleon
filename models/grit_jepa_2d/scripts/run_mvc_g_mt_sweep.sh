#!/bin/bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# GRIT-JEPA-2D MVC MT arm sweep (Estes edition).
#
# 6 assay families x 25 folds (150 fits), arm {METHOD_MT} (default
# grit2dbio_mt), masked Huber + Kendall UW, frozen H.1.4 recipe, driver
# mvc_finetune_g.py (resumable, atomic, ledger source mvc_g_mt:<sha>).
# Pool 2, single GPU (GPU=1 default) with idle-check.
set -u
G=$(cd "$(dirname "$0")/.." && pwd)
cd "$G"

GPU=${GPU:-1}
export CUDA_VISIBLE_DEVICES=$GPU
export MG_NUM_WORKERS=0
E=${MG_PY:-$HOME/miniconda3/envs/chemeleon/bin/python}
D=scripts/mvc_finetune_g.py
S=${MVC_G_STUDY:-$HOME/src/model-validation-central/studies/atomjepa2dbio}
CKPT=${CKPT:?set CKPT=/abs/path/encoder_step<N>.pt}
SHA=${SHA:-manual}
MMT=${METHOD_MT:-grit2dbio_mt}
FAMS="physchem_binding metabolism permeability"
JOBS=""
for ds in biogen expansion; do
  for fam in $FAMS; do JOBS="$JOBS $ds:$fam"; done
done
# MVC_G_DS = dataset-split knob; TAG namespaces shared status/log files
# (see run_mvc_g_st_sweep.sh header).
DSF=${MVC_G_DS:-}
TAG=${MVC_G_TAG:-${DSF:+_$DSF}}
if [ -n "$DSF" ]; then
  _j=""; for spec in $JOBS; do [ "${spec%%:*}" = "$DSF" ] && _j="$_j $spec"; done; JOBS="$_j"
fi
STATUS=$S/logs/sweep_status_g_mt${TAG}.txt
LOGD=$S/logs

N=${1:-${MVC_G_POOL:-1}}

gpu_free() {
  local used
  used=$(nvidia-smi -i "$GPU" --query-gpu=memory.used --format=csv,noheader,nounits)
  [ "${used:-99999}" -lt 20000 ]
}

count_drivers() {
  local pids n p pid ppid
  pids=$(pgrep -f "mvc_finetune_g.py --study-dir" 2>/dev/null | tr '\n' ' ')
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
    echo "IDLE CHECK FAIL gpu$GPU $(nvidia-smi -i $GPU --query-gpu=memory.used --format=csv,noheader,nounits) MiB at $spec; sleep 120 $(date '+%H:%M')" >> "$STATUS"
    sleep 120
  done
  local t0=$(date +%s)
  $E "$D" --study-dir "$S" --ds "$ds" --mode mt --unit "$unit" \
      --ckpt "$CKPT" --ckpt-sha "$SHA" --method-mt "$MMT" \
      > "$LOGD/g_mt_${ds}_${unit}.log" 2>&1
  local rc=$?
  local secs=$(( $(date +%s) - t0 ))
  echo "family $ds/$unit rc=$rc ${secs}s $(date '+%H:%M')" >> "$STATUS"
  if [ $rc -ne 0 ]; then
    while [ "$(count_drivers)" -ge "$N" ]; do sleep 15; done
    $E "$D" --study-dir "$S" --ds "$ds" --mode mt --unit "$unit" \
        --ckpt "$CKPT" --ckpt-sha "$SHA" --method-mt "$MMT" \
        > "$LOGD/g_mt_${ds}_${unit}_retry.log" 2>&1
    rc=$?
    echo "retry $ds/$unit rc=$rc $(date '+%H:%M')" >> "$STATUS"
  fi
  echo "$rc" > "$LOGD/done_g_mt_${ds}_${unit}.rc"
}

mkdir -p "$LOGD"
for spec in $JOBS; do
  while [ "$(count_drivers)" -ge "$N" ]; do sleep 15; done
  ds=${spec%%:*} unit=${spec##*:}
  rcfile="$LOGD/done_g_mt_${ds}_${unit}.rc"
  if [ -f "$rcfile" ] && [ "$(cat $rcfile)" = "0" ]; then
    echo "skip completed $spec" >> "$STATUS"
    continue
  fi
  run_one "$spec" &
  sleep 12
done
wait
echo "MT SWEEP DONE $(date)" >> "$STATUS"
