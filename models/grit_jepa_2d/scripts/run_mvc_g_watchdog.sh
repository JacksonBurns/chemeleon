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
# --- dataset-split mode (2026-12-08): MVC_G_DS=biogen|expansion runs ONE
# half of the panel on this GPU so GPU0/GPU1 sweep in parallel after the
# bio leaderboard. TAG namespaces status/log files. Count targets scale to
# the half (biogen 6 endpoints x25 =150 ST, 3 fams x25 =75 MT; expansion
# 9x25 =225 ST, 3x25 =75 MT). Scoring (05/06/07) is claimed once, after
# BOTH halves finish, via the .mvc_g_scored marker.
DSF=${MVC_G_DS:-}
TAG=${MVC_G_TAG:-${DSF:+_$DSF}}
SUF="$TAG"
case "$DSF" in
  biogen)    T_ST=150; T_MT=75;;
  expansion) T_ST=225; T_MT=75;;
  *)         T_ST=375; T_MT=150;;
esac
count_st()  { ls "$S"/predictions/${DSF:-*}/"$MST"/*.csv 2>/dev/null | wc -l; }
count_mt()  { ls "$S"/predictions/${DSF:-*}/"$MMT"/*.csv 2>/dev/null | wc -l; }

# Pool width comes from MVC_G_POOL (default 1). The 2026-12-07 storm: this
# function hardcoded 2, so the sweep ran pool 2 on a co-tenant-contended GPU
# and OOM-retries piled 4 drivers onto 24 GB. Never hardcode the pool.
POOL=${MVC_G_POOL:-1}
run_stage() {            # $1=script $2=statusfile $3=done-marker $4=count fn $5=target
  local script=$1 status=$2 done=$3 cntf=$4 target=$5
  local opid
  GPU=${GPU:-1} bash "$C/$M/$script" "$POOL" >> "$S/logs/${script%.sh}${SUF}.out" 2>&1 &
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
      GPU=${GPU:-1} bash "$C/$M/$script" "$POOL" >> "$S/logs/${script%.sh}${SUF}.out" 2>&1 &
      opid=$!
    fi
    sleep 60
  done
  echo "$(date): $script stage done $(date)" >> "$LOG"
}

# --- stage 1: ST sweep (split: 150 biogen / 225 expansion / 375 full)
run_stage run_mvc_g_st_sweep.sh sweep_status_g_st${SUF}.txt "SWEEP DONE" count_st $T_ST 2
echo "ST sweep complete $DSF $(date)" >> "$LOG"

# --- stage 2: audit ST
cd "$C" && $PYM $M/mvc_audit_cells_g.py st > "$S/audit_g_st${SUF}.txt" 2>&1
head -1 "$S/audit_g_st${SUF}.txt" >> "$LOG"

# --- stage 3: MT sweep (split: 75 per dataset / 150 full)
run_stage run_mvc_g_mt_sweep.sh sweep_status_g_mt${SUF}.txt "MT SWEEP DONE" count_mt $T_MT 2
echo "MT sweep complete $DSF $(date)" >> "$LOG"

# --- stage 4: audit; scoring runs ONCE after BOTH split halves complete.
cd "$C" && $PYM $M/mvc_audit_cells_g.py mt > "$S/audit_g_mt${SUF}.txt" 2>&1
head -1 "$S/audit_g_mt${SUF}.txt" >> "$LOG"

ST_CELLS=$(ls "$S"/predictions/*/"$MST"/*.csv 2>/dev/null | wc -l)
MT_CELLS=$(ls "$S"/predictions/*/"$MMT"/*.csv 2>/dev/null | wc -l)
MARKER="$S/.mvc_g_scored"
if [ "$ST_CELLS" -ge 375 ] && [ "$MT_CELLS" -ge 150 ]; then
  if ( set -o noclobber; : > "$MARKER" ) 2>/dev/null; then
    echo "scoring: full panel $ST_CELLS ST + $MT_CELLS MT $(date)" >> "$LOG"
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
  else
    echo "other half claimed scoring; exiting $(date)" >> "$LOG"
  fi
else
  echo "split half done (panel $ST_CELLS/375 ST, $MT_CELLS/150 MT); scoring deferred $(date)" >> "$LOG"
fi
echo "WATCHDOG ALL DONE $(date)" >> "$LOG"
echo "MVC G DONE $(date)" >> "$LOG"
exit 0
