#!/usr/bin/env bash
# Control passes for the GraphTM benchmark sweep (run AFTER the eval sweeps,
# strictly sequential, one GPU job at a time).
#  1. mean/median-constant baseline: all regression benchmarks (no fitting -> fast)
#  2. shuffled-label control: moleculeace all 5 seeds; polaris seed 42 (budget)
set -u
cd "$(dirname "$0")/.."
SWEEP=scripts/run_benchmark_sweep.py

echo "=== mean-baseline polaris (regression) ==="
python3 $SWEEP --benchmark-set polaris --out-dir output/benchmark_polaris \
  --seeds 42 117 709 1701 9001 --mode mean-baseline --tag polaris_meanbase \
  --benchmarks polaris/adme-fang-solu-1 polaris/adme-fang-rppb-1 polaris/adme-fang-hppb-1 \
    polaris/adme-fang-perm-1 polaris/adme-fang-rclint-1 polaris/adme-fang-hclint-1 \
    tdcommons/lipophilicity-astrazeneca tdcommons/ppbr-az tdcommons/clearance-hepatocyte-az \
    tdcommons/half-life-obach tdcommons/clearance-microsome-az tdcommons/vdss-lombardo \
    tdcommons/caco2-wang tdcommons/ld50-zhu

echo "=== mean-baseline moleculeace ==="
python3 $SWEEP --benchmark-set moleculeace --out-dir output/benchmark_moleculeace \
  --seeds 42 117 709 1701 9001 --mode mean-baseline --tag moleculeace_meanbase

echo "=== shuffled control polaris (seed 42, all benchmarks) ==="
python3 $SWEEP --benchmark-set polaris --out-dir output/benchmark_polaris \
  --seeds 42 --mode shuffled --tag polaris_shuffled42

echo "=== shuffled control moleculeace (all seeds) ==="
python3 $SWEEP --benchmark-set moleculeace --out-dir output/benchmark_moleculeace \
  --seeds 42 117 709 1701 9001 --mode shuffled --tag moleculeace_shuffled

echo "=== CONTROLS DONE rc=$? ==="
