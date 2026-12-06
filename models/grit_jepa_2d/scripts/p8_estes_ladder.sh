#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# P8 Estes ladder: fires when GRIT P3 completes (launched by the local
# p8_bio_ladder.sh inside screen 'grit_ladder'). Runs on ALL Estes GPUs
# simultaneously while the local box does GRIT-BIO mini+full:
#   GPU1 (bg): ego 6-proxy gate arm -> mini gate arm (on feed) -> 2-sigma gate
#   GPU0:      joint 684k leaderboard (polaris 28 + molace 30, 5 seeds,
#              eval + shuf42) -> bio_g leaderboard (on .bio_full_landed)
# All grids resumable (per_seed JSONs); nvidia-smi headroom gate inside the
# driver guards against co-tenant spikes. Provenance: frozen
# gritjepa2d_sweep_config.yaml (H.1.4 verbatim), seeds 42 117 709 1701 9001.
set -u
G=/home/jwburns/model-development/chemeleon-grit/models/grit_jepa_2d
cd "$G"
PY=/home/jwburns/miniconda3/envs/chemeleon/bin/python
# run_finetune_sweep_g.py spawns children via GJ_PY (default is the HOME box
# path -> exec-not-found on Estes). Export BOTH per remote-gpu-box-workflow.
export GJ_PY=$PY PY
CK=/home/jwburns/model-development/ckpts_grit
CKPT684=$CK/encoder_step684000.pt
ST=$G/output/p8_estes_state.log
CFG=gritjepa2d_sweep_config.yaml
BENCH="polaris/pkis2-ret-wt-cls-v2 tdcommons/pgp-broccatelli tdcommons/ames CHEMBL1862_Ki CHEMBL4005_Ki tdcommons/herg"
log() { echo "$(date '+%F %T') $*" >> "$ST"; }
flag() { touch "$G/output/p8_estes.$1"; log "FLAG $1"; }

# wait for the 684k feed (esotes-ckpt-feed cron ships it when P3 ends)
for i in $(seq 1 720); do [ -f "$CKPT684" ] && break; sleep 60; done
[ -f "$CKPT684" ] || { log "FATAL: 684k ckpt never arrived (12h)"; exit 1; }

# --- GPU1 (bg): gate arms + gate, then bio-MVC when the bio ckpt lands ---
(
  export CUDA_VISIBLE_DEVICES=1
  $PY scripts/run_finetune_sweep_g.py --benchmark-set all --benchmarks $BENCH \
    --out-dir output/finetune_g/proxies_ego --ckpts "$CKPT684" --seeds 42 \
    --impl pretrained --params-yaml $CFG --mode eval --tag proxies_grit_ego \
    --timeout 1800 >> output/finetune_g/proxies_ego.log 2>&1 \
    && flag ego_proxies_done
  for i in $(seq 1 240); do [ -f "$CK/encoder_stepbio_g_mini.pt" ] && break; sleep 60; done
  if [ -f "$CK/encoder_stepbio_g_mini.pt" ]; then
    $PY scripts/run_finetune_sweep_g.py --benchmark-set all --benchmarks $BENCH \
      --out-dir output/finetune_g/proxies_bio_g_mini --ckpts "$CK/encoder_stepbio_g_mini.pt" \
      --seeds 42 --impl pretrained --params-yaml $CFG --mode eval \
      --tag proxies_bio_g_mini --timeout 1800 >> output/finetune_g/proxies_bio_g_mini.log 2>&1
    mkdir -p output/finetune_g/proxies_ego
    $PY scripts/bio_mini_g_gate.py \
      --mini output/finetune_g/proxies_bio_g_mini \
      --ego  output/finetune_g/proxies_ego \
      > output/finetune_g/proxies_ego/gate_output.txt 2>&1
    flag gate_done
    log "GATE (record only): $(grep -o 'PASS\|FAIL' output/finetune_g/proxies_ego/gate_output.txt | head -1)"
  else
    mkdir -p output/finetune_g/proxies_ego
    echo "GATE NOT RUN: mini ckpt feed timed out (4h)" > output/finetune_g/proxies_ego/gate_output.txt
    flag gate_timeout
  fi

  # --- bio-MVC sweep on GPU1: starts the moment the bio ckpt lands ---
  for i in $(seq 1 1800); do [ -f "$CK/.bio_full_landed" ] && break; sleep 60; done
  CKPTBIO=$CK/bio_g_full/encoder_step52238.pt
  if [ -f "$CKPTBIO" ]; then
    SHA=$(cat "$CK/bio_g_full/ckpt.sha12" 2>/dev/null || sha256sum "$CKPTBIO" | cut -c1-12)
    GPU=1 MVC_G_STUDY=$HOME/src/model-validation-central/studies/grit2dbio \
    CKPT=$CKPTBIO SHA=$SHA METHOD_ST=grit2dbio_st METHOD_MT=grit2dbio_mt \
    MG_PY=$PY \
      bash scripts/run_mvc_g_watchdog.sh >> output/p8_mvc_g_console.log 2>&1
    flag mvc_bio_done
  else
    log "WARN: bio_full feed never landed (30h) — bio MVC SKIPPED"
  fi
) &
G1=$!

