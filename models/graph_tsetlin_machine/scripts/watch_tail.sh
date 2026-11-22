#!/bin/bash
# Watcher: after the large sweep + analysis chain finishes (SWEEP3 RC= +
# ANALYSIS RC= in master3/large_analysis logs), run G8/G9 sanitizer gates
# and the full pytest suites.
cd /home/jackson/chemeleon-working/models/graph_tsetlin_machine
while ! grep -q 'ANALYSIS RC=' output/large_analysis.log 2>/dev/null; do sleep 60; done
echo "[watch] analysis chain done" >> output/stress/gate/results.txt
bash scripts/stress_gate2.sh
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
$PY -m pytest test_capacity_stress.py -q > output/stress/gate/pytest_capacity.log 2>&1
echo "pytest_capacity rc=$?" >> output/stress/gate/results.txt
tail -2 output/stress/gate/pytest_capacity.log >> output/stress/gate/results.txt
$PY -m pytest . -q > output/stress/gate/pytest_full.log 2>&1
echo "pytest_full rc=$?" >> output/stress/gate/results.txt
tail -2 output/stress/gate/pytest_full.log >> output/stress/gate/results.txt
echo "ALL DONE" >> output/stress/gate/results.txt
