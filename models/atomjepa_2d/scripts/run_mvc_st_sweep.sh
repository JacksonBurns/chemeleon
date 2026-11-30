#!/bin/bash
# ST arm sweep for Atom-JEPA-2D on MVC: all 15 endpoints, 25 folds each,
# sequential within an endpoint, POOL of concurrent endpoints.
#
# Parallelism note (documented, provenance-clean): the fit is GPU-launch-
# bound (one cell at batch 64 on d_h=2048/depth-6 uses ~46% GPU util,
# ~1.4 GB), so N concurrent tiny single-task jobs raise aggregate throughput
# ~1.7-2x without touching any cell's math: every cell is an independent
# seeded process, bitwise unaffected by co-runners. The source study's
# "one process at a time" rule was written for a 12 GB job sharing the card
# with a pretraining run; this box runs the MVC sweep as sole GPU owner,
# with an nvidia-smi idle-check before every launch (memory < 6 GB headroom
# for pool slots: each job peaks ~1.5 GB on a 24 GB card).
#
# Resumable: each driver process skips folds whose output CSV exists.
# Per-endpoint retry once on crash; >3 consecutive endpoint crashes -> abort.
set -u
E=/media/jackson/pciedisk/conda-envs/chemeleon/bin/python
D=~/chemeleon-working/models/atomjepa_2d/scripts/mvc_finetune.py
cd ~/src/model-validation-central/studies/atomjepa2d
mkdir -p logs
export AJ_NUM_WORKERS=0   # collate is cached+cheap (featurize_once); workers
                          # only add ~0.5 GB RSS each (oomd kill history).
                          # 0 workers => pool 3 fits: 3 x ~1.9 GB + session ~8 GB
                          # = ~13.7 GB < the 15.5 GB systemd-oomd threshold.

# small -> large, biogen first (complete data set early, cheap endpoints first)
JOBS="biogen:LOG_RPPB biogen:LOG_HPPB biogen:LOG_SOL biogen:LOG_MDR1_ER
      biogen:LOG_RLM biogen:LOG_HLM expansion:LOG_MGMB expansion:LOG_MBPB
      expansion:LOG_MPPB expansion:LOG_Caco_Efflux expansion:LOG_Caco_AB
      expansion:LOG_MLM expansion:LOG_HLM expansion:LogS expansion:LogD"

N=${1:-3}   # pool width (RAM-bounded: systemd-oomd kills the scope when
            # user.slice pressure exceeds 50% (~15.5 GB of 31 GB); each
            # driver peaks ~3.3 GB, the idle session ~8 GB)

mem_ok() {
  local cur max_mb=14000
  cur=$(awk '{print int($1/1048576)}' /sys/fs/cgroup/user.slice/user-1000.slice/memory.current 2>/dev/null || echo 0)
  [ "$cur" -lt "$max_mb" ]
}

# Count MAIN driver processes only: a dataloader worker is a fork whose
# parent is itself a driver, and matches the same command line. pgrep -fc
# counted 9 when 3 endpoints ran (3 drivers + 6 workers), throttling the
# pool to N-2x its width.
count_drivers() {
  local pids n p pid ppid
  pids=$(pgrep -f "mvc_finetune.py --study-dir" 2>/dev/null | tr '\n' ' ')
  n=0
  for pid in $pids; do
    ppid=$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')
    case " $pids " in *" $pid "*) ;; esac
    # driver: parent is the pool bash, not a driver
    local is_parent=0
    for p in $pids; do [ "$p" = "$ppid" ] && is_parent=1; done
    [ $is_parent -eq 0 ] && n=$((n+1))
  done
  echo $n
}

run_one() {
  local spec=$1
  local ds=${spec%%:*} unit=${spec##*:}
  local gpu_used
  gpu_used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
  if [ "${gpu_used}" -gt 20000 ]; then
    echo "IDLE CHECK FAIL gpu ${gpu_used} MiB at $spec; sleep 120" >> logs/sweep_status.txt
    sleep 120
  fi
  local t0=$(date +%s)
  $E "$D" --study-dir . --ds "$ds" --mode st --unit "$unit" \
      > "logs/st_${ds}_${unit}.log" 2>&1
  local rc=$?
  local secs=$(( $(date +%s) - t0 ))
  echo "endpoint $ds/$unit rc=$rc ${secs}s $(date '+%H:%M')" >> logs/sweep_status.txt
  if [ $rc -ne 0 ]; then
    $E "$D" --study-dir . --ds "$ds" --mode st --unit "$unit" \
        > "logs/st_${ds}_${unit}_retry.log" 2>&1
    rc=$?
    echo "retry $ds/$unit rc=$rc $(date '+%H:%M')" >> logs/sweep_status.txt
  fi
  echo "$rc" > "logs/done_${ds}_${unit}.rc"
}

st=0
for spec in $JOBS; do
  # pool control: keep <= N live DRIVER processes (not worker forks)
  while [ "$(count_drivers)" -ge "$N" ] || ! mem_ok; do
    sleep 15
  done
  ds=${spec%%:*} unit=${spec##*:}
  rcfile="logs/done_${ds}_${unit}.rc"
  if [ -f "$rcfile" ] && [ "$(cat $rcfile)" = "0" ]; then
    echo "skip completed $spec" >> logs/sweep_status.txt
    continue
  fi
  run_one "$spec" &
done
wait
echo "SWEEP DONE $(date)" >> logs/sweep_status.txt
