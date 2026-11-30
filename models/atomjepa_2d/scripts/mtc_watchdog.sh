#!/bin/bash
# Watchdog for the MTC arm (phase-G pattern): run the sweep, relaunch the
# orchestrator if it dies while the predictions tree is incomplete, then
# audit + score (05/06/07). Logs every stage to logs/mtc_watchdog.log.
set -u
S=~/src/model-validation-central/studies/atomjepa2d
R=~/chemeleon-working/models/atomjepa_2d/scripts
PYM=/media/jackson/pciedisk/conda-envs/mvc/bin/python
LOG=$S/logs/mtc_watchdog.log
echo "mtc watchdog start $(date)" >> $LOG

count_mtc() {
  local n m
  n=$(ls $S/predictions/biogen/atomjepa2d_mtc/ 2>/dev/null | grep -c "_r.*_f.*\.csv$")
  m=$(ls $S/predictions/expansion/atomjepa2d_mtc/ 2>/dev/null | grep -c "_r.*_f.*\.csv$")
  echo $((n+m))
}

# --- stage 1: sweep with orchestrator-liveness relaunch
bash $R/run_mvc_mtc_sweep.sh 2 >> $S/logs/mtc_relaunch.log 2>&1
while ! grep -q "MTC SWEEP DONE" $S/logs/sweep_status_mtc.txt 2>/dev/null; do
  if ! pgrep -f run_mvc_mtc_sweep.sh > /dev/null; then
    c=$(count_mtc)
    if [ "$c" -ge 100 ]; then break; fi
    echo "$(date): MTC orchestrator dead at $c/100; relaunching pool 2" >> $LOG
    nohup bash $R/run_mvc_mtc_sweep.sh 2 >> $S/logs/mtc_relaunch.log 2>&1 &
  fi
  sleep 60
done
echo "MTC sweep complete $(count_mtc)/100 $(date)" >> $LOG

# --- stage 2: integrity audit
$PYM $R/mvc_audit_cells.py mtc > $S/audit_mtc.txt 2>&1
echo "audit rc=$? $(head -3 $S/audit_mtc.txt | tr '\n' ' ')" >> $LOG

# --- stage 3: score (collect + report + summary, both datasets)
cd $S
for ds in biogen expansion; do
  ADME_DATASET=$ds $PYM 05_collect_metrics.py > logs/mtc_score_collect_$ds.log 2>&1
  echo "05 $ds rc=$? $(date +%H:%M)" >> $LOG
  ADME_DATASET=$ds $PYM 06_report.py > logs/mtc_score_report_$ds.log 2>&1
  echo "06 $ds rc=$? $(date +%H:%M)" >> $LOG
done
$PYM 07_summary.py > logs/mtc_score_summary.log 2>&1
echo "07 rc=$? $(date +%H:%M)" >> $LOG
echo "MTC WATCHDOG ALL DONE $(date)" >> $LOG
