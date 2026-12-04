#!/bin/bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# Bio MVC watchdog (Estes): sequence ST -> audit -> MT -> audit -> score,
# relaunching any orchestrator that dies. Self-managing; log only.
#   screen -dmS mvc_bio bash run_mvc_bio_watchdog.sh
#
# Liveness by tracked PID, NOT pgrep: a pgrep -f "run_mvc_bio_st_sweep.sh"
# pattern also matches this watchdog's own command line and the wrapper, and
# the first check ran before the background child registered -> relaunch
# storm (5 pool-2 orchestrators at once on one GPU). Every relaunch reaps
# the previous orchestrator group first, so the pool width stays bounded.
set -u
M=scripts
S=${MVC_BIO_STUDY:-$HOME/src/model-validation-central/studies/atomjepa2dbio}
C=${MVC_BIO_CHEMMELEON:-$HOME/model-development/chemeleon/models/atomjepa_2d}
PYM=${MVC_BIO_MVC_PY:-$HOME/miniconda3/envs/mvc/bin/python}
LOG=$S/logs/watchdog.log
echo "watchdog start $(date)" >> "$LOG"

count_st()  { ls "$S"/predictions/*/bio2d_st/*.csv 2>/dev/null | wc -l; }
count_mt()  { ls "$S"/predictions/*/bio2d_mt/*.csv 2>/dev/null | wc -l; }

run_stage() {            # $1=script $2=statusfile $3=done-marker $4=count fn $5=target
  local script=$1 status=$2 done=$3 cntf=$4 target=$5
  local opid
  bash "$C/$M/$script" 2 >> "$S/logs/${script%.sh}.out" 2>&1 &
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
      bash "$C/$M/$script" 2 >> "$S/logs/${script%.sh}.out" 2>&1 &
      opid=$!
    fi
    sleep 60
  done
  echo "$(date): $script stage done $(date)" >> "$LOG"
}

# --- stage 1: ST sweep (375 cells)
run_stage run_mvc_bio_st_sweep.sh sweep_status_bio_st.txt "SWEEP DONE" count_st 375
echo "ST sweep complete $(date)" >> "$LOG"

# --- stage 2: audit ST (integrity guard: one CSV per expected cell)
cd "$C" && $PYM $M/mvc_audit_cells_bio.py st > "$S/audit_bio_st.txt" 2>&1
head -1 "$S/audit_bio_st.txt" >> "$LOG"

# --- stage 3: MT sweep (150 cells)
run_stage run_mvc_bio_mt_sweep.sh sweep_status_bio_mt.txt "MT SWEEP DONE" count_mt 150
echo "MT sweep complete $(date)" >> "$LOG"

# --- stage 4: audit + score full panel
cd "$C" && $PYM $M/mvc_audit_cells_bio.py mt > "$S/audit_bio_mt.txt" 2>&1
head -1 "$S/audit_bio_mt.txt" >> "$LOG"
cd "$S"
for ds in biogen expansion; do
  echo "== score $ds $(date)" >> "$LOG"
  ADME_DATASET=$ds $PYM 05_collect_metrics.py >> "$S/logs/score_$ds.log" 2>&1 \
    && ADME_DATASET=$ds $PYM 06_report.py >> "$S/logs/score_$ds.log" 2>&1 \
    && echo "scored $ds rc=0 $(date)" >> "$LOG" \
    || echo "scored $ds FAILED $(date)" >> "$LOG"
done
$PYM 07_summary.py >> "$S/logs/score_summary.log" 2>&1 \
  && echo "07_summary rc=0 $(date)" >> "$LOG" || echo "07_summary FAILED $(date)" >> "$LOG"
echo "WATCHDOG ALL DONE $(date)" >> "$LOG"
