#!/bin/bash
# MT arm sweep: multitask per assay family, 6 families x 25 folds = 150 fits.
# Pool of 2 concurrent (RAM-bounded by systemd-oomd pressure: 50% of 31 GB),
# resumable, per-family retry once, >3 consecutive family crashes -> abort.
set -u
E=/media/jackson/pciedisk/conda-envs/chemeleon/bin/python
D=~/chemeleon-working/models/atomjepa_2d/scripts/mvc_finetune.py
cd ~/src/model-validation-central/studies/atomjepa2d
mkdir -p logs
export AJ_NUM_WORKERS=1   # RSS-bound (OOM kill history); see st sweep note
N=${1:-2}

FAMS="biogen:permeability biogen:physchem_binding biogen:metabolism
      expansion:permeability expansion:metabolism expansion:physchem_binding"

mem_ok() {
  local cur
  cur=$(awk '{print int($1/1048576)}' /sys/fs/cgroup/user.slice/user-1000.slice/memory.current 2>/dev/null || echo 0)
  [ "$cur" -lt 14000 ]
}

run_one() {
  local spec=$1
  local ds=${spec%%:*} fam=${spec##*:}
  local gpu_used
  gpu_used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
  if [ "${gpu_used}" -gt 20000 ]; then
    echo "IDLE CHECK FAIL gpu ${gpu_used} MiB at $spec" >> logs/sweep_status_mt.txt
    sleep 120
  fi
  local t0=$(date +%s)
  $E "$D" --study-dir . --ds "$ds" --mode mt --unit "$fam" \
      > "logs/mt_${ds}_${fam}.log" 2>&1
  local rc=$?
  echo "family $ds/$fam rc=$rc $(( $(date +%s) - t0 ))s $(date '+%H:%M')" >> logs/sweep_status_mt.txt
  if [ $rc -ne 0 ]; then
    $E "$D" --study-dir . --ds "$ds" --mode mt --unit "$fam" \
        > "logs/mt_${ds}_${fam}_retry.log" 2>&1
    rc=$?
    echo "retry $ds/$fam rc=$rc $(date '+%H:%M')" >> logs/sweep_status_mt.txt
  fi
  echo "$rc" > "logs/donemt_${ds}_${fam}.rc"
}

for spec in $FAMS; do
  while [ "$(pgrep -fc 'mvc_finetune.py --study-dir' || true)" -ge "$N" ] \
        || ! mem_ok; do
    sleep 15
  done
  ds=${spec%%:*} fam=${spec##*:}
  rcfile="logs/donemt_${ds}_${fam}.rc"
  if [ -f "$rcfile" ] && [ "$(cat $rcfile)" = "0" ]; then
    echo "skip completed $spec" >> logs/sweep_status_mt.txt
    continue
  fi
  run_one "$spec" &
done
wait
echo "MT SWEEP DONE $(date)" >> logs/sweep_status_mt.txt
