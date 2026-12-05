#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# P8 ladder (local RTX 6000): fires when the GRIT stage-1 pretrain (P3) is
# DONE, then runs the Bio ladder per BIO_G_RUNBOOK.md:
#   mini (5000 steps) -> gate arms -> [notify] -> FULL (52238 steps) ->
#   feed encoder ckpts to Estes.
# Jackson standing plan (2026-12-04): joint + bio benchmarks run on ALL
# relevant GPUs simultaneously (Estes GPU0 leaderboard + GPU1 axis/gate arms
# in parallel with the local bio pretrains).
# Detached launch (by the p3-endgame launcher, after P3 exits):
#   cd <worktree>/models/grit_jepa_2d
#   setsid nohup scripts/p8_bio_ladder.sh > output/p8_ladder_console.log 2>&1 &
set -u
cd "$(dirname "$0")/.."
MDIR=$(pwd)
OUT=$MDIR/output/pretrain_grit_joint
MINI=$MDIR/output/pretrain_bio_grit_mini
FULL=$MDIR/output/pretrain_bio_grit_full
FLAG=$MDIR/output/.p8_ladder_state
NOTIFY=$MDIR/output/.p8_notified
R="jwburns@estes.mit.edu"
ESTES_AXIS=/home/jwburns/model-development/chemeleon-grit/models/grit_jepa_2d/output/finetune_g/ckpt_axis
ESTES_PROX=/home/jwburns/model-development/chemeleon-grit/models/grit_jepa_2d/output/finetune_g/proxies_ego
ESTES_CKPTS=/home/jwburns/model-development/ckpts_grit
PY=$HOME/miniforge3/envs/chemeleon/bin/python

log() { echo "$(date '+%F %T') $*" >> "$FLAG.log"; }
state() { echo "$1" > "$FLAG"; log "STATE=$1"; }

# --- 0. wait for P3 completion (metrics step >= 684000, no live process) ---
while :; do
  LAST=$(tail -1 "$OUT/metrics.jsonl" 2>/dev/null | python3 -c 'import sys,json;print(json.loads(sys.stdin.read()).get("step",0))' 2>/dev/null)
  if [ "${LAST:-0}" -ge 684000 ] && ! pgrep -f "gritjepa2d/train.py --arch grit" >/dev/null; then
    break
  fi
  sleep 60
done
[ -f "$NOTIFY.p3done" ] || { echo "GRIT P3 DONE: 684k ckpt on disk; P8 bio ladder starting (mini now, Estes joint sweep fired in parallel)."; touch "$NOTIFY.p3done"; }
state p3_done

# --- 1. fire Estes: joint leaderboard (GPU0) + ego proxy gate arm (GPU1) ---
timeout 30 ssh -o ConnectTimeout=20 $R "screen -ls 2>/dev/null | grep -q grit_ladder || screen -dmS grit_ladder bash -c 'bash ~/model-development/chemeleon-grit/models/grit_jepa_2d/scripts/p8_estes_ladder.sh >> ~/model-development/chemeleon-grit/models/grit_jepa_2d/output/p8_estes_console.log 2>&1'" 2>/dev/null \
  && { log "estes ladder fired"; } || { log "estes fire FAILED (ladder cron will retry)"; }

# --- 2. MINI gate run (5000 steps, ~1-1.5 h) ---
if [ ! -f "$MINI/encoder_step5000.pt" ]; then
  state mini_running
  mkdir -p "$MINI"
  GRIT_STEP=684000 bash scripts/run_bio_g_mini.sh > "$MINI/console.log" 2>&1
  [ -f "$MINI/encoder_step5000.pt" ] || { state mini_FAILED; echo "GRIT P8 ALERT: mini died; no encoder_step5000.pt. Tail: $(tail -3 $MINI/console.log | tr '\n' ' ')"; exit 0; }
fi
log "mini complete"
state mini_done

# --- 3. gate arms: run mini-arm proxies on Estes GPU1 (ego arm runs there too;
#        the 6-proxy driver lives in the Estes grit clone) ---
state gate_arms_queued
# feed the mini encoder ckpt to Estes for proxy sweeps
rsync -a -e "ssh -o ConnectTimeout=20" "$MINI/encoder_step5000.pt" "$R:$ESTES_CKPTS/encoder_stepbio_g_mini.pt" 2>/dev/null \
  && ssh -o ConnectTimeout=20 $R "touch $ESTES_CKPTS/.bio_mini_landed" 2>/dev/null
log "mini ckpt fed to estes"

# --- 4. poll gate completion (Estes writes PROXY_DONE flags; gate runs there) ---
while :; do
  GATE=$(ssh -o ConnectTimeout=15 $R "cat $ESTES_PROX/gate_output.txt 2>/dev/null | tail -1" 2>/dev/null)
  [ -n "$GATE" ] && break
  sleep 300
done
VERDICT=$(echo "$GATE" | grep -o "PASS\|FAIL" | head -1)
echo "$GATE" > "$MDIR/output/.p8_gate_verdict"
[ -f "$NOTIFY.gate" ] || { echo "GRIT P8 BIO GATE: $GATE"; touch "$NOTIFY.gate"; }
state "gate_$VERDICT"

# --- 5. FULL run (pre-registered gate: launch only on PASS) ---
if [ "$VERDICT" = "PASS" ]; then
  if [ ! -f "$FULL/encoder_step52238.pt" ]; then
    state full_running
    mkdir -p "$FULL"
    GRIT_STEP=684000 bash scripts/run_bio_g_full.sh > "$FULL/console.log" 2>&1
    [ -f "$FULL/encoder_step52238.pt" ] && { state full_done; log "FULL complete"; } || state full_FAILED
  else
    state full_done
  fi
  # feed bio ckpts to Estes for the bio leaderboard (the Estes ladder watches
  # $ESTES_CKPTS/.bio_full_landed and queues GPU0 bio sweep after joint)
  if [ -f "$FULL/encoder_step52238.pt" ]; then
    rsync -a --include='encoder_step*.pt' --include='latest.pt' --exclude='*' -e "ssh -o ConnectTimeout=20" \
      "$FULL/" "$R:$ESTES_CKPTS/bio_g_full/" 2>/dev/null \
      && ssh -o ConnectTimeout=20 $R "touch $ESTES_CKPTS/.bio_full_landed" 2>/dev/null
    [ -f "$NOTIFY.feedfull" ] || { echo "GRIT P8: bio FULL ckpts fed to Estes — bio leaderboard (GPU0) auto-queued after the joint sweep."; touch "$NOTIFY.feedfull"; }
  fi
else
  log "gate FAIL: full NOT launched (pre-registered rule)"
fi
state ladder_done
