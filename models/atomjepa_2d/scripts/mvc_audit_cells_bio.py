#!/usr/bin/env python
"""Audit the Bio MVC predictions tree vs the protocol matrix.

Integrity guard (mvc-benchmark-workflow): a driver rc=0 can hide a vacuous
sweep, so require ONE CSV per expected cell and the 8-column schema.
ST: 15 endpoints x 25 = 375; MT: 6 families x 25 = 150.

    python mvc_audit_cells_bio.py st|mt   (MVC_BIO_STUDY overrides the dir)
"""
import os
import sys
from pathlib import Path

STUDY = Path(os.environ.get(
    "MVC_BIO_STUDY",
    str(Path.home() / "src/model-validation-central/studies/atomjepa2dbio")))
DATASETS = {
    "biogen": ["LOG_SOL", "LOG_HLM", "LOG_RLM", "LOG_MDR1_ER", "LOG_HPPB",
               "LOG_RPPB"],
    "expansion": ["LogD", "LogS", "LOG_HLM", "LOG_MLM", "LOG_Caco_AB",
                  "LOG_Caco_Efflux", "LOG_MPPB", "LOG_MBPB", "LOG_MGMB"],
}
FAMS = {ds: None for ds in DATASETS}   # families come from the study config
COLS = ["method", "endpoint", "repeat", "fold", "Name", "SMILES", "y_true",
        "y_pred"]

mode = sys.argv[1] if len(sys.argv) > 1 else "st"
method = {"st": "bio2d_st", "mt": "bio2d_mt"}[mode]
units = DATASETS if mode == "st" else {
    ds: ["physchem_binding", "metabolism", "permeability"] for ds in DATASETS}

ok = bad = missing = 0
issues = []
for ds, us in units.items():
    for unit in us:
        for r in range(5):
            for f in range(5):
                p = STUDY / "predictions" / ds / method / f"{unit}_r{r}_f{f}.csv"
                if not p.exists():
                    missing += 1
                    issues.append(f"MISSING {ds}/{method}/{unit}_r{r}_f{f}")
                    continue
                with open(p) as fh:
                    header = fh.readline().strip().split(",")
                    nrows = sum(1 for _ in fh)
                if header != COLS:
                    bad += 1
                    issues.append(f"SCHEMA {p.name}: {header}")
                elif nrows < 5:
                    bad += 1
                    issues.append(f"SHORT {p.name}: {nrows} rows")
                else:
                    ok += 1
total = ok + bad + missing
print(f"audit {method}: {ok}/{total} cells ok, {bad} schema/short, "
      f"{missing} missing")
for line in issues[:25]:
    print(" ", line)
sys.exit(0 if (bad == 0 and missing == 0) else 1)
