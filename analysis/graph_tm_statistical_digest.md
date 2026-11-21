# GraphTM Statistical Comparison Digest

Regenerated: 2026-11-21 by executing `analysis/hsd.ipynb` (Polaris) and `analysis/cliffs.ipynb`
(MoleculeACE) with `GraphTM.md` added to the model pool. All figures in `analysis/hsd/` and
`analysis/cliffs/` now include GraphTM. Subset variants (`hsd_subset.ipynb`, `cliffs_subset.ipynb`)
were re-run unchanged — they hard-code the 8-model paper subset, so GraphTM is **not** in them.
`analysis/fine-tuning/plot_figure.ipynb` was skipped (GraphTM has no fine-tuning curves).

Data pool:
- **Polaris** (`hsd/source_data.csv`): 2,093 rows, **15 models**, 28 benchmarks (GraphTM: 133 rows,
  27/28 — `polaris/adme-fang-rppb-1` omitted, spearmanr NaN on all 5 seeds; see
  `polaris_results/GraphTM.md` header).
- **MoleculeACE** (`cliffs/source_data.csv`): 4,140 rows, **14 models**, 30 benchmarks
  (GraphTM: 300 rows, 5 seeds x 30 x cliff/noncliff RMSE).

## Friedman + Nemenyi average ranks (new ranking cells appended to both notebooks)

Higher Polaris main-metric score = better (MSE/MAE min-max scaled per benchmark, as in the
notebook); lower MoleculeACE RMSE = better. Complete blocks only (benchmarks where all models
have scores). Outputs: `hsd/nemenyi_ranks.{csv,eps}`, `cliffs/nemenyi_ranks.{csv,eps}`.

### Polaris (27 complete benchmarks, k=15; Friedman chi2 = 163.62, p = 1.3e-27; Nemenyi CD = 2.39)

| rank | model | avg rank | mean score |
|---|---|---|---|
| 1 | CheMeleon | 4.07 | 0.745 |
| 2 | RF_Morgan_Physchem | 4.19 | 0.713 |
| 3 | minimol | 4.81 | 0.686 |
| 4 | RF | 5.07 | 0.681 |
| 5 | MLP_PLR_Pretrained | 6.11 | 0.679 |
| 6 | fastprop | 6.93 | 0.669 |
| 7 | RF_Mordred | 8.15 | 0.656 |
| 8 | MoLFormer | 8.70 | 0.569 |
| 9 | PCA_MLP_Prefitted | 8.78 | 0.643 |
| 10 | PCA_MLP | 8.81 | 0.642 |
| 11 | Chemprop | 8.89 | 0.623 |
| 12 | Chemprop_Mordred | 9.19 | 0.619 |
| 13 | RF_Morgan | 9.30 | 0.617 |
| 14 | MolCLR | 12.59 | 0.480 |
| **15** | **GraphTM** | **14.41** | **0.318** |

GraphTM is statistically **worse than 13/15 models** (avg-rank diff > CD 2.39); only vs MolCLR
(diff 1.81) is the gap within the critical difference. Tukey "win count" (in winner set per
benchmark, `hsd.ipynb` cell 8): GraphTM **1/28 = 3.6%** (sole tie: `tdcommons/cyp2c9-substrate-carbonmangels`
vs winner minimol); CheMeleon leads with 21/28 = 75%.

### MoleculeACE (30 complete benchmarks, k=14; Friedman chi2 = 307.25, p = 7.3e-58; Nemenyi CD = 2.12)

| rank | model | avg rank | mean RMSE |
|---|---|---|---|
| 1 | CheMeleon | 1.93 | 0.661 |
| 2 | RF_Morgan | 3.23 | 0.689 |
| 3 | minimol | 3.37 | 0.696 |
| 4 | RF | 3.73 | 0.699 |
| 5 | fastprop | 5.73 | 0.730 |
| 6 | RF_Mordred | 6.87 | 0.732 |
| 7= | MoLFormer / MLP_PLR_Pretrained | 7.60 | 0.741/.740 |
| 9 | PCA_MLP_Prefitted | 8.13 | 0.745 |
| 10 | PCA_MLP | 8.73 | 0.749 |
| 11 | Chemprop_Mordred | 9.37 | 0.756 |
| 12 | Chemprop | 11.73 | 0.829 |
| 13 | MolCLR | 13.10 | 0.975 |
| **14** | **GraphTM** | **13.87** | **1.048** |

GraphTM is statistically worse than every model except MolCLR (rank diff 0.77 < CD; Chemprop is
marginal at 2.14). It is last on both cliff (13.33) and noncliff (13.87) subtask ranks.

## Win / tie / loss per benchmark (Tukey HSD on seeds-averaged scores)

**Polaris** — GraphTM vs baseline, over 27 benchmarks:

