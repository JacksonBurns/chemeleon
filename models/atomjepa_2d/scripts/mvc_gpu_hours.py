#!/usr/bin/env python
"""Total GPU-hours from all mvc ledger rows (sum of wall_s per fit)."""
import json
from pathlib import Path

L = Path.home() / "chemeleon-working/models/atomjepa_2d/output/ledger/runs.jsonl"
st = mt = 0.0
n_st = n_mt = 0
for line in L.read_text().splitlines():
    r = json.loads(line)
    if r.get("extra", {}).get("section") != "mvc":
        continue
    s = r["metrics"]["wall_s"]
    if r["source"].startswith("mvc_st"):
        st += s; n_st += 1
    elif r["source"].startswith("mvc_mt"):
        mt += s; n_mt += 1
print(f"st: {n_st} fits, {st/3600:.2f} GPU-h | mt: {n_mt} fits, {mt/3600:.2f} GPU-h "
      f"| total {(st+mt)/3600:.2f} GPU-h")
