# Copyright (c) 2026 Jackson Burns. MIT license.
"""Reference pyTsetlinMachine RegressionTsetlinMachine sanity run.

Proves the DATA (Morgan-fingerprint features of the same dataset/split) is
learnable by the canonical RTM on CPU: lipophilicity-astrazeneca (polaris
split) + CHEMBL4005_Ki / CHEMBL1862_Ki (official MoleculeACE splits).
Records to the ledger for the audit trail.
"""
import sys, time
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings("ignore")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                       "reference/pyTsetlinMachine"))
import pandas as pd
import polaris as po
from rdkit import Chem
from rdkit.Chem import rdFingerprintGenerator
from pyTsetlinMachine.tm import RegressionTsetlinMachine
import result_ledger
from scipy.stats import spearmanr

OUT = Path("output/regfix/ref_rtm.jsonl")
logf = open("output/regfix/ref_rtm.log", "w")

def w(*a):
    print(*a, file=logf, flush=True)
    print(*a, flush=True)

mg_gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)

def to_bits(smiles):
    X = np.zeros((len(smiles), 1024), dtype=np.uint32)
    for i, s in enumerate(smiles):
        fp = mg_gen.GetFingerprintAsNumPy(Chem.MolFromSmiles(s))
        X[i, :] = fp.astype(np.uint32)
    return X

def run(name, xtr, ytr, xte, yte, T=1000, clauses=2000, s=8.0, epochs=25,
        maxlit=8):
    t0 = time.time()
    Xtr, Xte = to_bits(xtr), to_bits(xte)
    tm = RegressionTsetlinMachine(number_of_clauses=clauses, T=T, s=s,
                                  weighted_clauses=True,
                                  max_included_literals=maxlit)
    tm.fit(Xtr, ytr, epochs=epochs)
    pred = tm.predict(Xte)
    mae = float(np.abs(pred - yte).mean())
    base = float(np.abs(ytr.mean() - yte).mean())
    rho = float(spearmanr(pred, yte).statistic)
    w(f"{name}: MAE {mae:.3f} baseline {base:.3f} spearman {rho:.3f} "
      f"pred_std {pred.std():.3f} y_std {yte.std():.3f} wall {time.time()-t0:.0f}s")
    row = dict(bench=name, mae=mae, baseline=base, spearman=rho,
               clauses=clauses, T=T, s=s, epochs=epochs, maxlit=maxlit,
               wall=round(time.time()-t0,1))
    with open(OUT, "a") as f:
        f.write(__import__("json").dumps(row) + "\n")
    result_ledger.record(source="regfix_refrtm", benchmark=name, seed=42,
                         params=dict(clauses=clauses, T=T, s=s, epochs=epochs,
                                     reg_mode="reference-pytm", task="regression"),
                         metrics=dict(mae=mae, mae_mean_baseline=base,
                                      spearman=rho, wall_s=round(time.time()-t0,1),
                                      n_train=len(xtr)),
                         extra={"impl": "pyTsetlinMachine CPU RTM, Morgan FP"})

# --- lipophilicity (polaris split; test labels hidden from us for scoring
#     is NOT the case locally? polaris hides test y in get_train_test_split?
#     check availability: tdcommons lipophilicity provides test y in df)
bm = po.load_benchmark("tdcommons/lipophilicity-astrazeneca")
train, test = bm.get_train_test_split()
tdf, edf = train.as_dataframe(), test.as_dataframe()
scol = list(bm.input_cols)[0]; tcol = list(bm.target_cols)[0]
ktr = np.array([Chem.MolFromSmiles(s) is not None for s in tdf[scol]])
kte = np.array([Chem.MolFromSmiles(s) is not None for s in edf[scol]])
has_te_y = tcol in edf.columns
w("lipo test labels visible:", has_te_y)
if has_te_y:
    run("tdcommons/lipophilicity-astrazeneca",
        tdf[scol].to_numpy()[ktr], tdf[tcol].to_numpy()[ktr],
        edf[scol].to_numpy()[kte], edf[tcol].to_numpy()[kte])

for bench in ("CHEMBL4005_Ki", "CHEMBL1862_Ki"):
    df = pd.read_csv(
        f"https://raw.githubusercontent.com/molML/MoleculeACE/7e6de0bd2968c56589c580f2a397f01c531ede26/MoleculeACE/Data/benchmark_data/{bench}.csv")
    tr, te = df[df["split"] == "train"], df[df["split"] == "test"]
    ktr = np.array([Chem.MolFromSmiles(s) is not None for s in tr["smiles"]])
    kte = np.array([Chem.MolFromSmiles(s) is not None for s in te["smiles"]])
    run(f"MoleculeACE/{bench}",
        tr["smiles"].to_numpy()[ktr], tr["y"].to_numpy()[ktr],
        te["smiles"].to_numpy()[kte], te["y"].to_numpy()[kte])
w("done")
