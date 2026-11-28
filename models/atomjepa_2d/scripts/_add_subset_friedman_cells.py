#!/usr/bin/env python3
"""Phase H: append the friedman+Nemenyi ranking cell to the two subset
notebooks (mirroring hsd.ipynb cell 11 / cliffs.ipynb cell 19) so the
published-paper pool gets avg-rank tables with both Atom-JEPA-2D arms."""
import json
from pathlib import Path

AN = Path("/home/jackson/chemeleon-working/analysis")

HSD_SRC = '''# Ranking analysis: friedman + Nemenyi average ranks (phase H: both Atom-JEPA-2D arms)
from scipy.stats import rankdata, norm
import matplotlib.pyplot as plt

# Per (model, benchmark): mean score over seeds; scale MSE/MAE so higher = better (matches cell 8)
piv = df.pivot_table(index="benchmark", columns="model", values="score", aggfunc="mean")
for benchmark in piv.index:
    if metrics[benchmark].label in {"mean_squared_error", "mean_absolute_error"}:
        row = piv.loc[benchmark].dropna()
        piv.loc[benchmark] = (row.max() - piv.loc[benchmark]) / (row.max() - row.min())

_full = piv.dropna()
n, k = _full.shape
friedman_stat, friedman_p = friedmanchisquare(*[_full[c].values for c in _full.columns])
print(f"Friedman chi2={friedman_stat:.2f} p={friedman_p:.3e} over {n} complete benchmarks x {k} models (higher score = better)")

# rank on NEGATED scores so rank 1 = best (highest polaris score)
ranks = _full.apply(lambda row: pd.Series(rankdata(-row.values.astype(float), method="average"), index=_full.columns), axis=1)
avg_rank = ranks.mean().sort_values()  # rank 1 = best (highest score)
alpha = 0.05
cd = norm.ppf(1 - alpha / 2) * np.sqrt(k * (k + 1) / (6.0 * n))
print(f"Nemenyi critical difference (alpha={alpha}, n={n}, k={k}): {cd:.2f}")
rank_table = pd.DataFrame({"mean score": _full.mean().round(4), "avg rank": avg_rank.round(2)})
ref = "CheMeleon"
rank_table[f"rank diff vs {ref}"] = (avg_rank - avg_rank[ref]).round(2)
rank_table[f"significant vs {ref} (Nemenyi)"] = (avg_rank - avg_rank[ref]).abs() > cd
print(rank_table.sort_values("avg rank").to_string())
rank_table.to_csv(outdir / "nemenyi_ranks.csv")
fig_r, ax_r = plt.subplots(figsize=(6, 0.45 * k + 1))
avg_rank.sort_values().plot(kind="barh", ax=ax_r)
ax_r.set_title(f"Friedman average ranks (n={n}, k={k}, CD={cd:.2f})")
ax_r.set_ylabel("Average rank")
fig_r.tight_layout()
fig_r.savefig(outdir / "nemenyi_ranks.eps", dpi=300)
plt.close(fig_r)'''

CLIFFS_SRC = '''# Ranking analysis: friedman + Nemenyi average ranks (phase H: both Atom-JEPA-2D arms)
from scipy.stats import rankdata, norm, friedmanchisquare
import matplotlib.pyplot as plt

# per (model, benchmark): molecule-count-weighted RMSE combining cliff+noncliff (mean over seeds first)
_sub = df.groupby(["model", "benchmark", "subtask"])["score"].mean().reset_index()
_bench = []
for (model, benchmark), g in _sub.groupby(["model", "benchmark"]):
    w = np.array([size_dict["CHEMBL" + benchmark][s] for s in g["subtask"]], dtype=float)
    _bench.append({"model": model, "benchmark": benchmark, "rmse": float(np.average(g["score"].values, weights=w))})
piv = pd.DataFrame(_bench).pivot(index="benchmark", columns="model", values="rmse")
_full = piv.dropna()
n, k = _full.shape
friedman_stat, friedman_p = friedmanchisquare(*[_full[c].values for c in _full.columns])
print(f"Friedman chi2={friedman_stat:.2f} p={friedman_p:.3e} over {n} complete benchmarks x {k} models (RMSE, lower is better)")

ranks = _full.apply(lambda row: pd.Series(rankdata(row.values.astype(float), method="average"), index=_full.columns), axis=1)
avg_rank = ranks.mean().sort_values()  # rank 1 = best (lowest RMSE)
alpha = 0.05
cd = norm.ppf(1 - alpha / 2) * np.sqrt(k * (k + 1) / (6.0 * n))
print(f"Nemenyi critical difference (alpha={alpha}, n={n}, k={k}): {cd:.2f}")
rank_table = pd.DataFrame({"mean RMSE": _full.mean().round(4), "avg rank": avg_rank.round(2)})
ref = "CheMeleon"
rank_table[f"rank diff vs {ref}"] = (avg_rank - avg_rank[ref]).round(2)
rank_table[f"significant vs {ref} (Nemenyi)"] = (avg_rank - avg_rank[ref]).abs() > cd
print(rank_table.sort_values("avg rank").to_string())
Path("cliffs_subset").mkdir(exist_ok=True)
rank_table.to_csv("cliffs_subset/nemenyi_ranks.csv")
fig_r, ax_r = plt.subplots(figsize=(6, 0.45 * k + 1))
avg_rank.sort_values(ascending=False).plot(kind="barh", ax=ax_r)
ax_r.set_title(f"Friedman average ranks (n={n}, k={k}, CD={cd:.2f})")
ax_r.set_ylabel("Average rank")
fig_r.tight_layout()
fig_r.savefig("cliffs_subset/nemenyi_ranks.eps", dpi=300)
plt.close(fig_r)'''


def add_cell(path, src, marker):
    nb = json.load(open(path))
    if any(marker in ''.join(c['source']) for c in nb['cells']):
        print(path, '- cell already present, skip')
        return
    nb['cells'].append({"cell_type": "code", "execution_count": None,
                        "metadata": {}, "outputs": [],
                        "source": src.splitlines(keepends=True)})
    json.dump(nb, open(path, 'w'), indent=1, ensure_ascii=False)
    print(path, '- appended cell', len(nb['cells']) - 1)


add_cell(AN / "hsd_subset.ipynb", HSD_SRC, 'friedman + Nemenyi average ranks (phase H')
add_cell(AN / "cliffs_subset.ipynb", CLIFFS_SRC, 'friedman + Nemenyi average ranks (phase H')
for p in ('hsd_subset', 'cliffs_subset'):
    nb = json.load(open(AN / f"{p}.ipynb"))
    print(p, 'cells:', len(nb['cells']))