# --- GPU0: joint leaderboard (sequential: polaris, molace, shuf controls) ---
export CUDA_VISIBLE_DEVICES=0
LB=output/finetune_g/leaderboard_joint
for SET in polaris moleculeace; do
  $PY scripts/run_finetune_sweep_g.py --benchmark-set $SET --out-dir $LB \
    --ckpts "$CKPT684" --seeds 42 117 709 1701 9001 --impl pretrained \
    --params-yaml $CFG --mode eval --tag "grit_leaderboard_joint" --timeout 1800 \
    >> $LB.log 2>&1 || log "WARN joint $SET rc=$?"
done
for SET in polaris moleculeace; do
  $PY scripts/run_finetune_sweep_g.py --benchmark-set $SET --out-dir $LB \
    --ckpts "$CKPT684" --seeds 42 --impl pretrained --params-yaml $CFG \
    --mode shuffled --tag "grit_leaderboard_joint_shuf42" --timeout 1800 \
    >> $LB.log 2>&1 || log "WARN shuf $SET rc=$?"
done
flag joint_leaderboard_done

# --- GPU0: bio_g leaderboard when the full bio ckpt is fed ---
for i in $(seq 1 1800); do [ -f "$CK/.bio_full_landed" ] && break; sleep 60; done
CKPTBIO=$CK/bio_g_full/encoder_step52238.pt
if [ -f "$CKPTBIO" ]; then
  LB2=output/finetune_g/leaderboard_bio_g
  for SET in polaris moleculeace; do
    $PY scripts/run_finetune_sweep_g.py --benchmark-set $SET --out-dir $LB2 \
      --ckpts "$CKPTBIO" --seeds 42 117 709 1701 9001 --impl pretrained \
      --params-yaml $CFG --mode eval --tag "grit_leaderboard_bio_g" --timeout 1800 \
      >> $LB2.log 2>&1 || log "WARN bio $SET rc=$?"
  done
  for SET in polaris moleculeace; do
    $PY scripts/run_finetune_sweep_g.py --benchmark-set $SET --out-dir $LB2 \
      --ckpts "$CKPTBIO" --seeds 42 --impl pretrained --params-yaml $CFG \
      --mode shuffled --tag "grit_leaderboard_bio_g_shuf42" --timeout 1800 \
      >> $LB2.log 2>&1 || log "WARN bio shuf $SET rc=$?"
  done
  flag bio_leaderboard_done
else
  log "WARN: bio_full feed never landed (30h) — bio leaderboard SKIPPED"
fi

wait $G1
log "P8 ESTES LADDER ALL DONE"
flag ladder_done
exit 0
