#!/bin/bash
# Chain: wait for the main pipeline to finish, then run G8/G9 sanitizer
# gates and the GPU capacity tests.
cd /home/jackson/chemeleon-working/models/graph_tsetlin_machine
while ! grep -q '=== PIPELINE DONE ===' output/pipeline.log 2>/dev/null; do sleep 60; done
bash scripts/stress_gate2.sh
echo "GATE2 appended" >> output/stress/gate/results.txt
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
$PY -m pytest test_capacity_stress.py -q > output/stress/gate/pytest_capacity.log 2>&1
echo "pytest_capacity rc=$?" >> output/stress/gate/results.txt
tail -2 output/stress/gate/pytest_capacity.log >> output/stress/gate/results.txt
$PY -m pytest . -q > output/stress/gate/pytest_full.log 2>&1
echo "pytest_full rc=$?" >> output/stress/gate/results.txt
tail -2 output/stress/gate/pytest_full.log >> output/stress/gate/results.txt
echo "ALL DONE" >> output/stress/gate/results.txt
