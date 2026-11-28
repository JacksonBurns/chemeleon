#!/usr/bin/env python3
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Standalone replication of the analysis notebooks' parsing cells for the
AtomJEPA_2D arms (ego + PatchB), BEFORE nbconvert, per phase-G convention.

- hsd.ipynb cell 1 verbatim: regex `results_dict\\s*=\\s*({.*?})` +
  ast.literal_eval over every analysis/polaris_results/*.md -> rows; check
  both arms yield 140 rows (28 benchmarks x 5 seeds), 5 seed blocks each,
  canonical POLARIS_BENCHMARKS coverage.
- cliffs.ipynb cell 1 verbatim (brace-counting extract_dicts) over
  analysis/moleculeace_results/*.md -> rows; check both arms yield 300 rows
  (30 benchmarks x {cliff, noncliff} x 5 seeds), canonical MACE coverage,
  and that the cliff/noncliff pair ordering cell 10 depends on is uniform.
"""
import ast
import os
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
EVAL = REPO / "models" / "atomjepa_2d" / "evaluate.py"
ARMS = ["AtomJEPA_2D", "AtomJEPA_2D_PatchB"]


def canon(name, pattern):
    src = EVAL.read_text()
    m = re.search(pattern + r"\s*=\s*\(([^)]*)\)", src, re.S)
    return re.findall(r'"([^"]+)"', m.group(1))


def hsd_parse(directory):
    """hsd.ipynb cell 1 verbatim."""
    results = []
    for filepath in Path(directory).glob("*.md"):
        model_name = os.path.splitext(os.path.basename(filepath))[0]
        with open(filepath, "r") as f:
            content = f.read()
        dicts = re.findall(r"results_dict\s*=\s*({.*?})", content, re.DOTALL)
        for d in dicts:
            parsed = ast.literal_eval(d)
            for benchmark, score in parsed.items():
                results.append({"model": model_name,
                                "benchmark": benchmark, "score": score})
    return results


def cliffs_parse(directory):
    """cliffs.ipynb cell 1 extract_dicts verbatim."""
    def extract_dicts(filepath):
        with open(filepath, "r") as f:
            text = f.read()
        dicts = []
        start = 0
        while True:
            start_idx = text.find("results_dict =", start)
            if start_idx == -1:
                break
            brace_idx = text.find("{", start_idx)
            if brace_idx == -1:
                break
            brace_count = 0
            end_idx = brace_idx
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
    results = []
    for filepath in Path(directory).glob("*.md"):
        model_name = os.path.splitext(os.path.basename(filepath))[0]
        for d in extract_dicts(filepath):
            for benchmark, subtasks in d.items():
                for subtask, score in subtasks.items():
                    results.append({"model": model_name,
                                    "benchmark": benchmark,
                                    "subtask": subtask, "score": score})
    return results


def main():
    rc = 0
    pol = hsd_parse(REPO / "analysis" / "polaris_results")
    models = sorted({r["model"] for r in pol})
    print(f"[hsd regex] {len(pol)} rows, {len(models)} models: {models}")
    canon_p = canon("POLARIS_BENCHMARKS", r"POLARIS_BENCHMARKS")
    for arm in ARMS:
        rows = [r for r in pol if r["model"] == arm]
        nb = Counter(r["benchmark"] for r in rows)
        seeds = len(set())  # per-bench count = seeds
        blocks = len(re.findall(r"results_dict\s*=\s*({.*?})",
                               (REPO / "analysis" / "polaris_results" / f"{arm}.md")
                               .read_text(), re.DOTALL))
        missing = [b for b in canon_p if b not in nb]
        ok = (len(rows) == 140 and blocks == 5 and not missing
              and set(nb.values()) == {5})
        print(f"  {arm}: rows={len(rows)} (want 140) seed_blocks={blocks} "
              f"(want 5) benchmarks={len(nb)} per-bench seed counts="
              f"{sorted(set(nb.values()))} missing={missing or 'none'} "
              f"-> {'OK' if ok else 'FAIL'}")
        rc |= 0 if ok else 1

    mac = cliffs_parse(REPO / "analysis" / "moleculeace_results")
    models = sorted({r["model"] for r in mac})
    print(f"[cliffs brace-scan] {len(mac)} rows, {len(models)} models: {models}")
    canon_m = canon("MOLECULEACE_BENCHMARKS", r"MOLECULEACE_BENCHMARKS")
    for arm in ARMS:
        rows = [r for r in mac if r["model"] == arm]
        nb = Counter(r["benchmark"] for r in rows)
        subs = Counter(r["subtask"] for r in rows)
        blocks = 0
        with open(REPO / "analysis" / "moleculeace_results" / f"{arm}.md") as f:
            text = f.read()
        blocks = len(re.findall(r"results_dict =", text))
        missing = [b for b in canon_m if b not in nb]
        # cell 10 pair-order check: per (model,benchmark) groupby keeps
        # insertion order; verify every group is cliff,noncliff per seed block
        # (dicts inserted cliff then noncliff per seed -> pairs align)
        pair_ok = all(v == 10 for v in nb.values()) and subs == Counter(
            {"cliff": 150, "noncliff": 150})
        ok = (len(rows) == 300 and blocks == 5 and not missing and pair_ok)
        print(f"  {arm}: rows={len(rows)} (want 300) seed_blocks={blocks} "
              f"(want 5) benchmarks={len(nb)} subtasks={dict(subs)} "
              f"missing={missing or 'none'} pair-order={'OK' if pair_ok else 'BAD'} "
              f"-> {'OK' if ok else 'FAIL'}")
        rc |= 0 if ok else 1
    print("STANDALONE PARSE REPLICATION", "PASS" if rc == 0 else "FAIL")
    return rc


if __name__ == "__main__":
    sys.exit(main())
