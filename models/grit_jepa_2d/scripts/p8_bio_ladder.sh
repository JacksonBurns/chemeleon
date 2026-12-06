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
# P3 pretrain outputs live in the MAIN checkout (worktrees share the repo,
# not output dirs) — the ladder's completion check reads metrics there.
OUT=/home/jackson/chemeleon-working/models/grit_jepa_2d/output/pretrain_grit_joint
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
[ -f "$NOTIFY.gate" ] || { echo "GRIT P8 BIO GATE (record only): $GATE — FULL launches unconditionally per standing auth (2026-12-05)."; touch "$NOTIFY.gate"; }
state "gate_${VERDICT:-none}_recorded"

# --- 5. FULL run (Jackson standing authorization: gate verdict is a RECORD,
#        not a control; FULL launches regardless of PASS/FAIL) ---
if [ ! -f "$FULL/encoder_step52238.pt" ]; then
  state full_running
  mkdir -p "$FULL"
  GRIT_STEP=684000 bash scripts/run_bio_g_full.sh > "$FULL/console.log" 2>&1
  [ -f "$FULL/encoder_step52238.pt" ] && { state full_done; log "FULL complete"; } || state full_FAILED
else
  state full_done
fi
if [ -f "$FULL/encoder_step52238.pt" ]; then
  SHA12=$(sha256sum "$FULL/encoder_step52238.pt" | cut -c1-12)
  echo "$SHA12" > "$FULL/ckpt.sha12"
  rsync -a --include='encoder_step*.pt' --include='latest.pt' --include='ckpt.sha12' --exclude='*' -e "ssh -o ConnectTimeout=20" \
    "$FULL/" "$R:$ESTES_CKPTS/bio_g_full/" 2>/dev/null \
    && ssh -o ConnectTimeout=20 $R "touch $ESTES_CKPTS/.bio_full_landed" 2>/dev/null
  [ -f "$NOTIFY.feedfull" ] || { echo "GRIT P8: bio FULL ckpts fed to Estes (sha $SHA12) — bio leaderboard (GPU0) + bio MVC (GPU1) auto-queued."; touch "$NOTIFY.feedfull"; }
fi

# --- 6. joint-GRIT MVC on the local card (runs AFTER FULL; the 684k joint
#        encoder sweeps the 15 endpoints x 25 + 6 families x 25 study arms
#        grit2d_st / grit2d_mt in studies/grit2dbio) ---
if [ -f "$FULL/encoder_step52238.pt" ]; then
  state mvc_joint_running
  export GPU=0 MG_PY=$PY
  export MVC_G_MVC_PY=$HOME/miniforge3/envs/mvc/bin/python
  export MVC_G_STUDY=$HOME/src/model-validation-central/studies/grit2dbio
  export CKPT=$OUT/encoder_step684000.pt
  export SHA=$(sha256sum "$OUT/encoder_step684000.pt" 2>/dev/null | cut -c1-12)
  export METHOD_ST=grit2d_st METHOD_MT=grit2d_mt
  bash scripts/run_mvc_g_watchdog.sh
  state mvc_joint_done
  [ -f "$NOTIFY.mvcjoint" ] || { echo "GRIT P8: joint MVC sweep DONE on local card (grit2d_st/mt in studies/grit2dbio)."; touch "$NOTIFY.mvcjoint"; }
fi
state ladder_done
