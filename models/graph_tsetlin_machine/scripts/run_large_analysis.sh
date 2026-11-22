#!/usr/bin/env bash
# Regenerate the analysis artifacts from the LARGE sweep dirs (Task 4):
#  1. analysis/{polaris,moleculeace}_results/GraphTM.md  (from large sweep)
#  2. hsd.ipynb + cliffs.ipynb re-executed (figures, source_data.csv,
#     nemenyi_ranks.csv)
#  3. compare_sweeps tables (large vs tuned vs untuned)
set -u
cd "$(dirname "$0")/.."
export PATH=/home/jackson/miniforge3/bin:$PATH
ENV=graph-tm
PY=/home/jackson/miniforge3/envs/graph-tm/bin/python
COMMIT=$(git rev-parse --short HEAD)

PROV_P="provenance: LARGE sweep (post-IMA-fix scale search), output/benchmark_polaris_large, hpopt_best_large.yaml family bests, commit ${COMMIT}"
PROV_M="provenance: LARGE sweep (post-IMA-fix scale search), output/benchmark_moleculeace_large, hpopt_best_large.yaml family bests, commit ${COMMIT}"

echo "=== GraphTM.md (polaris, large) ==="
conda run -n $ENV python3 scripts/make_analysis_md.py \
  output/benchmark_polaris_large polaris \
  ../../analysis/polaris_results/GraphTM.md "$PROV_P"

echo "=== GraphTM.md (moleculeace, large) ==="
conda run -n $ENV python3 scripts/make_analysis_md.py \
  output/benchmark_moleculeace_large moleculeace \
  ../../analysis/moleculeace_results/GraphTM.md "$PROV_M"

echo "=== verify md parse ==="
conda run -n $ENV python3 scripts/verify_analysis_md.py

echo "=== nbconvert hsd.ipynb + cliffs.ipynb ==="
cd ../analysis
conda run -n $ENV jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=graph-tm --ExecutePreprocessor.timeout=1800 hsd.ipynb
conda run -n $ENV jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=graph-tm --ExecutePreprocessor.timeout=1800 cliffs.ipynb
cd ..

echo "=== compare tables ==="
conda run -n $ENV python3 scripts/compare_sweeps.py output/benchmark_polaris output/benchmark_polaris_large polaris | tee output/compare_polaris_large_vs_untuned.md
conda run -n $ENV python3 scripts/compare_sweeps.py output/benchmark_polaris_tuned output/benchmark_polaris_large polaris | tee output/compare_polaris_large_vs_tuned.md
conda run -n $ENV python3 scripts/compare_sweeps.py output/benchmark_moleculeace output/benchmark_moleculeace_large moleculeace | tee output/compare_molace_large_vs_untuned.md
conda run -n $ENV python3 scripts/compare_sweeps.py output/benchmark_moleculeace_tuned output/benchmark_moleculeace_large moleculeace | tee output/compare_molace_large_vs_tuned.md

echo "=== statistical digest ==="
echo "$(cd .. && git rev-parse --short HEAD)" > /tmp/gitcommit.txt
conda run -n $ENV python3 scripts/make_digest_md.py
echo "=== ANALYSIS PIPELINE DONE ==="
