#!/bin/bash
# hpopt2 step 2: complete the polaris proxies missing from run 1
# (dili, bbb-martins = polaris-cls; lipo, solu-1 = polaris-reg),
# then finalize hpopt_best_large.yaml.
cd /home/jackson/chemeleon-working/models/graph_tsetlin_machine
PY=/home/jackson/miniforge3/bin/conda
mkdir -p output/hpopt2
for p in "tdcommons/dili" "tdcommons/bbb-martins" "tdcommons/lipophilicity-astrazeneca" "polaris/adme-fang-solu-1"; do
  $PY run -n graph-tm python scripts/hpopt2.py --default "$p" >> output/hpopt2/step2.log 2>&1
  echo "$p default rc=$?" >> output/hpopt2/step2.log
  $PY run -n graph-tm python scripts/hpopt2.py --proxy "$p" --trials 12 --start 0 >> output/hpopt2/step2.log 2>&1
  echo "$p trials rc=$?" >> output/hpopt2/step2.log
done
$PY run -n graph-tm python scripts/hpopt2.py --finalize >> output/hpopt2/step2.log 2>&1
echo "finalize rc=$?" >> output/hpopt2/step2.log
echo "STEP2 DONE" >> output/hpopt2/step2.log
