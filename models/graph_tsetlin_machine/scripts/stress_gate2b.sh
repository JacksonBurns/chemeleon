#!/bin/bash
# G9b: 10000-clause sanitizer pass at REDUCED epochs (2) so the memcheck run
# fits the wall clock (memcheck serializes launches ~15x; 25 epochs at 10k
# clauses ~ 5000s). If G9 (full 25-ep) completed, this just re-confirms.
cd /home/jackson/chemeleon-working/models/graph_tsetlin_machine
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
SAN=/home/jackson/miniforge3/envs/graph-tm/lib/python3.11/site-packages/nvidia/cu13/bin/compute-sanitizer
OUT=output/stress/gate
timeout 3300 $SAN --tool memcheck --launch-timeout 3600 $PY scripts/dev_stress_2000.py 10000 2 2 rich cls 42 > $OUT/g9b_sanitizer_10000_2ep.log 2>&1
rc=$?
echo "g9b rc=$rc $(grep 'ERROR SUMMARY' $OUT/g9b_sanitizer_10000_2ep.log | tail -1)" >> $OUT/results.txt
echo "GATE2B DONE" >> $OUT/results.txt
