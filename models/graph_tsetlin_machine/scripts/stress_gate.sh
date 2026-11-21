#!/bin/bash
# GraphTM stress gate (CAPACITY_REPORT evidence). Strictly sequential, one GPU job.
# Usage: bash scripts/stress_gate.sh [outdir]
cd /home/jackson/chemeleon-working/models/graph_tsetlin_machine
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
SAN=/home/jackson/miniforge3/envs/graph-tm/lib/python3.11/site-packages/nvidia/cu13/bin/compute-sanitizer
OUT=${1:-output/stress/gate}
mkdir -p $OUT
peak() { nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits; }

run() {  # run <tag> <args...>
  local tag=$1; shift
  # sample nvidia-smi every 2s DURING the run (peak used by the kernel
  # context only exists while the process lives)
  ( local p=0; while kill -0 $$ 2>/dev/null; do
      p=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits); echo $p; sleep 2;
    done > /tmp/vram_$tag.txt ) &
  local mon=$!
  timeout 1800 $PY scripts/dev_stress_2000.py "$@" > $OUT/${tag}.log 2>&1
  local rc=$?
  sleep 3; kill $mon 2>/dev/null; wait $mon 2>/dev/null
  local p1=$(sort -n /tmp/vram_$tag.txt 2>/dev/null | tail -1)
  echo "$tag rc=$rc vram_peak_miB=${p1:-NA} result=$(grep '^{' $OUT/${tag}.log | tail -1)" >> $OUT/results.txt
  if [ $rc -ne 0 ]; then tail -3 $OUT/${tag}.log >> $OUT/results.txt; fi
}

echo "=== GATE 1: 2000 clauses x 3360 x 25 epochs, 20 consecutive runs" >> $OUT/results.txt
for i in $(seq 1 20); do run g1_$i 2000 25 2 rich cls $((41 + i)); done

echo "=== GATE 2: 10000 clauses x 3360 x 25 epochs, 5 consecutive runs" >> $OUT/results.txt
for i in 1 2 3 4 5; do run g2_$i 10000 25 2 rich cls $((100 + i)); done

echo "=== GATE 3: 4000 clauses x 3360 x 25 epochs, 5 consecutive runs" >> $OUT/results.txt
for i in 1 2 3 4 5; do run g3_$i 4000 25 2 rich cls $((200 + i)); done

echo "=== GATE 4: regression rtm (K=16 banks) 2000 clauses, 5 runs" >> $OUT/results.txt
for i in 1 2 3 4 5; do run g4_$i 2000 25 2 rich reg $((300 + i)); done

echo "=== GATE 5: depth 3 at 2000 clauses, 5 runs" >> $OUT/results.txt
for i in 1 2 3 4 5; do run g5_$i 2000 25 3 rich cls $((400 + i)); done

echo "=== GATE 6: compute-sanitizer memcheck on 2000-clause 25-epoch run" >> $OUT/results.txt
timeout 3600 $SAN --tool memcheck --launch-timeout 3600 $PY scripts/dev_stress_2000.py 2000 25 2 rich cls 42 > $OUT/g6_sanitizer.log 2>&1
rc=$?
grep -E 'ERROR SUMMARY|Invalid' $OUT/g6_sanitizer.log | head -5 >> $OUT/results.txt
echo "g6_sanitizer rc=$rc" >> $OUT/results.txt

echo "=== GATE 7: compute-sanitizer on regression 2000-clause run (K=16)" >> $OUT/results.txt
timeout 3600 $SAN --tool memcheck --launch-timeout 3600 $PY scripts/dev_stress_2000.py 2000 25 2 rich reg 42 > $OUT/g7_sanitizer_reg.log 2>&1
rc=$?
grep -E 'ERROR SUMMARY|Invalid' $OUT/g7_sanitizer_reg.log | head -5 >> $OUT/results.txt
echo "g7_sanitizer rc=$rc" >> $OUT/results.txt

echo "GATE DONE" >> $OUT/results.txt
