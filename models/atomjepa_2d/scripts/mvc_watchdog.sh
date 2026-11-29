#!/bin/bash
# Watchdog: when the ST sweep finishes, score it; then run the MT sweep and
# score that. Fully autonomous; logs every stage.
set -u
S=~/src/model-validation-central/studies/atomjepa2d
R=~/chemeleon-working/models/atomjepa_2d/scripts
PYM=/media/jackson/pciedisk/conda-envs/mvc/bin/python
LOG=$S/logs/watchdog.log
echo "watchdog start $(date)" >> $LOG

# --- stage 1: wait for ST sweep
while ! grep -q "SWEEP DONE" $S/logs/sweep_status.txt 2>/dev/null; do
  if ! pgrep -f run_mvc_st_sweep.sh > /dev/null; then
    # orchestrator died; check if the tree is complete
    n=$(ls $S/predictions/biogen/atomjepa2d_st/ 2>/dev/null | wc -l)
    m=$(ls $S/predictions/expansion/atomjepa2d_st/ 2>/dev/null | wc -l)
    if [ $((n+m)) -ge 375 ]; then break; fi
    echo "$(date): ST orchestrator dead at $n+$m; relaunching pool 2" >> $LOG
    nohup bash $R/run_mvc_st_sweep.sh 2 >> $S/logs/sweep_relaunch.log 2>&1 &
  fi
  sleep 60
done
echo "ST sweep complete $(date)" >> $LOG

# --- stage 2: audit + score ST
$PYM $R/mvc_audit_cells.py st > $S/audit_st.txt 2>&1
bash $R/score_mvc_st.sh > $S/logs/score_st.log 2>&1
echo "ST scored rc=$? $(date)" >> $LOG
head -1 $S/audit_st.txt >> $LOG

# --- stage 3: MT sweep
bash $R/run_mvc_mt_sweep.sh 2 >> $S/logs/mt_relaunch.log 2>&1
while ! grep -q "MT SWEEP DONE" $S/logs/sweep_status_mt.txt 2>/dev/null; do
  if ! pgrep -f run_mvc_mt_sweep.sh > /dev/null; then
    n=$(ls $S/predictions/biogen/atomjepa2d_mt/ 2>/dev/null | wc -l)
    m=$(ls $S/predictions/expansion/atomjepa2d_mt/ 2>/dev/null | wc -l)
    if [ $((n+m)) -ge 150 ]; then break; fi
    echo "$(date): MT orchestrator dead at $n+$m; relaunching pool 2" >> $LOG
    nohup bash $R/run_mvc_mt_sweep.sh 2 >> $S/logs/mt_relaunch.log 2>&1 &
  fi
  sleep 60
done
echo "MT sweep complete $(date)" >> $LOG

# --- stage 4: audit + score MT
$PYM $R/mvc_audit_cells.py mt > $S/audit_mt.txt 2>&1
bash $R/score_mvc_st.sh > $S/logs/score_mt.log 2>&1
echo "MT scored rc=$? $(date)" >> $LOG
head -1 $S/audit_mt.txt >> $LOG
for ds in biogen expansion; do
  ADME_DATASET=$ds $PYM ~/src/mvc-exploration/mvc_analysis.py \
    --focus atomjepa2d_mt --study-dir $S \
    --out ~/src/mvc-exploration/results_atomjepa2d_mt --min-folds 25 \
    > $S/logs/analysis_mt_$ds.log 2>&1 || true
done
echo "WATCHDOG ALL DONE $(date)" >> $LOG
