#!/bin/bash
# Resume chain: after hpopt2 step2 (polaris proxies) completes ->
# params yaml -> large sweep (resumable; eval/shuffled phases; mean-baselines
# already done) -> verify/summarize -> analysis regeneration -> G8/G9 + pytest.
set -u
cd "$(dirname "$0")/.."
export PATH=/home/jackson/miniforge3/bin:$PATH
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
LOG=output/resume.log
log() { echo "[$(date '+%F %T')] $*" >> $LOG; }

log "RESUME START: waiting for STEP2 DONE"
while ! grep -q 'STEP2 DONE' output/hpopt2/step2.log 2>/dev/null; do sleep 30; done
log "step2 done; trials=$(wc -l < output/hpopt2/trials.jsonl)"

log "=== params map"
$PY scripts/make_tuned_params.py hpopt_best_large.yaml \
   output/tuned_params_large.yaml output/tuned_params_large_moleculeace.yaml \
   >> output/large_params.log 2>&1
log "params rc=$?"
cat output/tuned_params_large.yaml | head -20 >> $LOG

log "=== large sweep (resumable)"
bash scripts/run_large_sweep.sh >> output/large_sweep_master2.log 2>&1
log "sweep rc=$? (details output/benchmark_*_large/sweep.log)"

log "=== verify"
$PY scripts/verify_sweep.py output/benchmark_polaris_large polaris polaris_large_eval >> output/verify_large.log 2>&1
echo "verify polaris rc=$?" >> $LOG
$PY scripts/verify_sweep.py output/benchmark_moleculeace_large moleculeace molace_large_eval >> output/verify_large.log 2>&1
echo "verify molace rc=$?" >> $LOG

log "=== analysis regeneration"
bash scripts/run_large_analysis.sh > output/large_analysis.log 2>&1
log "analysis rc=$?"

log "=== G8/G9 + pytest"
bash scripts/stress_gate2.sh
$PY -m pytest test_capacity_stress.py -q > output/stress/gate/pytest_capacity.log 2>&1
echo "pytest_capacity rc=$?" >> $LOG
tail -2 output/stress/gate/pytest_capacity.log >> $LOG
$PY -m pytest . -q > output/stress/gate/pytest_full.log 2>&1
echo "pytest_full rc=$?" >> $LOG
tail -2 output/stress/gate/pytest_full.log >> $LOG
log "=== RESUME DONE ==="
