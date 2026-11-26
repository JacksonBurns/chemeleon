#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Emit analysis-ready AtomJEPA_2D.md from a tuned sweep dir.
(adapted from models/graph_tsetlin_machine/scripts/make_analysis_md.py;
moleculeace metric keys mapped from atomjepa evaluate.py names).

Format copies analysis/{polaris,moleculeace}_results/RF_Morgan.md verbatim in
shape so analysis/hsd.ipynb / cliffs.ipynb parse it with their existing cell
logic (regex/brace-scan of `results_dict = {...}` blocks, one per seed):

  polaris      : per seed, `### \`bench\`` + polaris evaluate()-style table
                 (| | Test set | Target label | Metric | Score | via
                 pandas.to_markdown), then `### Summary` +
                 results_dict {bench: main_metric_score}
  moleculeace  : per seed, `### \`bench\`` + | metric | value | table with
                 overall/cliff/noncliff test rmse, then `### Summary` +
                 results_dict {bench: {"cliff": cliff_rmse,
                                       "noncliff": noncliff_rmse}}

Reads <sweep_dir>/per_seed/<bench>__seed<n>.json (mode=eval) written by
evaluate.py + the aggregate results json (polaris main-metric values);
scores come from the JSONs (never recomputed).

Usage:
  python scripts/make_analysis_md.py output/benchmark_polaris_tuned polaris \
      analysis/polaris_results/GraphTM.md
  python scripts/make_analysis_md.py output/benchmark_moleculeace_tuned \
      moleculeace analysis/moleculeace_results/GraphTM.md
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd


def _finite(v) -> bool:
    try:
        return v is not None and float(v) == float(v) and abs(float(v)) != float("inf")
    except (TypeError, ValueError):
        return False


def _lit(v) -> str:
    """literal_eval-parseable float literal (NaN -> float('nan'))."""
    return repr(float(v)) if _finite(v) else "float('nan')"


def load_eval_runs(sweep_dir: Path) -> dict[int, dict[str, dict]]:
    """seed -> benchmark -> per-seed JSON row."""
    out: dict[int, dict[str, dict]] = defaultdict(dict)
    for f in sorted((sweep_dir / "per_seed").glob("*.json")):
        d = json.loads(f.read_text())
        if d.get("mode", "eval") != "eval":
            continue
        out[int(d["seed"])][d["benchmark"]] = d
    return dict(out)


_META_CACHE: dict[str, tuple[str, list[str]]] = {}


def polaris_metric_order(bench_name: str) -> tuple[str, list[str]]:
    """(target label, metric order) from the benchmark itself (CPU-only).

    polaris 0.13.0: po.load_benchmark('owner/slug') crashes
    (get_benchmark() missing 'slug' — the path is split and splatted as one
    positional), so call PolarisHubClient.get_benchmark(owner, slug)
    directly; target_cols is a set, not a list.
    """
    from polaris.hub.client import PolarisHubClient
    if bench_name in _META_CACHE:
        return _META_CACHE[bench_name]
    owner, slug = bench_name.split("/", 1)
    with PolarisHubClient() as client:
        bm = client.get_benchmark(owner, slug)
    tc = sorted(bm.target_cols)[0] if isinstance(bm.target_cols, set) \
        else list(bm.target_cols)[0]
    main = bm.main_metric
    labels = list(dict.fromkeys(
        [str(main.label)] + [str(x.label) for x in bm.metrics]))
    _META_CACHE[bench_name] = (tc, labels)
    return tc, labels


