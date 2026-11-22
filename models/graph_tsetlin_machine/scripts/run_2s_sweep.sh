#!/usr/bin/env bash
# FROZEN two-stage GraphTM leaderboard sweep (2026-11-22).
# Config: models/graph_tsetlin_machine/twostage_sweep_config.yaml (ONE config
# per task family, proxy-validated at seeds 42+117; tm2 head excluded).
# 28 polaris x 5 seeds + 30 MoleculeACE x 5 seeds (500-cells), shuffled-STAGE2
# controls (seed 42 per benchmark; stage 1 keeps real labels, only stage 2
# sees permuted labels), constant mean/median-of-train baselines for the
# regression benchmarks. Baselines/RF/CheMeleon comparison columns come from
# the prior sweeps — not re-run. Strictly sequential single-GPU. Resumable.
set -u
cd "$(dirname "$0")/.."
export PATH=/home/jackson/miniforge3/bin:$PATH
SWEEP=scripts/run_benchmark_sweep.py
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
ENV=graph-tm
SEEDS="42 117 709 1701 9001"
PARAMS_P=twostage_params_polaris.yaml
PARAMS_M=twostage_params_moleculeace.yaml

echo "=== 1/6 polaris eval (two-stage frozen, 28x5) ==="
$PY $SWEEP --benchmark-set polaris \
  --out-dir output/benchmark_polaris_2s \
  --params-yaml $PARAMS_P \
  --seeds $SEEDS --impl two-stage --clauses 2000 --retry-clauses 1000 \
  --timeout 1200 \
  --mode eval --tag polaris_2s_eval

echo "=== 2/6 moleculeace eval (two-stage frozen, 30x5) ==="
$PY $SWEEP --benchmark-set moleculeace \
  --out-dir output/benchmark_moleculeace_2s \
  --params-yaml $PARAMS_M \
  --seeds $SEEDS --impl two-stage --clauses 2000 --retry-clauses 1000 \
  --timeout 1200 \
  --mode eval --tag molace_2s_eval

echo "=== 3/6 polaris mean/median-constant baselines (regression only) ==="
$PY $SWEEP --benchmark-set polaris \
  --out-dir output/benchmark_polaris_2s --seeds $SEEDS \
  --mode mean-baseline --tag polaris_2s_meanbase \
  --benchmarks polaris/pkis2-ret-wt-reg-v2 polaris/pkis2-kit-wt-reg-v2 \
    polaris/pkis2-egfr-wt-reg-v2 \
    polaris/adme-fang-solu-1 polaris/adme-fang-rppb-1 polaris/adme-fang-hppb-1 \
    polaris/adme-fang-perm-1 polaris/adme-fang-rclint-1 polaris/adme-fang-hclint-1 \
    tdcommons/lipophilicity-astrazeneca tdcommons/ppbr-az tdcommons/clearance-hepatocyte-az \
    tdcommons/half-life-obach tdcommons/clearance-microsome-az tdcommons/vdss-lombardo \
    tdcommons/caco2-wang tdcommons/ld50-zhu

echo "=== 4/6 moleculeace mean/median-constant baselines ==="
$PY $SWEEP --benchmark-set moleculeace \
  --out-dir output/benchmark_moleculeace_2s --seeds $SEEDS \
  --mode mean-baseline --tag molace_2s_meanbase

echo "=== 5/6 shuffled-STAGE2 control polaris (seed 42) ==="
$PY $SWEEP --benchmark-set polaris \
  --out-dir output/benchmark_polaris_2s --seeds 42 \
  --params-yaml $PARAMS_P \
  --mode shuffled-stage2 --impl two-stage --clauses 2000 --timeout 1200 \
  --tag polaris_2s_shufstage2_42

echo "=== 6/6 shuffled-STAGE2 control moleculeace (seed 42) ==="
$PY $SWEEP --benchmark-set moleculeace \
  --out-dir output/benchmark_moleculeace_2s --seeds 42 \
  --params-yaml $PARAMS_M \
  --mode shuffled-stage2 --impl two-stage --clauses 2000 --timeout 1200 \
  --tag molace_2s_shufstage2_42

echo "=== VERIFY + SUMMARIZE ==="
$PY scripts/verify_sweep.py output/benchmark_polaris_2s polaris polaris_2s_eval two-stage
$PY scripts/verify_sweep.py output/benchmark_moleculeace_2s moleculeace molace_2s_eval two-stage
$PY scripts/summarize_benchmarks.py output/benchmark_polaris_2s --benchmark-set polaris --impl two-stage
$PY scripts/summarize_benchmarks.py output/benchmark_moleculeace_2s --benchmark-set moleculeace --impl two-stage
echo "=== 2S SWEEP DRIVER DONE ==="
