#!/usr/bin/env python3
"""Phase H: dump the key statistics cells of the four executed notebooks to
models/atomjepa_2d/output/sweep_patchb_full/stats_digest_raw.json."""
import json
from pathlib import Path

AN = Path("/home/jackson/chemeleon-working/analysis")
OUT = AN.parent / "models/atomjepa_2d/output/sweep_patchb_full/stats_digest_raw.json"

CELLS = {
    "hsd_friedman_ranking": ("hsd.ipynb", 11),
    "hsd_wingrate": ("hsd.ipynb", 7),
    "hsd_selected_benchmarks": ("hsd.ipynb", 8),
    "cliffs_friedman_ranking": ("cliffs.ipynb", 19),
    "cliffs_nonsignificant_counts": ("cliffs.ipynb", 9),
    "cliffs_winner_dict": ("cliffs.ipynb", 13),
    "cliffs_consistency": ("cliffs.ipynb", 14),
    "cliffs_wingrate": ("cliffs.ipynb", 17),
    "hsd_subset_wingrate": ("hsd_subset.ipynb", 8),
    "hsd_subset_small_strata": ("hsd_subset.ipynb", 10),
    "hsd_subset_large_strata": ("hsd_subset.ipynb", 11),
    "hsd_subset_friedman_ranking": ("hsd_subset.ipynb", 15),
    "cliffs_subset_nonsignificant_counts": ("cliffs_subset.ipynb", 10),
    "cliffs_subset_winner_dict": ("cliffs_subset.ipynb", 15),
    "cliffs_subset_consistency": ("cliffs_subset.ipynb", 16),
    "cliffs_subset_wingrate": ("cliffs_subset.ipynb", 19),
    "cliffs_subset_friedman_ranking": ("cliffs_subset.ipynb", 24),
}


def cell_text(nb, idx):
    c = nb["cells"][idx]
    out = []
    for o in c.get("outputs", []):
        t = o.get("output_type")
        if t == "stream":
            out.append("".join(o["text"]))
        elif t in ("execute_result", "display_data"):
            d = o.get("data", {})
            if "text/plain" in d:
                out.append("".join(d["text/plain"]))
    src = "".join(c["source"])
    return {"source_head": src.splitlines()[0] if src else "",
            "text": "\n".join(out)}


def main():
    nbs = {n: json.load(open(AN / n)) for n in set(f for f, _ in CELLS.values())}
    digest = {k: cell_text(nbs[f], i) for k, (f, i) in CELLS.items()}
    OUT.write_text(json.dumps(digest, indent=1))
    print("wrote", OUT, len(digest), "cells")


if __name__ == "__main__":
    main()
