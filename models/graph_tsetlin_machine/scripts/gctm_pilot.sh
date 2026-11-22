#!/usr/bin/env bash
# Copyright (c) 2026 Jackson Burns. MIT license.
# GCTM hidden-test pilots (seed 42, evaluate.py protocol, ledger
# source=evaluate_gctm:gctm-pilot). ONLY run after the dev-proxy decision
# gate PASSES (scripts/gctm_digest.py). Strictly sequential (CPU box);
# logs to files (buffered-stdout pitfall).
set -u
cd "$(dirname "$0")/.."
OUT=output/gctm
mkdir -p "$OUT"

run() { # run <benchmark-set> <benchmark> <max-nodes> [extra args...]
  local bs="$1" bm="$2" w="$3"; shift 3
  echo "=== pilot $bm (W=$w) $(date) ===" >> "$OUT/pilot.log"
  BENCHMARK_SET="$bs" conda run --no-capture-output -n graph-tm \
    python evaluate.py "$OUT/pilot_$bm" --impl gctm --benchmarks "$bm" \
    --seeds 42 --gctm-max-nodes "$w" --sweep-tag gctm-pilot \
    --head-features all --gctm-head readout "$@" \
    > "$OUT/pilot_$bm.log" 2>&1
  echo "=== pilot $bm rc=$? $(date) ===" >> "$OUT/pilot.log"
}

# classification (polaris): dili W=64, bbb W=32, herg W=58
run polaris tdcommons/dili 64
run polaris tdcommons/bbb-martins 32
run polaris tdcommons/herg 58
# regression polaris: lipo (150 clauses, 10 ep, 2 banks via TM env knobs)
TM_CLAUSES=150 TM_EPOCHS=10 TM_NTHRESH=2 run polaris tdcommons/lipophilicity-astrazeneca 48
# regression moleculeace: 1862 (300/15/3), 4005 (300/15/3)
TM_CLAUSES=300 TM_EPOCHS=15 TM_NTHRESH=3 run moleculeace CHEMBL1862_Ki 48
TM_CLAUSES=300 TM_EPOCHS=15 TM_NTHRESH=3 run moleculeace CHEMBL4005_Ki 46
echo "ALL PILOTS DONE $(date)" >> "$OUT/pilot.log"
