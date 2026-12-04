#!/bin/bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# Bio MVC watchdog (Estes): sequence ST -> audit -> MT -> audit -> score,
# relaunching any orchestrator that dies. Self-managing; log only.
#   screen -dmS mvc_bio bash run_mvc_bio_watchdog.sh
set -u
M=models/atomjepa_2d/scripts
S=${MVC_BIO_STUDY:-$HOME/src/model-validation-central/studies/atomjepa2dbio}
C=${MVC_BIO_CHEMMELEON:-$HOME/model-development/chemeleon/models/atomjepa_2d}
PYM=${MVC_BIO_MVC_PY:-$HOME/miniconda3/envs/mvc/bin/python}
LOG=$S/logs/watchdog.log
echo "watchdog start $(date)" >> "$LOG"

# --- stage 1: ST sweep
bash $C/$M/run_mvc_bio_st_sweep.sh 2 >> "$S/logs/st_relaunch.log" 2>&1 &
while ! grep -q "SWEEP DONE" "$S/logs/sweep_status_bio_st.txt" 2>/dev/null; do
  if ! pgrep -f run_mvc_bio_st_sweep.sh > /dev/null; then
    n=$(ls "$S"/predictions/*/bio2d_st/*.csv 2>/dev/null | wc -l)
    if [ "$n" -ge 375 ]; then break; fi
    echo "$(date): ST orchestrator dead at $n; relaunching pool 2" >> "$LOG"
    bash $C/$M/run_mvc_bio_st_sweep.sh 2 >> "$S/logs/st_relaunch.log" 2>&1 &
  fi
  sleep 60
done
echo "ST sweep complete $(date)" >> "$LOG"

# --- stage 2: audit + score ST (partial collect OK; MT not landed -> gated out)
cd "$C" && $PYM $M/mvc_audit_cells_bio.py st > "$S/audit_bio_st.txt" 2>&1
head -1 "$S/audit_bio_st.txt" >> "$LOG"

# --- stage 3: MT sweep
bash $C/$M/run_mvc_bio_mt_sweep.sh 2 >> "$S/logs/mt_relaunch.log" 2>&1 &
while ! grep -q "MT SWEEP DONE" "$S/logs/sweep_status_bio_mt.txt" 2>/dev/null; do
  if ! pgrep -f run_mvc_bio_mt_sweep.sh > /dev/null; then
    n=$(ls "$S"/predictions/*/bio2d_mt/*.csv 2>/dev/null | wc -l)
    if [ "$n" -ge 150 ]; then break; fi
    echo "$(date): MT orchestrator dead at $n; relaunching pool 2" >> "$LOG"
    bash $C/$M/run_mvc_bio_mt_sweep.sh 2 >> "$S/logs/mt_relaunch.log" 2>&1 &
  fi
  sleep 60
done
echo "MT sweep complete $(date)" >> "$LOG"

# --- stage 4: audit + score full panel
cd "$C" && $PYM $M/mvc_audit_cells_bio.py mt > "$S/audit_bio_mt.txt" 2>&1
head -1 "$S/audit_bio_mt.txt" >> "$LOG"
cd "$S"
for ds in biogen expansion; do
  echo "== collect $ds $(date)" >> "$LOG"
  ADME_DATASET=$ds $PYM 05_collect_metrics.py >> "$S/logs/score_$ds.log" 2>&1 \
    && ADME_DATASET=$ds $PYM 06_report.py >> "$S/logs/score_$ds.log" 2>&1 \
    && echo "scored $ds rc=0 $(date)" >> "$LOG" \
    || echo "scored $ds FAILED $(date)" >> "$LOG"
done
$PYM 07_summary.py >> "$S/logs/score_summary.log" 2>&1 \
  && echo "07_summary rc=0 $(date)" >> "$LOG" || echo "07_summary FAILED $(date)" >> "$LOG"
echo "WATCHDOG ALL DONE $(date)" >> "$LOG"
