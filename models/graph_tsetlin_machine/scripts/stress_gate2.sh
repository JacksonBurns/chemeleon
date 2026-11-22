#!/bin/bash
# G8/G9: compute-sanitizer memcheck on the outlier-node predict repro and the
# 10000-clause config (representative large-scale runs).
cd /home/jackson/chemeleon-working/models/graph_tsetlin_machine
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
SAN=/home/jackson/miniforge3/envs/graph-tm/lib/python3.11/site-packages/nvidia/cu13/bin/compute-sanitizer
OUT=output/stress/gate
mkdir -p $OUT
timeout 1200 $SAN --tool memcheck --launch-timeout 3600 $PY scripts/dev_repro_outlier.py > $OUT/g8_sanitizer_outlier.log 2>&1
echo "g8 rc=$? $(grep 'ERROR SUMMARY' $OUT/g8_sanitizer_outlier.log | tail -1)" >> $OUT/results.txt
timeout 3600 $SAN --tool memcheck --launch-timeout 3600 $PY scripts/dev_stress_2000.py 10000 25 2 rich cls 42 > $OUT/g9_sanitizer_10000.log 2>&1
echo "g9 rc=$? $(grep 'ERROR SUMMARY' $OUT/g9_sanitizer_10000.log | tail -1)" >> $OUT/results.txt
echo "GATE2 DONE" >> $OUT/results.txt
