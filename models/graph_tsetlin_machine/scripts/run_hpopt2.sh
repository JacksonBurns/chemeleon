#!/bin/bash
# hpopt2 driver: logs to file, resumable via trials.jsonl counts.
cd /home/jackson/chemeleon-working/models/graph_tsetlin_machine
mkdir -p output/hpopt2
/home/jackson/miniforge3/envs/graph-tm/bin/python scripts/hpopt2.py --all \
  --trials-per-proxy 12 --chunk 4 --gpu-timeout 1500 \
  > output/hpopt2/driver.log 2>&1
echo "RC=$?" >> output/hpopt2/driver.log
