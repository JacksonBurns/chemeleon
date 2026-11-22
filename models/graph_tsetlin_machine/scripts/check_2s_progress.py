#!/usr/bin/env python
"""Print progress of the running 2s sweep(s)."""
import glob
import json
import os

base = "/home/jackson/chemeleon-working/models/graph_tsetlin_machine/output"
for d in ("benchmark_polaris_2s", "benchmark_moleculeace_2s"):
    ps = os.path.join(base, d, "per_seed")
    files = glob.glob(ps + "/*.json")
    ev = [f for f in files if "mean_baseline" not in f and "shuffled" not in f]
    shuf = [f for f in files if "shuffled_stage2" in f]
    mb = [f for f in files if "mean_baseline" in f]
    print(f"{d}: eval={len(ev)} mean_baseline={len(mb)} shuf_stage2={len(shuf)}")
    log = os.path.join(base, d, "sweep.log")
    if os.path.exists(log):
        print("   last:", open(log).read().strip().splitlines()[-1][:150])
