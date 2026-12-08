#!/bin/bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# GRIT-JEPA-2D MVC ST arm sweep (Estes edition).
#
# All 15 endpoints x 25 folds (375 fits) of the target study, arm
# {METHOD_ST} (default grit2dbio_st), on the frozen GRIT encoder ckpt
# $CKPT with the H.1.4 regression recipe. Driver: mvc_finetune_g.py
# (grit tree) — resumable (existing cell CSVs skip), atomic writes,
# one ledger row per fit (source mvc_g_st:<sha>).
#
# Pool width 2 (RSS-bounded; driver peaks ~2-3 GB). Single GPU:
# CUDA_VISIBLE_DEVICES=$GPU with an nvidia-smi idle-check (>20 GB used ->
# sleep 120). Default GPU 1 (the axis/gate card); GPU 0 is the leaderboard.
#
# Launch (detached, Estes):
#   cd ~/model-development/chemeleon-grit/models/grit_jepa_2d
#   CKPT=/home/jwburns/model-development/ckpts_grit/bio_g_full/encoder_step52238.pt \
#   SHA=<sha256-12> setsid nohup scripts/run_mvc_g_st_sweep.sh \
#     > ../mvc_g_st_console.log 2>&1 &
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
MST=${METHOD_ST:-grit2dbio_st}
JOBS=${MG_JOBS:-"biogen:LOG_RPPB biogen:LOG_HPPB biogen:LOG_SOL biogen:LOG_MDR1_ER \
      biogen:LOG_RLM biogen:LOG_HLM expansion:LOG_MGMB expansion:LOG_MBPB \
      expansion:LOG_MPPB expansion:LOG_Caco_Efflux expansion:LOG_Caco_AB \
      expansion:LOG_MLM expansion:LOG_HLM expansion:LogS expansion:LogD"}
# MVC_G_DS restricts the sweep to one dataset (parallel-split mode: GPU0 takes
# biogen, GPU1 takes expansion). TAG namespaces the shared status/log files so
# two concurrent sweeps never clobber each other.
DSF=${MVC_G_DS:-}
TAG=${MVC_G_TAG:-${DSF:+_$DSF}}
if [ -n "$DSF" ]; then
  _j=""; for spec in $JOBS; do [ "${spec%%:*}" = "$DSF" ] && _j="$_j $spec"; done; JOBS="$_j"
fi
STATUS=$S/logs/sweep_status_g_st${TAG}.txt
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
  $E "$D" --study-dir "$S" --ds "$ds" --mode st --unit "$unit" \
      --ckpt "$CKPT" --ckpt-sha "$SHA" --method-st "$MST" \
      > "$LOGD/g_st_${ds}_${unit}.log" 2>&1
  local rc=$?
  local secs=$(( $(date +%s) - t0 ))
  echo "endpoint $ds/$unit rc=$rc ${secs}s $(date '+%H:%M')" >> "$STATUS"
  if [ $rc -ne 0 ]; then
    while [ "$(count_drivers)" -ge "$N" ]; do sleep 15; done
    $E "$D" --study-dir "$S" --ds "$ds" --mode st --unit "$unit" \
        --ckpt "$CKPT" --ckpt-sha "$SHA" --method-st "$MST" \
        > "$LOGD/g_st_${ds}_${unit}_retry.log" 2>&1
    rc=$?
    echo "retry $ds/$unit rc=$rc $(date '+%H:%M')" >> "$STATUS"
  fi
  echo "$rc" > "$LOGD/done_g_${ds}_${unit}.rc"
}

mkdir -p "$LOGD"
for spec in $JOBS; do
  while [ "$(count_drivers)" -ge "$N" ]; do sleep 15; done
  ds=${spec%%:*} unit=${spec##*:}
  rcfile="$LOGD/done_g_${ds}_${unit}.rc"
  if [ -f "$rcfile" ] && [ "$(cat $rcfile)" = "0" ]; then
    echo "skip completed $spec" >> "$STATUS"
    continue
  fi
  run_one "$spec" &
  sleep 12
done
wait
echo "SWEEP DONE $(date)" >> "$STATUS"
