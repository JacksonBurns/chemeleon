#!/bin/bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# Bio (Chemprop-JEPA-BIO) ST arm sweep on MVC — Estes edition.
#
# All 15 endpoints x 25 folds (375 fits) of studies/atomjepa2dbio, arm
# bio2d_st, on the FROZEN Bio encoder (encoder_step52238.pt, sha 2bc1819b,
# config.RECIPE) with the paper H.1.4 regression recipe. Driver:
# mvc_finetune.py (dev/atomjepa2d-bio) — resumable: a cell whose
# predictions/<ds>/bio2d_st/<unit>_r{r}_f{f}.csv exists is skipped; every
# fit writes atomically (temp+rename) and ledgers one row (section="mvc").
#
# Pool width 2 (RSS-bounded: each driver peaks ~3.3 GB; Estes has no
# systemd-oomd cgroup on our slice but co-tenants are real — keep < 16 GB).
# GPU 0 ONLY: CUDA_VISIBLE_DEVICES=0 + nvidia-smi -i 0 idle-check before
# every launch (>20 GB used on GPU 0 -> sleep 120 and retry; never touch
# GPU 1, the GRIT ckpt-axis runs live there).
#
# Launch (detached):
#   cd ~/model-development/chemeleon/models/atomjepa_2d
#   setsid nohup scripts/run_mvc_bio_st_sweep.sh \
#     > ../mvc_bio_st_console.log 2>&1 &
# Resume: rerun the same script (cells already on disk are skipped).
set -u
cd "$(dirname "$0")/.."                      # models/atomjepa_2d

export CUDA_VISIBLE_DEVICES=0
export AJ_NUM_WORKERS=0                      # cached collate forks are pure RSS
E=${MVC_BIO_PY:-$HOME/miniconda3/envs/chemeleon/bin/python}
D=scripts/mvc_finetune.py
S=${MVC_BIO_STUDY:-$HOME/src/model-validation-central/studies/atomjepa2dbio}
CKPT=${MVC_BIO_CKPT:-output/pretrain_bio_full/encoder_step52238.pt}
SHA=${MVC_BIO_SHA:-2bc1819b03f1aed9f9c4b3cfd6816b4d634006bb09191d31c6d62bcef41daf61}
cd "$S"
mkdir -p logs
cd "$(dirname "$0")/.."

JOBS="biogen:LOG_RPPB biogen:LOG_HPPB biogen:LOG_SOL biogen:LOG_MDR1_ER \
      biogen:LOG_RLM biogen:LOG_HLM expansion:LOG_MGMB expansion:LOG_MBPB \
      expansion:LOG_MPPB expansion:LOG_Caco_Efflux expansion:LOG_Caco_AB \
      expansion:LOG_MLM expansion:LOG_HLM expansion:LogS expansion:LogD"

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
    echo "IDLE CHECK FAIL gpu0 $(nvidia-smi -i 0 --query-gpu=memory.used --format=csv,noheader,nounits) MiB at $spec; sleep 120 $(date '+%H:%M')" >> "$S/logs/sweep_status_bio_st.txt"
    sleep 120
  done
  local t0=$(date +%s)
  $E "$D" --study-dir "$S" --ds "$ds" --mode st --unit "$unit" \
      --ckpt "$CKPT" --ckpt-sha "$SHA" --method-st bio2d_st \
      > "$S/logs/st_${ds}_${unit}.log" 2>&1
  local rc=$?
  local secs=$(( $(date +%s) - t0 ))
  echo "endpoint $ds/$unit rc=$rc ${secs}s $(date '+%H:%M')" >> "$S/logs/sweep_status_bio_st.txt"
  if [ $rc -ne 0 ]; then
    $E "$D" --study-dir "$S" --ds "$ds" --mode st --unit "$unit" \
        --ckpt "$CKPT" --ckpt-sha "$SHA" --method-st bio2d_st \
        > "$S/logs/st_${ds}_${unit}_retry.log" 2>&1
    rc=$?
    echo "retry $ds/$unit rc=$rc $(date '+%H:%M')" >> "$S/logs/sweep_status_bio_st.txt"
  fi
  echo "$rc" > "$S/logs/done_${ds}_${unit}.rc"
}

st=0
for spec in $JOBS; do
  while [ "$(count_drivers)" -ge "$N" ]; do sleep 15; done
  ds=${spec%%:*} unit=${spec##*:}
  rcfile="$S/logs/done_${ds}_${unit}.rc"
  if [ -f "$rcfile" ] && [ "$(cat $rcfile)" = "0" ]; then
    echo "skip completed $spec" >> "$S/logs/sweep_status_bio_st.txt"
    continue
  fi
  run_one "$spec" &
done
wait
echo "SWEEP DONE $(date)" >> "$S/logs/sweep_status_bio_st.txt"
