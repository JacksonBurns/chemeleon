#!/usr/bin/env bash
# Large-scale (post-IMA-fix) benchmark sweep: family bests from
# hpopt_best_large.yaml applied per benchmark family, canonical grid:
# 28 polaris x 5 seeds + 30 MoleculeACE x 5 seeds + constant baselines +
# shuffled controls. Strictly sequential single-GPU. Resumable.
#
# Pre-flight (manual): dev_time_probe.py per family best to confirm the
# <=10 min/cell budget; cap epochs in the params yaml if needed.
set -u
cd "$(dirname "$0")/.."
SWEEP=scripts/run_benchmark_sweep.py
ENV=graph-tm
SEEDS="42 117 709 1701 9001"
PARAMS=output/tuned_params_large.yaml
PARAMS_M=output/tuned_params_large_moleculeace.yaml

echo "=== 1/6 polaris eval (large tuned per-family params, 28x5) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set polaris \
  --out-dir output/benchmark_polaris_large \
  --params-yaml $PARAMS \
  --seeds $SEEDS --impl single --clauses 2000 --retry-clauses 1000 \
  --timeout 1200 \
  --mode eval --tag polaris_large_eval

echo "=== 2/6 moleculeace eval (large tuned, 30x5) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set moleculeace \
  --out-dir output/benchmark_moleculeace_large \
  --params-yaml $PARAMS_M \
  --seeds $SEEDS --impl single --clauses 2000 --retry-clauses 1000 \
  --timeout 1200 \
  --mode eval --tag molace_large_eval

echo "=== 3/6 polaris mean/median-constant baselines (regression only) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set polaris \
  --out-dir output/benchmark_polaris_large --seeds $SEEDS \
  --mode mean-baseline --tag polaris_large_meanbase \
  --benchmarks polaris/pkis2-ret-wt-reg-v2 polaris/pkis2-kit-wt-reg-v2 \
    polaris/pkis2-egfr-wt-reg-v2 \
    polaris/adme-fang-solu-1 polaris/adme-fang-rppb-1 polaris/adme-fang-hppb-1 \
    polaris/adme-fang-perm-1 polaris/adme-fang-rclint-1 polaris/adme-fang-hclint-1 \
    tdcommons/lipophilicity-astrazeneca tdcommons/ppbr-az tdcommons/clearance-hepatocyte-az \
    tdcommons/half-life-obach tdcommons/clearance-microsome-az tdcommons/vdss-lombardo \
    tdcommons/caco2-wang tdcommons/ld50-zhu

echo "=== 4/6 moleculeace mean/median-constant baselines ==="
conda run -n $ENV python3 $SWEEP --benchmark-set moleculeace \
  --out-dir output/benchmark_moleculeace_large --seeds $SEEDS \
  --mode mean-baseline --tag molace_large_meanbase

echo "=== 5/6 shuffled-label control polaris (seed 42; prior-sweep budget policy) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set polaris \
  --out-dir output/benchmark_polaris_large --seeds 42 \
  --params-yaml $PARAMS \
  --mode shuffled --clauses 2000 --timeout 1200 --tag polaris_large_shuffled42

echo "=== 6/6 shuffled-label control moleculeace (all 5 seeds) ==="
conda run -n $ENV python3 $SWEEP --benchmark-set moleculeace \
  --out-dir output/benchmark_moleculeace_large --seeds $SEEDS \
  --params-yaml $PARAMS_M \
  --mode shuffled --clauses 2000 --timeout 1200 --tag molace_large_shuffled

echo "=== VERIFY + SUMMARIZE ==="
conda run -n $ENV python3 scripts/verify_sweep.py output/benchmark_polaris_large polaris polaris_large_eval
conda run -n $ENV python3 scripts/verify_sweep.py output/benchmark_moleculeace_large moleculeace molace_large_eval
conda run -n $ENV python3 scripts/summarize_benchmarks.py output/benchmark_polaris_large --benchmark-set polaris
conda run -n $ENV python3 scripts/summarize_benchmarks.py output/benchmark_moleculeace_large --benchmark-set moleculeace
echo "=== LARGE SWEEP DRIVER DONE ==="
