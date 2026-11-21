# Copyright (c) 2026 Jackson Burns. MIT license.
"""Dev harness: RTM regression head on toy MolWt pool — full diagnostics."""
import sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from graph_tm_single import GraphTM
from rdkit import Chem
from rdkit.Chem import Descriptors
import molecule_graph as mg
import result_ledger

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("output/dev_rtm_toy.log")
KW = dict(k for k in (a.split("=") for a in sys.argv[2:]))
logf = open(OUT, "w")


def w(*a):
    print(*a, file=logf, flush=True)
    print(*a, flush=True)


def toy_pool():
    pool = []
    for c in range(1, 12):
        for n in range(0, 5):
            for o in range(0, 5):
                smi = "C" * c + "N" * n + "O" * o
                m = Chem.MolFromSmiles(smi)
                if m is not None and m.GetNumAtoms() == c + n + o:
                    pool.append(Chem.MolToSmiles(m))
    pool = sorted(set(pool))
    rng = np.random.default_rng(3)
    rng.shuffle(pool)
    tr, te = np.array(pool[:180]), np.array(pool[180:240])
    ytr = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in tr])
    yte = np.array([Descriptors.MolWt(Chem.MolFromSmiles(s)) for s in te])
    return tr, ytr, te, yte


def main():
    clauses = int(KW.get("clauses", 500))
    T = int(KW.get("T", 1000))
    s = float(KW.get("s", 1.0))
    depth = int(KW.get("depth", 2))
    epochs = int(KW.get("epochs", 25))
    K = int(KW.get("K", 16))
    mode = KW.get("mode", "rtm")
    seed = int(KW.get("seed", 42))
    tr, ytr, te, yte = toy_pool()
    t0 = time.time()
    tm = GraphTM(n_clauses=clauses, T=T, s=s, depth=depth, epochs=epochs,
                 max_included_literals=int(KW.get("maxlit", 8)),
                 task="regression", reg_mode=mode, n_thresholds=K, seed=seed)
    tm.fit(tr, ytr, vocab=mg.build_symbol_vocab(list(tr)))
    pred = np.asarray(tm.predict(te))
    score_tr = tm.score(tr)
    score_te = tm.score(te)
    mae = float(np.abs(pred - yte).mean())
    base = float(np.abs(ytr.mean() - yte).mean())
    from scipy.stats import spearmanr
    rho = float(spearmanr(pred, yte).statistic)
    w(f"=== toy rtm: clauses={clauses} T={T} s={s} depth={depth} epochs={epochs} K={K} mode={mode} seed={seed}")
    w(f"MAE {mae:.2f}  baseline(mean) {base:.2f}  spearman {rho:.3f}")
    w(f"pred: min {pred.min():.1f} max {pred.max():.1f} std {pred.std():.1f} "
      f"| yte: min {yte.min():.1f} max {yte.max():.1f} std {yte.std():.1f}")
    w(f"train composite scores: mean {score_tr.mean(0).round(1)}")
    w(f"test composite scores:  mean {score_te.mean(0).round(1)}")
    w(f"wall {time.time()-t0:.1f}s")
    result_ledger.record(source="regfix", benchmark="toy:MolWt-rtm", seed=seed,
                         params=dict(clauses=clauses, T=T, s=s, depth=depth,
                                     epochs=epochs, reg_mode=mode, n_thresholds=K,
                                     task="regression"),
                         metrics=dict(mae=mae, mae_mean_baseline=base,
                                      spearman=rho, wall_s=round(time.time()-t0, 1),
                                      n_train=len(tr), pred_std=float(pred.std())))


if __name__ == "__main__":
    main()
