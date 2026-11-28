#!/usr/bin/env python3
# Copyright (c) 2026 Jackson Burns. MIT license.
"""Phase H: export executed-notebook PNG plots.

Usage: python scripts/export_notebook_pngs.py YYYYMMDD
For each notebook analysis/{hsd,cliffs,hsd_subset,cliffs_subset}.ipynb:
  every code cell (0-based index N), every image/png output i (1-based) in
  that cell -> analysis/<outdir>/exec_YYYYMMDD_cell{N}_{i}.png
Then copy the key combined-grid / ranking figures (cell images + the
Nemenyi rank plots converted from .eps via ghostscript) to
models/atomjepa_2d/output/sweep_patchb_full/plots/ with readable names.
"""
import base64
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/jackson/chemeleon-working")
AN = REPO / "analysis"
PLOTS = REPO / "models" / "atomjepa_2d" / "output" / "sweep_patchb_full" / "plots"

NOTEBOOKS = {
    "hsd.ipynb": "hsd",
    "cliffs.ipynb": "cliffs",
    "hsd_subset.ipynb": "hsd_subset",
    "cliffs_subset.ipynb": "cliffs_subset",
}


def export(nb_path: Path, outdir: Path, date: str) -> dict:
    nb = json.load(open(nb_path))
    saved = {}
    for n, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        i = 0
        for o in c.get("outputs", []):
            data = o.get("data", {})
            if "image/png" in data:
                i += 1
                p = outdir / f"exec_{date}_cell{n}_{i}.png"
                p.write_bytes(base64.b64decode(data["image/png"]))
                saved[(n, i)] = p
                print(f"wrote {p.relative_to(AN)}")
    return saved


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else "20261128"
    all_saved = {}
    for name, sub in NOTEBOOKS.items():
        outdir = AN / sub
        outdir.mkdir(exist_ok=True)
        all_saved[sub] = export(AN / name, outdir, date)

    PLOTS.mkdir(parents=True, exist_ok=True)
    key = {
        "polaris_grid.png": all_saved["hsd"][(7, 1)],       # hsd combined Tukey grid
        "mace_grid.png": all_saved["cliffs"][(17, 1)],      # cliffs combined Tukey grid
        "polaris_subset_grid.png": all_saved["hsd_subset"][(8, 1)],
        "polaris_subset_selected.png": all_saved["hsd_subset"][(13, 1)],
        "mace_subset_grid.png": all_saved["cliffs_subset"][(19, 1)],
        "mace_subset_cliffdiff.png": all_saved["cliffs_subset"][(17, 1)],
    }
    for dest_name, src in key.items():
        shutil.copy(src, PLOTS / dest_name)
        print(f"copied {src.name} -> plots/{dest_name}")
    # Nemenyi rank bars: cells print + save .eps only -> gs-convert
    for dest_name, eps in (("polaris_ranking.png", AN / "hsd" / "nemenyi_ranks.eps"),
                           ("mace_ranking.png", AN / "cliffs" / "nemenyi_ranks.eps")):
        subprocess.run(["gs", "-dNOPAUSE", "-dBATCH", "-sDEVICE=png16m",
                        "-r200", f"-sOutputFile={PLOTS / dest_name}", str(eps)],
                       check=True, capture_output=True)
        print(f"gs-converted {eps.name} -> plots/{dest_name}")


if __name__ == "__main__":
    main()
