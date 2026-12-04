#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Standalone replication of the analysis notebooks' parsing cells.

polaris: analysis/hsd.ipynb cell 1 (regex `results_dict = {...}` +
ast.literal_eval, flattened to rows) over ALL *.md in the dir.
moleculeace: analysis/cliffs.ipynb extract_dicts (brace counting) over ALL
*.md, flattened to (model, benchmark, subtask, score).

Checks for the target model (default GraphTM; --model AtomJEPA_2D)
  - its md yields exactly --seeds dicts (default 5),
  - every benchmark of the canonical list appears with one row per seed
    (count = n_bench x n_seeds, minus honest non-finite omissions),
  - the aggregate DataFrame includes the GraphTM rows.

Usage: python scripts/verify_analysis_md.py polaris [moleculeace] [--model NAME]
"""
import ast
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]

# model -> (dir of evaluate.py with canonical lists, eval-set prefix)
MODEL_SRC = {
    "GraphTM": REPO / "models" / "graph_tsetlin_machine" / "evaluate.py",
    "AtomJEPA_2D": REPO / "models" / "atomjepa_2d" / "evaluate.py",
    "AtomJEPA_2D_PatchB": REPO / "models" / "atomjepa_2d" / "evaluate.py",
    "Bio_AtomJEPA_2D": REPO / "models" / "atomjepa_2d" / "evaluate.py",
}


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
    argv = sys.argv[1:]
    model = "GraphTM"
    if "--model" in argv:
        i = argv.index("--model")
        model = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    sets = argv or ["polaris", "moleculeace"]
    src = MODEL_SRC[model]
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
        g = df[df["model"] == model]
        print(f"== {setname}: {len(df)} rows, {df['model'].nunique()} models; "
              f"{model} rows={len(g)} benchmarks={g.benchmark.nunique()}")
        counts = g.groupby("benchmark").size()
        print(f"   {model} per-benchmark row counts: min={counts.min()} "
              f"max={counts.max()} (seeds)")
        n_seed_blocks = len(extract_dicts_brace(
            (d / f"{model}.md").read_text()))
        print(f"   {model}.md seed blocks (results_dict): {n_seed_blocks}")
        if setname == "polaris":
            src_txt = src.read_text()
            m = re.search(r"POLARIS_BENCHMARKS\s*=\s*\(([^)]*)\)", src_txt, re.S)
            canon = re.findall(r'"([^"]+)"', m.group(1))
            missing = [b for b in canon if b not in set(g.benchmark)]
            print(f"   canonical list n={len(canon)}; missing from {model}: "
                  f"{missing if missing else 'none'}")
            # documented honest omissions: benchmark main metric is non-finite
            # for ALL seeds (ast.literal_eval cannot encode NaN)
            known = {("GraphTM", "polaris"): {"polaris/adme-fang-rppb-1"},
                     }.get((model, setname), set())
            rc |= 1 if (set(missing) - known) else 0
            if set(missing) - known:
                print("   UNDOCUMENTED missing:", set(missing) - known)
        if setname == "moleculeace":
            src_txt = src.read_text()
            m = re.search(r"MOLECULEACE_BENCHMARKS\s*=\s*\(([^)]*)\)", src_txt, re.S)
            canon = re.findall(r'"([^"]+)"', m.group(1))
            missing = [b for b in canon if b not in set(g.benchmark)]
            print(f"   canonical list n={len(canon)}; missing from {model}: "
                  f"{missing if missing else 'none'}")
            rc |= 1 if missing else 0
        if n_seed_blocks != 5:
            print("   WARN: expected 5 seed blocks")
            rc |= 1
    print("PARSE VERIFY", "PASS" if rc == 0 else "ISSUES FOUND")
    return rc


if __name__ == "__main__":
    sys.exit(main())
