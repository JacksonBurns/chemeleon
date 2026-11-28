#!/usr/bin/env bash
# Phase H: execute all four analysis notebooks with both Atom-JEPA-2D arms.
cd /home/jackson/chemeleon-working/analysis
for nb in hsd cliffs hsd_subset cliffs_subset; do
  echo "=== $nb $(date) ==="
  conda run -n graph-tm --no-capture-output jupyter nbconvert --execute --inplace \
    --ExecutePreprocessor.kernel_name=chemeleon \
    --ExecutePreprocessor.timeout=1800 "$nb.ipynb" > "${nb}_exec.log" 2>&1
  echo "${nb}_EXIT=$?" >> "${nb}_exec.log"
  tail -2 "${nb}_exec.log"
done
echo "ALL_DONE $(date)"
