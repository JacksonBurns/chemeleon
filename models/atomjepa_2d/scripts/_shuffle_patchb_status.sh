#!/usr/bin/env bash
# Phase G step 4 monitor: report the shuffle-patchb launch state (log lines,
# PID of the training python, SHUFFLED-TARGET presence, step progress).
cd "$(dirname "$0")/.."
LOG=output/pretrain_patchb_shuffle/console.log
echo "=== head ==="; head -5 "$LOG"
echo "=== SHUFFLED-TARGET line ==="; grep -c "SHUFFLED-TARGET" "$LOG"
echo "=== last step line ==="; grep -o "\[step [0-9]*/684000\]" "$LOG" | tail -1
echo "=== tail -3 ==="; tail -3 "$LOG"
echo "=== train python PID(s) ==="
ps -eo pid,ppid,etime,cmd --no-headers | grep "[a]tomjepa2d.train" | grep -v "conda run" | head -3
