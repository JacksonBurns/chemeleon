#!/usr/bin/env python3
"""Digest line for the GRIT P3 watchdog: reads metrics.jsonl lines on stdin,
prints one summary line. Python 3.11-safe (no backslashes in f-strings)."""
import sys
import json

rows = []
for line in sys.stdin:
    try:
        d = json.loads(line)
    except Exception:
        continue
    if d.get("loss") is not None:
        rows.append(d)

if not rows:
    sys.exit(0)

r = rows[-1]
rm = [x for x in rows if x.get("rankme_online") is not None]
sp = [x.get("steps_per_s") for x in rows[-20:] if x.get("steps_per_s")]
sk = r.get("n_inf_skips", 0)
sps = sum(sp) / len(sp) if sp else 0.0
rankme = (", rankme=" + f"{rm[-1]['rankme_online']:.1f}") if rm else ""
print(
    f"loss={r['loss']:.5f} @step {r['step']:,}, {sps:.2f} steps/s, "
    f"inf_skips(cum)={sk}" + rankme
)
