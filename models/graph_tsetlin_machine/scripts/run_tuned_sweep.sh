#!/usr/bin/env bash
# Tuned full benchmark sweep (hpopt per-family bests applied per task family),
# strictly sequential on the single GPU. Eval first (polaris, moleculeace),
# then controls (constant baselines, shuffled-label), then verification +
# summary. Resumable: run_benchmark_sweep skips cells present in the
# results json. Logs go to files (buffered-stdout pitfall).
set -u
cd "$(dirname "$0")/.."
SWEEP=scripts/run_benchmark_sweep.py
ENV=graph-tm
SEEDS="42 117 709 1701 9001"

echo "=== 1/6 polaris eval (tuned per-family params, 28x5) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set polaris \
  --out-dir output/benchmark_polaris_tuned \
  --params-yaml output/tuned_params.yaml \
  --seeds $SEEDS --impl single --clauses 1000 --retry-clauses 500 \
  --mode eval --tag polaris_tuned_eval

echo "=== 2/6 moleculeace eval (tuned, 30x5) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set moleculeace \
  --out-dir output/benchmark_moleculeace_tuned \
  --params-yaml output/tuned_params_moleculeace.yaml \
  --seeds $SEEDS --impl single --clauses 1000 --retry-clauses 500 \
  --mode eval --tag molace_tuned_eval

echo "=== 3/6 polaris mean/median-constant baselines (regression only) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set polaris \
  --out-dir output/benchmark_polaris_tuned --seeds $SEEDS \
  --mode mean-baseline --tag polaris_tuned_meanbase \
  --benchmarks polaris/pkis2-ret-wt-reg-v2 polaris/pkis2-kit-wt-reg-v2 \
    polaris/pkis2-egfr-wt-reg-v2 \
    polaris/adme-fang-solu-1 polaris/adme-fang-rppb-1 polaris/adme-fang-hppb-1 \
    polaris/adme-fang-perm-1 polaris/adme-fang-rclint-1 polaris/adme-fang-hclint-1 \
    tdcommons/lipophilicity-astrazeneca tdcommons/ppbr-az tdcommons/clearance-hepatocyte-az \
    tdcommons/half-life-obach tdcommons/clearance-microsome-az tdcommons/vdss-lombardo \
    tdcommons/caco2-wang tdcommons/ld50-zhu

echo "=== 4/6 moleculeace mean/median-constant baselines ==="
conda run -n $ENV python3 $SWEEP --benchmark-set moleculeace \
  --out-dir output/benchmark_moleculeace_tuned --seeds $SEEDS \
  --mode mean-baseline --tag molace_tuned_meanbase

echo "=== 5/6 shuffled-label control polaris (seed 42; prior-sweep budget policy) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set polaris \
  --out-dir output/benchmark_polaris_tuned --seeds 42 \
  --params-yaml output/tuned_params.yaml \
  --mode shuffled --clauses 1000 --tag polaris_tuned_shuffled42

echo "=== 6/6 shuffled-label control moleculeace (all 5 seeds) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set moleculeace \
  --out-dir output/benchmark_moleculeace_tuned --seeds $SEEDS \
  --params-yaml output/tuned_params_moleculeace.yaml \
  --mode shuffled --clauses 1000 --tag molace_tuned_shuffled

echo "=== VERIFY + SUMMARIZE ==="
conda run -n $ENV python3 scripts/verify_sweep.py output/benchmark_polaris_tuned polaris polaris_tuned_eval
conda run -n $ENV python3 scripts/verify_sweep.py output/benchmark_moleculeace_tuned moleculeace molace_tuned_eval
conda run -n $ENV python3 scripts/summarize_benchmarks.py output/benchmark_polaris_tuned --benchmark-set polaris
conda run -n $ENV python3 scripts/summarize_benchmarks.py output/benchmark_moleculeace_tuned --benchmark-set moleculeace
echo "=== TUNED SWEEP DRIVER DONE ==="
