#!/usr/bin/env python3
"""Ledger integrity check for the patchb ckpt-axis run."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
rows = []
for l in (HERE / "output" / "ledger" / "runs.jsonl").read_text().splitlines():
    if l.strip():
        rows.append(json.loads(l))
srcs = {}
for r in rows:
    s = r.get("source", "")
    if "patchb" in s:
        srcs[s] = srcs.get(s, 0) + 1
print("patchb ledger sources:", json.dumps(srcs, indent=1))
print("total rows:", len(rows))
# ckpt-axis patchb: expect 35 rows across 7 tags x 5
tags = [s for s in srcs if s.startswith("finetune_pretrained:ckpt_axis_patchb_")]
print("ckpt_axis_patchb tags:", len(tags), "rows:", sum(srcs[t] for t in tags))
