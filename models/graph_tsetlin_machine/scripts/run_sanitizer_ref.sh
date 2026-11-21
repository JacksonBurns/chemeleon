#!/bin/bash
# Run the reference-impl repro under compute-sanitizer, log to file.
set -x
cd /home/jackson/chemeleon-working/models/graph_tsetlin_machine
mkdir -p output/stress
/usr/bin/compute-sanitizer --tool memcheck --launch-timeout 3600 \
  /home/jackson/miniforge3/envs/graph-tm/bin/python scripts/dev_repro_ref.py 2000 1 100 \
  > output/stress/sanitizer_ref_2000cls.log 2>&1
echo "RC=$?" >> output/stress/sanitizer_ref_2000cls.log
