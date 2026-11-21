# Copyright (c) 2026 Jackson Burns. MIT license.
"""Ensemble dev harness: average shrunk-calibrated RTM predictions over
seeds on the lipophilicity internal split (model selection only)."""
import sys, time, json
from pathlib import Path
import numpy as np
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import polaris as po
from rdkit import Chem
from scipy.stats import spearmanr
import molecule_graph as mg
from graph_tm_single import GraphTM
import result_ledger

logp = open("output/regfix/dev_ens.log", "w")
def w(*a):
    print(*a, file=logp, flush=True)
    print(*a, flush=True)

bm = po.load_benchmark("tdcommons/lipophilicity-astrazeneca")
train, _ = bm.get_train_test_split()
tdf = train.as_dataframe()
scol, tcol = list(bm.input_cols)[0], list(bm.target_cols)[0]
ok = np.array([Chem.MolFromSmiles(s) is not None for s in tdf[scol]])
X = tdf[scol].to_numpy()[ok]; y = tdf[tcol].to_numpy()[ok]
rng = np.random.RandomState(2026)
idx = rng.permutation(len(X)); nval = len(X)//5
vi, ti = idx[:nval], idx[nval:]
xtr, ytr, xva, yva = X[ti], y[ti], X[vi], y[vi]
med = float(np.median(ytr)); mean = float(np.mean(ytr))
w(f"const-median MAE {np.abs(yva-med).mean():.4f}  const-mean MAE {np.abs(yva-mean).mean():.4f}")

CFG = dict(n_thresholds=16, T=2000, clauses=500, epochs=25, depth=2, s=1.0,
           max_included_literals=8, one_hot=False)
if len(sys.argv) > 1:
    CFG = json.loads(sys.argv[1])

preds, rhos = [], []
t0 = time.time()
for k in range(CFG.pop("m", 5)):
    tm = GraphTM(n_clauses=CFG["clauses"], task="regression", reg_mode="rtm",
                 T=CFG["T"], s=CFG["s"], depth=CFG["depth"], epochs=CFG["epochs"],
                 max_included_literals=CFG["max_included_literals"],
                 one_hot=CFG["one_hot"], n_thresholds=CFG["n_thresholds"],
                 seed=42 + 1000*k)
    tm.fit(xtr, ytr, vocab=mg.build_symbol_vocab(xtr))
    p = np.asarray(tm.predict(xva))
    preds.append(p)
    comp = tm._rtm_composite(tm.score(xva))
    rhos.append(float(spearmanr(comp, yva).statistic))
    w(f"seed {42+1000*k}: val rho(comp) {rhos[-1]:.3f} single MAE {np.abs(p-yva).mean():.4f} "
      f"pred_std {p.std():.3f}")
P = np.array(preds)
inter = np.corrcoef(P)
w(f"inter-seed pred corr mean {(inter[np.triu_indices(len(P),1)].mean()):.3f}")
for m in range(1, len(P)+1):
    ens = P[:m].mean(axis=0)
    mae = float(np.abs(ens - yva).mean())
    rho = float(spearmanr(ens, yva).statistic)
    w(f"ENSEMBLE m={m}: MAE {mae:.4f} rho {rho:.3f} pred_std {ens.std():.3f} wall {time.time()-t0:.0f}s")
    result_ledger.record(source="regfix_dev", benchmark="lipophilicity-subval-ens",
                         seed=42,
                         params=dict(clauses=CFG["clauses"], T=CFG["T"], s=CFG["s"],
                                     depth=CFG["depth"], epochs=CFG["epochs"],
                                     max_included_literals=CFG["max_included_literals"],
                                     one_hot=CFG["one_hot"], reg_mode="rtm",
                                     n_thresholds=CFG["n_thresholds"], m=m,
                                     task="regression"),
                         metrics=dict(mae_subval=mae, spearman_subval=rho,
                                      const_median=float(np.abs(yva-med).mean()),
                                      wall_s=round(time.time()-t0,1), n_train=len(xtr)),
                         extra={"dev": True, "ens": True})
w("done")
