#!/bin/bash
# Score the ST arm: collect (full), report, analysis. Run after the sweep.
set -euo pipefail
export PATH=/media/jackson/pciedisk/conda-envs/mvc/bin:$PATH
cd ~/src/model-validation-central/studies/atomjepa2d

for ds in biogen expansion; do
  echo "== collect $ds"
  ADME_DATASET=$ds python 05_collect_metrics.py
  echo "== report $ds"
  ADME_DATASET=$ds python 06_report.py
done

echo "== 07_summary"
python 07_summary.py

echo "== analysis -> ~/src/mvc-exploration/results_atomjepa2d"
mkdir -p ~/src/mvc-exploration/results_atomjepa2d
python ~/src/mvc-exploration/mvc_analysis.py \
    --study-dir . --out ~/src/mvc-exploration/results_atomjepa2d \
    --min-folds 25
echo "== SCORE ST DONE"
