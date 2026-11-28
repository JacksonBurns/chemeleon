#!/usr/bin/env python3
"""Patchb (and joint, for reference) RankMe trajectory: ckpt-steps + the
mid-run drift window, for the phase-G ckpt-axis summary."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
CKPTS = (100000, 200000, 300000, 400000, 500000, 600000, 684000)

for arm in ("patchb", "joint"):
    p = HERE / "output" / f"pretrain_{arm}" / "metrics.jsonl"
    if not p.exists():
        print(f"--- {arm}: NO metrics.jsonl ---")
        continue
    rows = []
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "rankme" in r:
            rows.append((r["step"], r["rankme"], r.get("loss")))
    by_step = {s: (rm, ls) for s, rm, ls in rows}
    print(f"--- {arm}: {len(rows)} rankme rows, steps {rows[0][0]}..{rows[-1][0]} ---")
    print("CKPT steps (loss, rankme):")
    for s in CKPTS:
        if s in by_step:
            rm, ls = by_step[s]
            print(f"  {s:7d} loss={ls:.5f} rankme={rm:.2f}")
        else:
            print(f"  {s:7d} —")
    # window stats around 364k / 564k / 684k (nearest logged rows)
    def near(target):
        cand = [r for r in rows if abs(r[0] - target) <= 12000]
        if not cand:
            return None
        return min(cand, key=lambda r: abs(r[0] - target))
    for t in (364000, 564000, 684000):
        b = near(t)
        if b:
            print(f"  near {t}: step={b[0]} rankme={b[1]:.2f} loss={b[2]}")
    # min/max
    mn = min(rows, key=lambda r: r[1])
    mx = max(rows, key=lambda r: r[1])
    print(f"  min rankme {mn[1]:.2f}@{mn[0]}  max rankme {mx[1]:.2f}@{mx[0]}")
    tail = [r for r in rows if r[0] >= 560000]
    import statistics
    if tail:
        print(f"  mean rankme over 560k..end: {statistics.mean(r[1] for r in tail):.2f}")
