#!/bin/bash
# 20 consecutive 2000-clause x 3360-graph x 25-epoch fit runs; log per-run rc.
cd /home/jackson/chemeleon-working/models/graph_tsetlin_machine
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
mkdir -p output/stress/loop
NCRASH=0; NOK=0
for i in $(seq 1 20); do
  SEED=$((41 + i))
  $PY scripts/dev_stress_2000.py 2000 25 2 rich cls $SEED > output/stress/loop/run_$i.log 2>&1
  RC=$?
  echo "run=$i rc=$RC $(tail -1 output/stress/loop/run_$i.log)" >> output/stress/loop/results.txt
  if [ $RC -ne 0 ]; then NCRASH=$((NCRASH+1)); fi
  NOK=$((NOK+1))
done
echo "DONE ok=$NOK crashes=$NCRASH" >> output/stress/loop/results.txt
