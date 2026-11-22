#!/usr/bin/env bash
# Chained GPU pipeline (strictly sequential, single GPU):
#  0) wait for the stress gate to finish
#  1) vram/throughput probe (CAPACITY_REPORT evidence)
#  2) hpopt2 (large-scale hyperparameter search)
#  3) full benchmark sweeps at the large tuned params (+ controls)
# Logs to files (buffered-stdout pitfall). Resumable.
set -u
cd "$(dirname "$0")/.."
GATE=output/stress/gate/results.txt
PIPE=output/pipeline.log
log() { echo "[$(date '+%F %T')] $*" >> $PIPE; }

log "PIPELINE START"
log "waiting for stress gate"
while ! grep -q 'GATE DONE' $GATE 2>/dev/null; do sleep 30; done
log "gate complete; crashes: $(grep -c 'rc=[^0]' $GATE) nonzero-rc lines of $(grep -c 'rc=' $GATE)"

PY=/home/jackson/miniforge3/envs/graph-tm/bin/python

log "=== 1) vram/throughput probe"
$PY scripts/dev_vram_probe.py 5 >> output/stress/vram_probe.log 2>&1
log "probe rc=$?"

log "=== 2) hpopt2 (96 trials + 8 defaults)"
bash scripts/run_hpopt2.sh
grep -c '' output/hpopt2/trials.jsonl | xargs echo hpopt2 trial lines: >> $PIPE
log "hpopt2 done rc=$?"

log "=== 3) tuned large params map"
$PY scripts/make_tuned_params.py hpopt_best_large.yaml \
   output/tuned_params_large.yaml output/tuned_params_large_moleculeace.yaml \
   >> output/large_params.log 2>&1
log "params rc=$? : $(cat output/large_params.log | grep 'cls params\|molace reg params' | head -2)"

log "=== 4) large sweep"
bash scripts/run_large_sweep.sh >> output/large_sweep_master.log 2>&1
log "sweep rc=$? (see output/benchmark_*_large/sweep.log)"

log "=== PIPELINE DONE ==="
