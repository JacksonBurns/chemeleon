#!/bin/bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# GRIT MVC watchdog (Estes): sequence ST -> audit -> MT -> audit -> score,
# relaunching any orchestrator that dies (tracked PID, never pgrep — the
# pgrep pattern matches this script's own cmdline; see mvc bio watchdog v2
# commits 97cca57/2b6088f for the war stories).
#
#   screen -dmS mvc_g bash run_mvc_g_watchdog.sh
#
# Env: MVC_G_STUDY (study dir), CKPT+SHA (encoder), GPU (default 1),
#      METHOD_ST/METHOD_MT (arm names, default grit2dbio_*), MG_PY.
set -u
M=scripts
C=$(cd "$(dirname "$0")/.." && pwd)            # models/grit_jepa_2d
S=${MVC_G_STUDY:-$HOME/src/model-validation-central/studies/atomjepa2dbio}
PYM=${MVC_G_MVC_PY:-$HOME/miniconda3/envs/mvc/bin/python}
LOG=$S/logs/watchdog_g.log
echo "watchdog start $(date)" >> "$LOG"

MST=${METHOD_ST:-grit2dbio_st}
MMT=${METHOD_MT:-grit2dbio_mt}
count_st()  { ls "$S"/predictions/*/"$MST"/*.csv 2>/dev/null | wc -l; }
count_mt()  { ls "$S"/predictions/*/"$MMT"/*.csv 2>/dev/null | wc -l; }

run_stage() {            # $1=script $2=statusfile $3=done-marker $4=count fn $5=target
  local script=$1 status=$2 done=$3 cntf=$4 target=$5
  local opid
  GPU=${GPU:-1} bash "$C/$M/$script" 2 >> "$S/logs/${script%.sh}.out" 2>&1 &
  opid=$!
  while ! grep -q "$done" "$S/logs/$status" 2>/dev/null; do
    if ! kill -0 "$opid" 2>/dev/null; then
      local n
      n=$($cntf)
      if [ "$n" -ge "$target" ]; then
        echo "$(date): $script complete at $n cells (tree complete)" >> "$LOG"
        break
      fi
      echo "$(date): orchestrator $opid dead at $n; relaunching" >> "$LOG"
      sleep 20
      GPU=${GPU:-1} bash "$C/$M/$script" 2 >> "$S/logs/${script%.sh}.out" 2>&1 &
      opid=$!
    fi
    sleep 60
  done
  echo "$(date): $script stage done $(date)" >> "$LOG"
}

# --- stage 1: ST sweep (375 cells)
run_stage run_mvc_g_st_sweep.sh sweep_status_g_st.txt "SWEEP DONE" count_st 375
echo "ST sweep complete $(date)" >> "$LOG"

# --- stage 2: audit ST
cd "$C" && $PYM $M/mvc_audit_cells_g.py st > "$S/audit_g_st.txt" 2>&1
head -1 "$S/audit_g_st.txt" >> "$LOG"

# --- stage 3: MT sweep (150 cells)
run_stage run_mvc_g_mt_sweep.sh sweep_status_g_mt.txt "MT SWEEP DONE" count_mt 150
echo "MT sweep complete $(date)" >> "$LOG"

# --- stage 4: audit + score full panel
cd "$C" && $PYM $M/mvc_audit_cells_g.py mt > "$S/audit_g_mt.txt" 2>&1
head -1 "$S/audit_g_mt.txt" >> "$LOG"
cd "$S"
for ds in biogen expansion; do
  echo "== score $ds $(date)" >> "$LOG"
  ADME_DATASET=$ds $PYM 05_collect_metrics.py >> "$S/logs/score_g_$ds.log" 2>&1 \
    && ADME_DATASET=$ds $PYM 06_report.py >> "$S/logs/score_g_$ds.log" 2>&1 \
    && echo "scored $ds rc=0 $(date)" >> "$LOG" \
    || echo "scored $ds FAILED $(date)" >> "$LOG"
done
$PYM 07_summary.py >> "$S/logs/score_g_summary.log" 2>&1 \
  && echo "07_summary rc=0 $(date)" >> "$LOG" || echo "07_summary FAILED $(date)" >> "$LOG"
echo "WATCHDOG ALL DONE $(date)" >> "$LOG"
echo "MVC G DONE $(date)" >> "$LOG"
exit 0
