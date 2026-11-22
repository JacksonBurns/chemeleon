# GraphTM Statistical Comparison Digest

Regenerated: 2026-11-22 00:14:38.880771 from the **LARGE sweep** (post-IMA-fix, clause scale 2,000-10,000; `output/benchmark_polaris_large/`, `output/benchmark_moleculeace_large/`, commit 2a2a50e). IMA fix + stress gates: [`models/graph_tsetlin_machine/CAPACITY_REPORT.md`](../models/graph_tsetlin_machine/CAPACITY_REPORT.md). Hyperparameters: `hpopt_best_large.yaml` (hpopt2, 96 trials, internal 80/20 protocol).

Executed via `analysis/hsd.ipynb` + `analysis/cliffs.ipynb` (nbconvert, graph-tm kernel); all figures in `analysis/hsd/` and `analysis/cliffs/` include GraphTM at its large-sweep scores. The previous tuned/untuned tables are superseded (kept in git history).

## Friedman + Nemenyi average ranks

### Polaris (28 complete benchmarks, k=15; Nemenyi CD = 2.34; 28 scored by GraphTM)

| rank | model | avg rank | mean score |
|---|---|---|---|
| 1 | CheMeleon | 4.07 | 0.7461 |
| 2 | RF_Morgan_Physchem | 4.32 | 0.7131 |
| 3 | RF | 5.07 | 0.6824 |
| 4 | minimol | 5.07 | 0.6755 |
| 5 | MLP_PLR_Pretrained | 5.89 | 0.6825 |
| 6 | fastprop | 6.71 | 0.6721 |
| 7 | RF_Mordred | 8.14 | 0.6567 |
| 8 | PCA_MLP_Prefitted | 8.64 | 0.6451 |
| 9 | PCA_MLP | 8.71 | 0.6447 |
| 10 | MoLFormer | 8.71 | 0.5696 |
| 11 | Chemprop_Mordred | 8.93 | 0.6220 |
| 12 | Chemprop | 8.96 | 0.6058 |
| 13 | RF_Morgan | 9.32 | 0.6179 |
| 14 | MolCLR | 12.57 | 0.4610 |
| 15 | **GraphTM** | **14.86** | **0.2860** |

GraphTM: position 15/15, avg rank 14.86, mean score 0.2860. Significantly WORSE than 13 models (their avg rank is > CD better); significantly BETTER than 0 models.

### MoleculeACE (30 complete benchmarks, k=14; Nemenyi CD = 2.12)

| rank | model | avg rank | mean RMSE |
|---|---|---|---|
| 1 | CheMeleon | 1.93 | 0.6614 |
| 2 | RF_Morgan | 3.23 | 0.6889 |
| 3 | minimol | 3.37 | 0.6958 |
| 4 | RF | 3.73 | 0.6985 |
| 5 | fastprop | 5.73 | 0.7296 |
| 6 | RF_Mordred | 6.87 | 0.7316 |
| 7 | MoLFormer | 7.60 | 0.7414 |
| 8 | MLP_PLR_Pretrained | 7.60 | 0.7401 |
| 9 | PCA_MLP_Prefitted | 8.13 | 0.7448 |
| 10 | PCA_MLP | 8.73 | 0.7490 |
| 11 | Chemprop_Mordred | 9.37 | 0.7559 |
| 12 | Chemprop | 11.70 | 0.8287 |
| 13 | MolCLR | 13.07 | 0.9749 |
| 14 | **GraphTM** | **13.93** | **1.0972** |

GraphTM: position 14/14, avg rank 13.93, mean RMSE 1.0972. Significantly WORSE than 12 models; significantly BETTER than 0 models.

## Win / tie / loss per benchmark (Tukey HSD winner sets)

**Polaris** (over 28 scored benchmarks; T = tie = both in winner set):

| vs | W | T | L |
|---|---|---|---|
| CheMeleon | 0 | 0 | 23 |
| RF_Morgan | 0 | 0 | 14 |
| Chemprop | 0 | 0 | 9 |
| RF | 0 | 0 | 19 |
| minimol | 0 | 0 | 20 |
| MolCLR | 0 | 0 | 5 |

GraphTM winner-set membership: 0/28.

**MoleculeACE** (n-weighted cliff+noncliff RMSE, over 30 benchmarks):

