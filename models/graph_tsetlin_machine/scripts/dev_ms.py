# Copyright (c) 2026 Jackson Burns. MIT license.
"""Multi-seed config search on the lipophilicity internal split.

For each config, fit m seeds (subtrain -> subval), report MAE + composite
spearman per seed and the ensemble. Model selection uses ONLY train-side
data (polaris test labels hidden; final gates via evaluate.py + ledger).
"""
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

logp = open("output/regfix/dev_ms.log", "w")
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
med = float(np.median(ytr))
w(f"const-median MAE {np.abs(yva-med).mean():.4f} n_tr={len(xtr)} n_va={len(xva)}")

SEEDS = [42, 1042, 2042]
def run(tag, seeds=SEEDS, ens=True, **cfg):
    t0 = time.time()
    vocab = mg.build_symbol_vocab(xtr, features=cfg.get("features", "basic"))
    preds, rhos = [], []
    for seed in seeds:
        tm = GraphTM(task="regression", reg_mode="rtm", seed=seed, **cfg)
        tm.fit(xtr, ytr, vocab=vocab)
        p = np.asarray(tm.predict(xva))
        preds.append(p)
        comp = tm._rtm_composite(tm.score(xva))
        rhos.append(float(spearmanr(comp, yva).statistic))
    maes = [float(np.abs(p - yva).mean()) for p in preds]
    row = dict(tag=tag, cfg=cfg, maes=[round(m, 4) for m in maes],
               rhos=[round(r, 3) for r in rhos],
               mae_mean=round(float(np.mean(maes)), 4),
               rho_mean=round(float(np.mean(rhos)), 3),
               wall=round(time.time() - t0, 1))
    if ens and len(preds) > 1:
        e = np.mean(preds, axis=0)
        row["ens_mae"] = round(float(np.abs(e - yva).mean()), 4)
        row["ens_rho"] = round(float(spearmanr(e, yva).statistic), 3)
    w(json.dumps(row))
    with open("output/regfix/dev_ms.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    result_ledger.record(source="regfix_dev", benchmark="lipophilicity-subval-ms",
                         seed=seeds[0],
                         params=dict(clauses=cfg.get("n_clauses", 500),
                                     T=cfg.get("T", 1000), s=cfg.get("s", 1.0),
                                     s_norm=cfg.get("s_norm", 1.0),
                                     depth=cfg.get("depth", 2),
                                     epochs=cfg.get("epochs", 25),
                                     max_included_literals=cfg.get("max_included_literals", 8),
                                     one_hot=cfg.get("one_hot", False),
                                     reg_mode="rtm",
                                     n_thresholds=cfg.get("n_thresholds", 16),
                                     task="regression"),
                         metrics=dict(mae_subval_mean=row["mae_mean"],
                                      spearman_subval_mean=row["rho_mean"],
                                      mae_subval=maes, spearman_subval=rhos,
                                      ens_mae=row.get("ens_mae"),
                                      const_median=float(np.abs(yva-med).mean()),
                                      wall_s=row["wall"], n_train=len(xtr)),
                         extra={"dev": True, "tag": tag, "seeds": seeds})
    return row

CONFIGS = json.loads(sys.argv[1]) if len(sys.argv) > 1 else [
    dict(tag="A_c1000K8T2000ml6", n_clauses=1000, n_thresholds=8, T=2000, max_included_literals=6),
    dict(tag="B_A_ep50", n_clauses=1000, n_thresholds=8, T=2000, max_included_literals=6, epochs=50),
    dict(tag="C_A_snorm2", n_clauses=1000, n_thresholds=8, T=2000, max_included_literals=6, s_norm=2.0),
    dict(tag="D_A_onehot", n_clauses=1000, n_thresholds=8, T=2000, max_included_literals=6, one_hot=True),
    dict(tag="E_K16c1000T2000ep50", n_clauses=1000, n_thresholds=16, T=2000, max_included_literals=6, epochs=50),
    dict(tag="F_c500K8T2000ml3", n_clauses=500, n_thresholds=8, T=2000, max_included_literals=3),
]
for c in CONFIGS:
    run(**c)
w("done")