| vs | W | T | L |
|---|---|---|---|
| CheMeleon | 0 | 0 | 27 |
| RF_Morgan | 2 | 0 | 25 |
| RF | 0 | 0 | 27 |
| minimol | 0 | 0 | 27 |
| MolCLR | 3 | 0 | 24 |
| MoLFormer | 3 | 0 | 24 |
| (tie with winner set on cyp2c9 counted as T: 1 event, vs minimol) |

**MoleculeACE** — GraphTM vs baseline (n-mol weighted cliff+noncliff RMSE), over 30 benchmarks
(0 ties with the winner set):

| vs | W | T | L |
|---|---|---|---|
| CheMeleon | 0 | 0 | 30 |
| RF_Morgan | 0 | 0 | 30 |
| RF | 0 | 0 | 30 |
| minimol | 0 | 0 | 30 |
| fastprop | 0 | 0 | 30 |
| RF_Mordred | 0 | 0 | 30 |
| MoLFormer | 0 | 0 | 30 |
| MLP_PLR_Pretrained | 0 | 0 | 30 |
| PCA_MLP | 0 | 0 | 30 |
| PCA_MLP_Prefitted | 0 | 0 | 30 |
| Chemprop_Mordred | 0 | 0 | 30 |
| Chemprop | 1 | 0 | 29 |
| MolCLR | 3 | 0 | 27 |

GraphTM's only MACE wins are over the two weakest models: MolCLR on 2034_Ki (0.872 vs 0.925),
2835_Ki (0.593 vs 0.630), 4005_Ki (0.907 vs 0.935), and Chemprop on 1 benchmark.

## Cliff vs noncliff consistency (the cliffs.ipynb analysis)

- Nonsignificant cliff-vs-noncliff RMSE difference (Welch t-test), /30: **GraphTM 13 (43.3%)** —
  the highest of all models (CheMeleon 3 = 10%; pool min). GraphTM's error does not
  specialize on cliffs; it is uniformly weak on both strata.
- "Consistent" count (cliff RMSE not significantly > noncliff RMSE, one-sided t, cell 15):
  GraphTM 14/30 (46.7%) — 2nd behind MolCLR (16).

## Per-metric-family average rank, Polaris (1=best)

| metric family | GraphTM | CheMeleon |
|---|---|---|
| pearsonr (6 ADME) | 15.00 | 2.60 |
| mean_squared_error (3 PKis2) | 15.00 | 2.00 |
| mean_absolute_error (4) | 14.25 | 3.50 |
| roc_auc (7) | 14.57 | 6.71 |
| pr_auc (4) | 12.75 | 4.75 |
| spearmanr (4) | 14.75 | 2.75 |

GraphTM's best scaled results are on classification/roc_auc tasks (pgp-broccatelli 0.82, dili
0.79, bbb-martins 0.78); it scores near 0 on continuous regression (pkis2-reg MSE, caco2 MAE).

## Plain-language findings

- **GraphTM ranks last among 15 Polaris models (avg rank 14.41) and last among 14 MoleculeACE
  models (13.87); both Friedman tests are overwhelmingly significant.**
- At alpha=0.05 the Nemenyi CD (2.39 Polaris / 2.12 MACE) separates GraphTM from every model
  except MolCLR — GraphTM is not statistically distinguishable from MolCLR, the previous
  bottom-ranked model, and is significantly behind CheMeleon, RF-Morgan, RF, minimol, fastprop,
  Chemprop and the rest.
- Per benchmark it essentially never wins: Tukey winner-set membership 1/28 (Polaris) and 0/30
  (MoleculeACE). Its 3 significant Polaris wins are all against RF_Morgan/MolCLR-scale baselines
  on single benchmarks; 3 MACE wins vs MolCLR.
- Specific head-to-heads: **vs CheMeleon 0W/0T/27L (Polaris), 0W/0T/30L (MACE); vs RF_Morgan
  2W/0T/25L (Polaris), 0W/0T/30L (MACE).**
- On MoleculeACE the cliff-specificity analysis is GraphTM's one relative strength: it has the
  **most nonsignificant cliff-vs-noncliff gaps (13/30 = 43%)**, i.e. its (poor) performance is
  the most *uniform* across cliff/noncliff strata — it neither exploits nor collapses on cliffs.
- Continuous-regression Polaris tasks (pearsonr/MSE/MAE) are GraphTM's weakest family (avg rank
  ~14.3-15.0); binary classification (pr_auc/roc_auc) is its relative best (~12.8-14.6),
  consistent with bit-vector literal-based Tsetlin-machine features lacking numeric resolution.

## Method notes / patches made this run

- Appended one ranking cell (friedman + Nemenyi avg ranks + `nemenyi_ranks.{csv,eps}`) to each
  notebook; uses complete blocks only (fixes the unequal-length `friedmanchisquare` broadcast
  error caused by GraphTM's 27/28 Polaris coverage; rppb-1 excluded).
- No other notebook cells were patched. All figures regenerated with GraphTM in the pool, same
  filenames/format; paper-era `.eps` files are intentionally overwritten.
