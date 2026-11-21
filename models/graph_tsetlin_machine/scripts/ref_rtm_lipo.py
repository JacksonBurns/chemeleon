# Copyright (c) 2026 Jackson Burns. MIT license.
"""Reference CPU RTM on lipophilicity Morgan FP (polaris hidden test):
sanity upper reference proving the DATA is TM-learnable. Ledger-recorded."""
import sys, time
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference/pyTsetlinMachine"))
import polaris as po
from rdkit import Chem
from rdkit.Chem import rdFingerprintGenerator
from pyTsetlinMachine.tm import RegressionTsetlinMachine
import result_ledger

logf = open("output/regfix/ref_rtm_lipo.log", "w")
def w(*a):
    print(*a, file=logf, flush=True)
    print(*a, flush=True)

bm = po.load_benchmark("tdcommons/lipophilicity-astrazeneca")
train, test = bm.get_train_test_split()
tdf, edf = train.as_dataframe(), test.as_dataframe()
scol, tcol = list(bm.input_cols)[0], list(bm.target_cols)[0]
ktr = np.array([Chem.MolFromSmiles(s) is not None for s in tdf[scol]])
kte = np.array([Chem.MolFromSmiles(s) is not None for s in edf[scol]])
xtr, ytr = tdf[scol].to_numpy()[ktr], tdf[tcol].to_numpy()[ktr]
xte = edf[scol].to_numpy()[kte]
gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)

def bits(smis):
    X = np.zeros((len(smis), 1024), dtype=np.uint32)
    for i, s in enumerate(smis):
        X[i, :] = gen.GetFingerprintAsNumPy(Chem.MolFromSmiles(s)).astype(np.uint32)
    return X

Xtr, Xte = bits(xtr), bits(xte)
for (clauses, T, s, ep) in [(2000, 1000, 8.0, 25), (2000, 1000, 8.0, 50),
                            (4000, 2000, 8.0, 50), (4000, 2000, 4.0, 100)]:
    t0 = time.time()
    tm = RegressionTsetlinMachine(clauses, T, s, weighted_clauses=True,
                                  max_included_literals=8)
    tm.fit(Xtr, ytr, epochs=ep)
    pred = tm.predict(Xte)
    res = bm.evaluate(pred).results
    mae = float(res.query(f"Metric == '{bm.main_metric.label}'")["Score"].values[0])
    w(f"ref-RTM lipo clauses={clauses} T={T} s={s} ep={ep}: polaris MAE {mae:.4f} "
      f"pred_std {pred.std():.3f} wall {time.time()-t0:.0f}s")
    result_ledger.record(
        source="regfix_refrtm", benchmark="tdcommons/lipophilicity-astrazeneca",
        seed=42,
        params=dict(clauses=clauses, T=T, s=s, epochs=ep,
                    reg_mode="reference-pytm", task="regression"),
        metrics=dict(mean_absolute_error=mae, pred_std=float(pred.std()),
                     wall_s=round(time.time() - t0, 1), n_train=len(xtr)),
        extra={"impl": "pyTsetlinMachine CPU RTM, Morgan FP",
               "note": "sanity upper reference (polaris hidden test)"})
w("done")