def main() -> int:
    sweep_dir = Path(sys.argv[1])
    setname = sys.argv[2]
    out_path = Path(sys.argv[3])
    assert setname in ("polaris", "moleculeace")
    impl = "single"
    provenance = None
    i = 4
    while i < len(sys.argv):
        if sys.argv[i] == "--impl":
            impl = sys.argv[i + 1]
            i += 2
        else:
            provenance = sys.argv[i]
            i += 1
    runs = load_eval_runs(sweep_dir)
    seeds = sorted(runs)
    all_bench = sorted({b for r in runs.values() for b in r})

    agg = json.loads((sweep_dir / f"results_{setname}_{impl}.json").read_text())
    # this sweep dir holds BOTH sets; filter to the requested one
    all_bench = [b for b in all_bench
                 if (b.startswith(("polaris/", "tdcommons/"))
                     if setname == "polaris"
                     else not b.startswith(("polaris/", "tdcommons/")))]
    meta = {}
    if setname == "polaris":
        for b in all_bench:
            meta[b] = polaris_metric_order(b)

    lines: list[str] = []
    lines.append(f"# Atom-JEPA 2D Results ({impl} impl)")
    lines.append("timestamp: " + __import__("datetime").datetime.now().isoformat())
    if provenance:  # provenance line (sweep origin, config, commit)
        for pl in provenance.split("\n"):
            lines.append(pl)

    for seed in seeds:
        lines.append(f"## Random Seed {seed}\n")
        for b in all_bench:
            row = runs[seed].get(b)
            if row is None:
                continue
            m = row["metrics"]
            if setname == "polaris":
                tc, labels = meta[b]
                recs = []
                for metric in labels:
                    v = m.get(metric)
                    if isinstance(v, (int, float)):
                        recs.append({"Test set": "test", "Target label": tc,
                                     "Metric": metric, "Score": float(v)})
                df = pd.DataFrame(recs, columns=["Test set", "Target label",
                                                 "Metric", "Score"])
                lines.append(f"### `{b}`\n")
                lines.append(df.to_markdown(floatfmt=".6f"))
                lines.append("\n")
            else:
                rows = [("overall test rmse",
                         m.get("rmse", m.get("overall_test_rmse"))),
                        ("noncliff test rmse",
                         m.get("noncliff_rmse", m.get("noncliff_test_rmse"))),
                        ("cliff test rmse",
                         m.get("cliff_rmse", m.get("cliff_test_rmse"))),
                        ("overall test mae",
                         m.get("mae", m.get("mean_absolute_error"))),
                        ("spearman", m.get("spearman", m.get("spearman")))]
                rows = [(k, v) for k, v in rows if v is not None]
                ser = pd.Series(dict(rows), name="value").to_frame()
                ser.index.name = "metric"
                lines.append(f"### `{b}`\n")
                lines.append(ser.to_markdown(floatfmt=".6f"))
                lines.append("\n")
        # summary dict per seed
        lines.append("### Summary\n")
        lines.append("```")
        lines.append("results_dict = {")
        items = []
        for b in all_bench:
            if b not in runs[seed]:
                continue
            if setname == "polaris":
                v = float(agg["results"][b][str(seed)])
                if not _finite(v):
                    # ast.literal_eval (the notebook parser) cannot represent
                    # NaN: omit from the summary dict + warn (honest gap)
                    print(f"WARN {b} seed={seed}: main metric is "
                          f"non-finite ({v}) — omitted from results_dict")
                    continue
                items.append(f'    "{b}": {v!r},')
            else:
                m = runs[seed][b]["metrics"]
                cl = m.get("cliff_rmse", m.get("cliff_test_rmse"))
                nc = m.get("noncliff_rmse", m.get("noncliff_test_rmse"))
                if cl is None or nc is None or not (
                        _finite(cl) and _finite(nc)):
                    print(f"WARN {b} seed={seed}: cliff/noncliff rmse missing "
                          "in per-seed json (pre-cliff-metric sweep?) — "
                          "skipped from summary dict")
                    continue
                items.append(f'    "{b}": {{\n'
                             f'        "cliff": {float(cl)!r},\n'
                             f'        "noncliff": {float(nc)!r}\n'
                             f'    }},')
        lines.extend(items)
        lines.append("}\n```")
        lines.append("")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines))
    print(f"wrote {out_path}: seeds={seeds} "
          f"benchmarks={len(all_bench)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
