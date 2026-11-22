#!/bin/bash
# Chain: wait for the main GPU pipeline to finish, then
#  1) regenerate analysis artifacts (GraphTM.md x2, notebooks, compares)
#  2) G8/G9 sanitizer gates (GPU)
#  3) full pytest (GPU)
set -u
cd "$(dirname "$0")/.."
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
while ! grep -q '=== PIPELINE DONE ===' output/pipeline.log 2>/dev/null; do sleep 60; done
echo "[tail] pipeline finished; analysis + gates" >> output/stress/gate/results.txt

bash scripts/run_large_analysis.sh > output/large_analysis.log 2>&1
echo "analysis rc=$?" >> output/stress/gate/results.txt

bash scripts/stress_gate2.sh
echo "GATE2 appended" >> output/stress/gate/results.txt

$PY -m pytest test_capacity_stress.py -q > output/stress/gate/pytest_capacity.log 2>&1
echo "pytest_capacity rc=$?" >> output/stress/gate/results.txt
tail -2 output/stress/gate/pytest_capacity.log >> output/stress/gate/results.txt
$PY -m pytest . -q > output/stress/gate/pytest_full.log 2>&1
echo "pytest_full rc=$?" >> output/stress/gate/results.txt
tail -2 output/stress/gate/pytest_full.log >> output/stress/gate/results.txt
echo "ALL DONE" >> output/stress/gate/results.txt
