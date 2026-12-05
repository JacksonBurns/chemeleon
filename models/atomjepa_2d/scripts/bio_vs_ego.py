#!/usr/bin/env python
"""Bio vs ego head-to-head on the 58 CheMeleon benchmarks (same frozen recipe)."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))
from summarize_benchmarks import LOWER_BETTER, collect_meta  # noqa: E402


def load(d: Path) -> dict[str, float]:
    out = {}
    for f in d.glob("results_*_pretrained.json"):
        for b, seeds in json.loads(f.read_text())["results"].items():
            v = [x for x in seeds.values() if isinstance(x, (int, float))]
            if v:
                out[b] = float(np.mean(v))
    return out


def main() -> int:
    bio = load(HERE / "output/finetune_bio/leaderboard_pretrained")
    ego = load(HERE / "output/sweep_joint_full")
    meta = collect_meta(HERE / "output/finetune_bio/leaderboard_pretrained/per_seed")
    common = sorted(set(bio) and set(ego))
    wins = losses = ties = 0
    deltas = []
    for b in common:
        mm = meta.get(b, "roc_auc")
        lower = mm.lower() in LOWER_BETTER
        bv, ev = bio[b], ego[b]
        deltas.append((b, mm, bv, ev))
        if bv == ev:
            ties += 1
        elif (bv < ev) if lower else (bv > ev):
            wins += 1
        else:
            losses += 1
    print(f"head-to-head bio vs ego-684k on {len(common)} benchmarks "
          f"(main metric, 5-seed means): {wins}W / {ties}T / {losses}L")
    big = sorted(deltas, key=lambda x: abs(x[2] - x[3]), reverse=True)[:10]
    print("\nlargest 10 deltas:")
    for b, mm, bv, ev in big:
        print(f"  {b:42s} {mm:18s} bio={bv:.4f} ego={ev:.4f} d={bv - ev:+.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
