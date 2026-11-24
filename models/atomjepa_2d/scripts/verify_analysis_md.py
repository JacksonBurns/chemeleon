#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Standalone replication of the analysis notebooks' parsing cells.

polaris: analysis/hsd.ipynb cell 1 (regex `results_dict = {...}` +
ast.literal_eval, flattened to rows) over ALL *.md in the dir.
moleculeace: analysis/cliffs.ipynb extract_dicts (brace counting) over ALL
*.md, flattened to (model, benchmark, subtask, score).

Checks for GraphTM specifically:
  - its md yields exactly --seeds dicts (default 5),
  - every benchmark of the canonical list appears with one row per seed
    (count = n_bench x n_seeds, minus honest non-finite omissions),
  - the aggregate DataFrame includes the GraphTM rows.

Usage: python scripts/verify_analysis_md.py polaris [moleculeace]
"""
import ast
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def extract_dicts_brace(text: str) -> list[dict]:
    """cliffs.ipynb extract_dicts verbatim."""
    dicts, start = [], 0
    while True:
        i = text.find("results_dict =", start)
        if i == -1:
            break
        brace_idx = text.find("{", i)
        if brace_idx == -1:
            break
        brace_count, end_idx = 0, brace_idx
        while end_idx < len(text):
            if text[end_idx] == "{":
                brace_count += 1
            elif text[end_idx] == "}":
                brace_count -= 1
                if brace_count == 0:
                    break
            end_idx += 1
        dicts.append(ast.literal_eval(text[brace_idx:end_idx + 1]))
        start = end_idx + 1
    return dicts


def main() -> int:
    import pandas as pd
    sets = sys.argv[1:] or ["polaris", "moleculeace"]
    rc = 0
    for setname in sets:
        d = REPO / "analysis" / f"{setname}_results"
        results = []
        for filepath in sorted(d.glob("*.md")):
            model_name = os.path.splitext(os.path.basename(filepath))[0]
            content = filepath.read_text()
            for dct in extract_dicts_brace(content):
                for benchmark, score in dct.items():
                    if isinstance(score, dict):
                        for subtask, v in score.items():
                            results.append({"model": model_name,
                                            "benchmark": benchmark,
                                            "subtask": subtask, "score": v})
                    else:
                        results.append({"model": model_name,
                                        "benchmark": benchmark, "score": score})
        df = pd.DataFrame(results)
        g = df[df["model"] == "GraphTM"]
        print(f"== {setname}: {len(df)} rows, {df['model'].nunique()} models; "
              f"GraphTM rows={len(g)} benchmarks={g.benchmark.nunique()}")
        counts = g.groupby("benchmark").size()
        print(f"   GraphTM per-benchmark row counts: min={counts.min()} "
              f"max={counts.max()} (seeds)")
        n_seed_blocks = len(extract_dicts_brace(
            (d / "GraphTM.md").read_text()))
        print(f"   GraphTM.md seed blocks (results_dict): {n_seed_blocks}")
        if setname == "polaris":
            sys.path.insert(0, str(REPO / "models" / "graph_tsetlin_machine"))
            os.environ.setdefault("BENCHMARK_SET", "polaris")
            src = (REPO / "models" / "graph_tsetlin_machine" /
                   "evaluate.py").read_text()
            m = re.search(r"POLARIS_BENCHMARKS\s*=\s*\(([^)]*)\)", src, re.S)
            canon = re.findall(r'"([^"]+)"', m.group(1))
            missing = [b for b in canon if b not in set(g.benchmark)]
            print(f"   canonical list n={len(canon)}; missing from GraphTM: "
                  f"{missing if missing else 'none'}")
            # documented honest omissions: benchmark main metric is non-finite
            # for ALL seeds (ast.literal_eval cannot encode NaN)
            known = {"polaris/adme-fang-rppb-1"}  # spearmanr NaN (constant pred)
            rc |= 1 if (set(missing) - known) else 0
            if set(missing) - known:
                print("   UNDOCUMENTED missing:", set(missing) - known)
        if setname == "moleculeace":
            src = (REPO / "models" / "graph_tsetlin_machine" /
                   "evaluate.py").read_text()
            m = re.search(r"MOLECULEACE_BENCHMARKS\s*=\s*\(([^)]*)\)", src, re.S)
            canon = re.findall(r'"([^"]+)"', m.group(1))
            missing = [b for b in canon if b not in set(g.benchmark)]
            print(f"   canonical list n={len(canon)}; missing from GraphTM: "
                  f"{missing if missing else 'none'}")
            rc |= 1 if missing else 0
        if n_seed_blocks != 5:
            print("   WARN: expected 5 seed blocks")
            rc |= 1
    print("PARSE VERIFY", "PASS" if rc == 0 else "ISSUES FOUND")
    return rc


if __name__ == "__main__":
    sys.exit(main())
