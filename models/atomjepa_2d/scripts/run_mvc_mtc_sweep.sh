#!/bin/bash
# MTC arm sweep: Atom-JEPA-2D MT Custom, 3 expansion families + 1 biogen
# family (all 6 endpoints), x 25 repeats-folds = 100 fits.
# Pool of 2 concurrent (RAM-bounded by systemd-oomd: 50% of 31 GB; mt history),
# resumable (driver skips existing CSVs), per-family retry once, .rc files.
set -u
E=/media/jackson/pciedisk/conda-envs/chemeleon/bin/python
D=~/chemeleon-working/models/atomjepa_2d/scripts/mvc_finetune_mtc.py
cd ~/src/model-validation-central/studies/atomjepa2d
mkdir -p logs
export AJ_NUM_WORKERS=0   # RSS-bound (OOM kill history); see st sweep note
N=${1:-2}

FAMS="expansion:metabolism expansion:permeability
      expansion:physchem_binding biogen:all"

mem_ok() {
  local cur
  cur=$(awk '{print int($1/1048576)}' /sys/fs/cgroup/user.slice/user-1000.slice/memory.current 2>/dev/null || echo 0)
  [ "$cur" -lt 14000 ]
}

# Main-driver count (not dataloader worker forks -- see st sweep note).
count_drivers() {
  local pids n p pid ppid is_parent
  pids=$(pgrep -f "mvc_finetune_mtc.py --study-dir" 2>/dev/null | tr '\n' ' ')
  n=0
  for pid in $pids; do
    ppid=$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')
    is_parent=0
    for p in $pids; do [ "$p" = "$ppid" ] && is_parent=1; done
    [ $is_parent -eq 0 ] && n=$((n+1))
  done
  echo $n
}

run_one() {
  local spec=$1
  local ds=${spec%%:*} fam=${spec##*:}
  local gpu_used
  gpu_used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
  if [ "${gpu_used}" -gt 20000 ]; then
    echo "IDLE CHECK FAIL gpu ${gpu_used} MiB at $spec" >> logs/sweep_status_mtc.txt
    sleep 120
  fi
  local t0=$(date +%s)
  $E "$D" --study-dir . --ds "$ds" --unit "$fam" \
      > "logs/mtc_${ds}_${fam}.log" 2>&1
  local rc=$?
  echo "family $ds/$fam rc=$rc $(( $(date +%s) - t0 ))s $(date '+%H:%M')" >> logs/sweep_status_mtc.txt
  if [ $rc -ne 0 ]; then
    $E "$D" --study-dir . --ds "$ds" --unit "$fam" \
        > "logs/mtc_${ds}_${fam}_retry.log" 2>&1
    rc=$?
    echo "retry $ds/$fam rc=$rc $(date '+%H:%M')" >> logs/sweep_status_mtc.txt
  fi
  echo "$rc" > "logs/donemtc_${ds}_${fam}.rc"
}

for spec in $FAMS; do
  while [ "$(count_drivers)" -ge "$N" ] || ! mem_ok; do
    sleep 15
  done
  ds=${spec%%:*} fam=${spec##*:}
  rcfile="logs/donemtc_${ds}_${fam}.rc"
  if [ -f "$rcfile" ] && [ "$(cat $rcfile)" = "0" ]; then
    echo "skip completed $spec" >> logs/sweep_status_mtc.txt
    continue
  fi
  run_one "$spec" &
done
wait
echo "MTC SWEEP DONE $(date)" >> logs/sweep_status_mtc.txt