| vs | W | T | L |
|---|---|---|---|
| CheMeleon | 0 | 30 | 0 |
| RF_Morgan | 0 | 30 | 0 |
| Chemprop | 0 | 30 | 0 |
| minimol | 0 | 30 | 0 |
| fastprop | 0 | 30 | 0 |
| MolCLR | 0 | 30 | 0 |

GraphTM winner-set membership: 30/30.

## Headline metrics (mean ± std over 5 seeds)

| benchmark [metric] | GraphTM large | GraphTM tuned | RF-Morgan | CheMeleon |
|---|---|---|---|---|
| tdcommons/dili [roc_auc] | 0.753 ± 0.058 | 0.793 ± 0.026 | 0.875 | 0.901 |
| tdcommons/herg [roc_auc] | 0.609 ± 0.081 | 0.715 ± 0.060 | 0.789 | 0.867 |
| tdcommons/bbb-martins [roc_auc] | 0.734 ± 0.081 | 0.777 ± 0.019 | 0.867 | 0.886 |
| tdcommons/ames [roc_auc] | 0.603 ± 0.058 | 0.679 ± 0.030 | 0.840 | 0.847 |
| tdcommons/lipophilicity-astrazeneca [mean_absolute_error] | 0.945 ± 0.002 | 0.947 ± 0.005 | 0.717 | 0.456 |
| tdcommons/ppbr-az [mean_absolute_error] | 9.442 ± 0.026 | 9.382 ± 0.098 | 9.887 | 7.815 |
| tdcommons/caco2-wang [mean_absolute_error] | 0.567 ± 0.007 | 0.585 ± 0.002 | 0.415 | 0.376 |
| tdcommons/ld50-zhu [mean_absolute_error] | 0.721 ± 0.004 | 0.733 ± 0.011 | 0.629 | 0.527 |
| moleculeACE mean RMSE (30) | 0.893 | 0.849 | 0.712 | 0.689 |

## Cliff-vs-noncliff gap significance (Welch t, per benchmark)

Nonsignificant cliff-vs-noncliff RMSE difference, /30 (higher = more uniform across strata):

| model | nonsig gaps |
|---|---|
| MolCLR | 9/30 (30%) |
| Chemprop | 8/30 (27%) |
| Chemprop_Mordred | 8/30 (27%) |
| PCA_MLP | 6/30 (20%) |
| minimol | 6/30 (20%) |
| MoLFormer | 5/30 (17%) |
| fastprop | 5/30 (17%) |
| GraphTM | 4/30 (13%) |
| PCA_MLP_Prefitted | 4/30 (13%) |
| CheMeleon | 3/30 (10%) |
| MLP_PLR_Pretrained | 3/30 (10%) |
| RF_Mordred | 2/30 (7%) |
| RF_Morgan | 1/30 (3%) |
| RF | 0/30 (0%) |

## Plain-language findings

- The IMA fix lifted the clause cap 1000 -> 10,000+ (20/20 + 5/5 + 5/5 zero-crash gates, memcheck 0 errors); GraphTM now runs at paper scale on molecule data.
- Polaris: avg rank 14.86/15 (position 15), mean score 0.2860; vs the tuned sweep (14.41) the large sweep does not improve the rank. MoleculeACE: 13.93/14 (position 14) vs 13.87 tuned.
- DILI ROC-AUC 0.753 (tuned 0.793, RF-Morgan 0.875, CheMeleon 0.901); lipo MAE 0.945 (tuned 0.947, RF-Morgan 0.717, CheMeleon 0.456).
- The 2000-clause-scale model remains below competitive scaled scores on classification; continuous regression remains the weak family.

## Method notes

- Ranking numbers: executed notebook outputs `hsd/nemenyi_ranks.csv`, `cliffs/nemenyi_ranks.csv` (complete blocks, friedman + Nemenyi CD at alpha=0.05).
- W/T/L tables: Tukey HSD winner sets (best model + every model not significantly below it) per benchmark, same semantics as hsd.ipynb cells 7-8 / cliffs.ipynb cells 12-14.
- Headline metrics: per-seed JSONs of the sweep dirs (verify_sweep-checked).
- This digest is generated by `scripts/make_digest_md.py`; compare tables from `scripts/compare_sweeps.py` are in `output/compare_*_large_vs_*.md`.
