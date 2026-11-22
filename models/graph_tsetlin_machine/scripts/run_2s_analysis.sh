#!/usr/bin/env bash
# Regenerate the analysis artifacts from the TWO-STAGE (2s) sweep dirs.
#  1. analysis/{polaris,moleculeace}_results/GraphTM.md  (from 2s sweep,
#     --impl two-stage; single-stage history lives in git)
#  2. hsd.ipynb + cliffs.ipynb re-executed (figures, source_data.csv,
#     nemenyi_ranks.csv) -> GraphTM appears at its TWO-STAGE scores
#  3. compare tables: 2s vs single-stage-large (all benchmarks)
#  4. statistical digest (make_digest_2s_md.py)
set -u
cd "$(dirname "$0")/.."
export PATH=/home/jackson/miniforge3/bin:$PATH
ENV=graph-tm
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
COMMIT=$(git -C ../.. rev-parse --short HEAD)

PROV_P="provenance: TWO-STAGE sweep (frozen per-family configs, models/graph_tsetlin_machine/twostage_sweep_config.yaml), output/benchmark_polaris_2s, commit ${COMMIT}. Stage 1 = CUDA GraphTM 2000 clauses d2 (rich,xtra1; cls logistic / reg rich,xtra1,gnode ridge 24thresh full-binary heads), stage 2 frozen-representation linear readout. Single-stage history: output/benchmark_polaris_large (git 926534d..2a2a50e era)."
PROV_M="provenance: TWO-STAGE sweep (frozen per-family configs, models/graph_tsetlin_machine/twostage_sweep_config.yaml), output/benchmark_moleculeace_2s, commit ${COMMIT}. Stage 1 = CUDA GraphTM 2000 clauses d2 rich (ridge/full-binary head). Single-stage history: output/benchmark_moleculeace_large (git 926534d..2a2a50e era)."

echo "=== GraphTM.md (polaris, 2s) ==="
conda run -n $ENV python3 scripts/make_analysis_md.py \
  output/benchmark_polaris_2s polaris \
  ../../analysis/polaris_results/GraphTM.md --impl two-stage "$PROV_P"

echo "=== GraphTM.md (moleculeace, 2s) ==="
conda run -n $ENV python3 scripts/make_analysis_md.py \
  output/benchmark_moleculeace_2s moleculeace \
  ../../analysis/moleculeace_results/GraphTM.md --impl two-stage "$PROV_M"

echo "=== verify md parse ==="
conda run -n $ENV python3 scripts/verify_analysis_md.py

echo "=== nbconvert hsd.ipynb + cliffs.ipynb ==="
cd ../analysis
conda run -n $ENV jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=graph-tm --ExecutePreprocessor.timeout=1800 hsd.ipynb
conda run -n $ENV jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=graph-tm --ExecutePreprocessor.timeout=1800 cliffs.ipynb
cd ..

echo "=== compare tables: 2s vs single-stage large ==="
conda run -n $ENV python3 scripts/compare_2s_vs_single.py polaris \
  output/benchmark_polaris_large output/benchmark_polaris_2s \
  > output/compare_2s_vs_single_polaris.md
conda run -n $ENV python3 scripts/compare_2s_vs_single.py moleculeace \
  output/benchmark_moleculeace_large output/benchmark_moleculeace_2s \
  > output/compare_2s_vs_single_moleculeace.md

echo "=== statistical digest ==="
echo "$(git -C ../.. rev-parse --short HEAD)" > /tmp/gitcommit.txt
conda run -n $ENV python3 scripts/make_digest_2s_md.py

echo "=== 2S ANALYSIS PIPELINE DONE ==="
