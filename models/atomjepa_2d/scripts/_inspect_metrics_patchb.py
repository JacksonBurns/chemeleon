#!/usr/bin/env python3
"""Read patchb pretrain metrics.jsonl: RankMe trajectory at ckpt steps."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
p = HERE / "output" / "pretrain_patchb" / "metrics.jsonl"
rows = []
for line in p.read_text().splitlines():
    line = line.strip()
    if not line:
        continue
    try:
        rows.append(json.loads(line))
    except json.JSONDecodeError:
        pass

print("n_rows", len(rows))
if rows:
    print("keys", sorted(rows[0].keys()))
    # find rankme-ish keys
    cand = [k for k in rows[0] if "rank" in k.lower()]
    print("rank keys", cand)
    steps_of_interest = {100000, 200000, 300000, 400000, 500000, 600000, 684000}
    for r in rows:
        s = r.get("step")
        if s in steps_of_interest:
            keep = {k: v for k, v in r.items()
                    if "rank" in k.lower() or k in ("step", "loss")}
            print("CKPT-STEP", json.dumps(keep))
    # also nearest to each
    print("last 2 rows:", json.dumps(rows[-2:]))
