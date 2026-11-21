# Copyright (c) 2026 Jackson Burns. MIT license.
"""RTM-head development harness for tdcommons/lipophilicity-astrazeneca.

MODEL SELECTION ONLY on an internal split of the polaris TRAIN data
(subtrain -> subval). The polaris test labels are hidden; final gate numbers
come from evaluate.py runs recorded in the ledger. No leakage.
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

logp = open("output/regfix/dev_lipo.log", "w")
OUTJ = Path("output/regfix/dev_lipo.jsonl")

def w(*a):
    print(*a, file=logp, flush=True)
    print(*a, flush=True)

bm = po.load_benchmark("tdcommons/lipophilicity-astrazeneca")
train, _ = bm.get_train_test_split()
tdf = train.as_dataframe()
scol, tcol = list(bm.input_cols)[0], list(bm.target_cols)[0]
ok = np.array([Chem.MolFromSmiles(s) is not None for s in tdf[scol]])
X = tdf[scol].to_numpy()[ok]
y = tdf[tcol].to_numpy()[ok]
rng = np.random.RandomState(2026)
idx = rng.permutation(len(X))
nval = len(X) // 5
vi, ti = idx[:nval], idx[nval:]
xtr, ytr, xva, yva = X[ti], y[ti], X[vi], y[vi]
w(f"subtrain={len(xtr)} subval={len(xva)}")

def run(tag, **cfg):
    t0 = time.time()
    clauses = cfg.pop("clauses", 500)
    tm = GraphTM(n_clauses=clauses, task="regression", reg_mode="rtm",
                 verbose=False, **cfg)
    tm.fit(xtr, ytr, vocab=mg.build_symbol_vocab(xtr))
    sc_tr = tm.score(xtr)
    sc_va = tm.score(xva)
    comp_va = tm._rtm_composite(sc_va)
    pred = np.asarray(tm.predict(xva))
    mae = float(np.abs(pred - yva).mean())
    base = float(np.abs(ytr.mean() - yva).mean())
    rho = float(spearmanr(comp_va, yva).statistic)
    rho_pred = float(spearmanr(pred, yva).statistic)
    rho_tr = float(spearmanr(tm._rtm_composite(sc_tr), ytr).statistic)
    row = dict(tag=tag, mae=round(mae, 3), baseline=round(base, 3),
               rho_composite_val=round(rho, 3), rho_pred_val=round(rho_pred, 3),
               rho_composite_train=round(rho_tr, 3),
               pred_std=round(float(pred.std()), 3), ytr_std=round(float(ytr.std()), 3),
               wall=round(time.time() - t0, 1), cfg=cfg | {"clauses": clauses})
    w(json.dumps(row))
    with open(OUTJ, "a") as f:
        f.write(json.dumps(row) + "\n")
    result_ledger.record(source="regfix_dev", benchmark="lipophilicity-subval",
                         seed=cfg.get("seed", 42),
                         params=dict(clauses=clauses, T=cfg.get("T", 1000),
                                     s=cfg.get("s", 1.0), depth=cfg.get("depth", 2),
                                     epochs=cfg.get("epochs", 25),
                                     max_included_literals=cfg.get("max_included_literals", 8),
                                     one_hot=cfg.get("one_hot", False),
                                     reg_mode="rtm", n_thresholds=cfg.get("n_thresholds", 16),
                                     task="regression"),
                         metrics=dict(mae_subval=mae, mae_baseline_subval=base,
                                      spearman_subval=rho, wall_s=row["wall"],
                                      n_train=len(xtr)),
                         extra={"dev": True, "tag": tag})
    return row

GRID = json.loads(sys.argv[1]) if len(sys.argv) > 1 else [
    dict(tag="base", n_thresholds=16),
    dict(tag="onehot", n_thresholds=16, one_hot=True),
    dict(tag="onehot_K32", n_thresholds=32, one_hot=True),
    dict(tag="onehot_maxlit4", n_thresholds=16, one_hot=True, max_included_literals=4),
    dict(tag="onehot_s2", n_thresholds=16, one_hot=True, s=2.0),
    dict(tag="onehot_ep50", n_thresholds=16, one_hot=True, epochs=50),
    dict(tag="base_maxlit4", n_thresholds=16, max_included_literals=4),
    dict(tag="base_T2000", n_thresholds=16, T=2000),
]
for cfg in GRID:
    run(**cfg)
w("done")
