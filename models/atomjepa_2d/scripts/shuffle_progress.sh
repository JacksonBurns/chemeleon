#!/usr/bin/env bash
# Progress snapshot for the shuffle_full sweep (safe to call repeatedly).
cd ~/chemeleon-working/models/atomjepa_2d || exit 1
LOG=output/sweep_shuffle_full/sweep.log
ok=$(grep -c "] OK " "$LOG" 2>/dev/null || echo 0)
fail=$(grep -c "] SKIP " "$LOG" 2>/dev/null || echo 0)
done=$(ls output/sweep_shuffle_full/per_seed/*.json 2>/dev/null | wc -l)
start=$(grep -m1 "SWEEP START" "$LOG" | sed 's/^\[//;s/\].*//')
last=$(tail -1 "$LOG")
echo "OK=$ok FAIL=$fail per_seed_files=$done start=$start"
echo "last: $last"
if [ -n "$start" ]; then
  now=$(date +%s); t0=$(date -d "$start" +%s 2>/dev/null)
  if [ -n "$t0" ] && [ "$done" -gt 0 ]; then
    el=$(( (now - t0) / 60 ))
    eta=$(( el * (290 - done) / done ))
    echo "elapsed=${el}min est_remaining=${eta}min"
  fi
fi
echo "gpu_used_mib=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)"
echo "proc: $(pgrep -f 'run_finetune_sweep.py.*shuffle_full' | head -1)"
