#!/usr/bin/env python
"""Audit predictions tree vs the protocol matrix (25 folds x 15 endpoints)."""
import sys
from pathlib import Path

import pandas as pd

STUDY = Path.home() / "src/model-validation-central/studies/atomjepa2d"
DATASETS = {
    "biogen": ["LOG_SOL", "LOG_HLM", "LOG_RLM", "LOG_MDR1_ER", "LOG_HPPB", "LOG_RPPB"],
    "expansion": ["LogD", "LogS", "LOG_HLM", "LOG_MLM", "LOG_Caco_AB",
                  "LOG_Caco_Efflux", "LOG_MPPB", "LOG_MBPB", "LOG_MGMB"],
}
COLS = ["method", "endpoint", "repeat", "fold", "Name", "SMILES", "y_true", "y_pred"]

mode = sys.argv[1] if len(sys.argv) > 1 else "st"
method = {"st": "atomjepa2d_st", "mt": "atomjepa2d_mt",
          "mtc": "atomjepa2d_mtc"}[mode]
if mode == "mtc":
    units = {"biogen": ["all"],
             "expansion": ["physchem_binding", "metabolism", "permeability"]}
    want_fams = {"biogen": 25, "expansion": 75}
else:
    units = DATASETS if mode == "st" else {
        "biogen": ["physchem_binding", "metabolism", "permeability"],
        "expansion": ["physchem_binding", "metabolism", "permeability"]}
    want_fams = None

ok = crash = missing = 0
issues = []
for ds, us in units.items():
    if want_fams:
        want = want_fams[ds]
    else:
        want = 150 if ds == "biogen" else 225 if mode == "st" else 75
    d = STUDY / "predictions" / ds / method
    files = sorted(d.glob("*_r*_f*.csv")) if d.exists() else []
    for unit in us:
        for r in range(5):
            for f in range(5):
                p = d / f"{unit}_r{r}_f{f}.csv"
                if not p.exists():
                    missing += 1
                    continue
                df = pd.read_csv(p)
                if list(df.columns) != COLS:
                    crash += 1
                    issues.append(f"{p.name}: schema {list(df.columns)}")
                    continue
                if df[["y_true", "y_pred"]].isna().any().any() \
                        or not (df["method"] == method).all():
                    crash += 1
                    issues.append(f"{p.name}: NaN/method")
                    continue
                # y_true joins from master
                m = pd.read_csv(STUDY / "data" / ds / "master.csv").set_index("Name")
                for ep in df["endpoint"].unique():
                    sub = df[df["endpoint"] == ep]
                    yt = m.loc[sub["Name"], ep].to_numpy()
                    if not (abs(sub["y_true"].to_numpy() - yt) < 1e-9).all():
                        crash += 1
                        issues.append(f"{p.name} {ep}: y_true mismatch")
                        break
                ok += 1
    print(f"{ds} {method}: {len(files)} files ({want} expected)")
print(f"cells: {ok} ok, {crash} bad, {missing} missing")
if issues:
    print("\n".join(issues[:10]))
