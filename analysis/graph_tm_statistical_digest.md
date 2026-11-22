# GraphTM Statistical Comparison Digest — TWO-STAGE model

Regenerated: 2026-11-22 15:06:55.567715 from the **two-stage sweep** (`output/benchmark_polaris_2s/`, `output/benchmark_moleculeace_2s/`, commit b2b0112). Frozen per-family configs: `models/graph_tsetlin_machine/twostage_sweep_config.yaml` (stage 1 = CUDA GraphTM 2,000 clauses depth 2, frozen; stage 2 = logistic (cls) / ridge (reg) on the full clause-firing vector, full-binary encoding; validated on the 8 dev proxies at seeds 42+117, grid in `output/twostage/`). **NOTE: `analysis/{polaris,moleculeace}_results/GraphTM.md` now represents the TWO-STAGE model; the single-stage LARGE-sweep history is preserved in git (commits 926534d..2a2a50e era, `output/benchmark_*_large/` remains on disk).**

Executed via `analysis/hsd.ipynb` + `analysis/cliffs.ipynb` (nbconvert, graph-tm kernel); all figures in `analysis/hsd/` and `analysis/cliffs/` include GraphTM at its **two-stage** scores.

## Friedman + Nemenyi average ranks (two-stage GraphTM)

### Polaris (28 complete benchmarks, k=15; Nemenyi CD = 2.34; 28 scored by GraphTM)

| rank | model | avg rank | mean score |
|---|---|---|---|
| 1 | CheMeleon | 4.11 | 0.7437 |
| 2 | RF_Morgan_Physchem | 4.32 | 0.7094 |
| 3 | RF | 5.07 | 0.6784 |
| 4 | minimol | 5.21 | 0.6737 |
| 5 | MLP_PLR_Pretrained | 5.89 | 0.6750 |
| 6 | fastprop | 6.75 | 0.6657 |
| 7 | RF_Mordred | 8.18 | 0.6486 |
| 8 | PCA_MLP_Prefitted | 8.71 | 0.6384 |
| 9 | PCA_MLP | 8.75 | 0.6389 |
| 10 | MoLFormer | 8.79 | 0.5553 |
| 11 | Chemprop_Mordred | 9.00 | 0.6125 |
| 12 | Chemprop | 9.18 | 0.5928 |
| 13 | RF_Morgan | 9.36 | 0.6156 |
| 14 | MolCLR | 12.93 | 0.4439 |
| 15 | **GraphTM** | **13.75** | **0.3799** |

GraphTM (two-stage): position 15/15, avg rank 13.75, mean score 0.3799 — vs single-stage 14.86 (pos 15/15, mean score 0.2860): IMPROVED. Significantly WORSE than 13 models; significantly BETTER than 0.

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
| 12 | Chemprop | 11.80 | 0.8287 |
| 13 | **GraphTM** | **13.07** | **0.9288** |
| 14 | MolCLR | 13.83 | 0.9749 |

GraphTM (two-stage): position 13/14, avg rank 13.07, mean (n-weighted cliff+noncliff) RMSE 0.9288 — vs single-stage 13.93 (pos 14/14, 1.0972): IMPROVED. Significantly WORSE than 11 models; significantly BETTER than 0.

## Win / tie / loss per benchmark (Tukey HSD winner sets)

**Polaris** (over 28 scored benchmarks; T = tie = both in winner set):

| vs | W | T | L |
|---|---|---|---|
| CheMeleon | 1 | 1 | 20 |
| RF_Morgan | 0 | 2 | 10 |
| Chemprop | 2 | 0 | 8 |
| RF | 0 | 2 | 17 |
| minimol | 1 | 1 | 18 |
| MolCLR | 2 | 0 | 5 |

GraphTM winner-set membership: 2/28.

**MoleculeACE** (n-weighted cliff+noncliff RMSE, over 30 benchmarks):

| vs | W | T | L |
|---|---|---|---|
| CheMeleon | 0 | 0 | 30 |
| RF_Morgan | 0 | 0 | 19 |
| Chemprop | 0 | 0 | 0 |
| minimol | 0 | 0 | 19 |
| fastprop | 0 | 0 | 8 |
| MolCLR | 0 | 0 | 0 |

GraphTM winner-set membership: 0/30.

## Head-to-head: two-stage vs single-stage (main metric, mean ± std over 5 seeds)

| benchmark [metric] | single-stage large | two-stage | delta | RF-Morgan | CheMeleon |
|---|---|---|---|---|---|
| tdcommons/dili [roc_auc] | 0.753 ± 0.058 | 0.822 ± 0.024 | +0.069 **WIN** | 0.875 | 0.901 |
| tdcommons/herg [roc_auc] | 0.609 ± 0.081 | 0.727 ± 0.027 | +0.118 **WIN** | 0.789 | 0.867 |
| tdcommons/bbb-martins [roc_auc] | 0.734 ± 0.081 | 0.863 ± 0.006 | +0.128 **WIN** | 0.867 | 0.886 |
| tdcommons/ames [roc_auc] | 0.603 ± 0.058 | 0.712 ± 0.007 | +0.109 **WIN** | 0.840 | 0.847 |
| polaris/pkis2-ret-wt-cls-v2 [pr_auc] | 0.340 ± 0.024 | 0.428 ± 0.033 | +0.087 **WIN** | 0.685 | 0.585 |
| tdcommons/lipophilicity-astrazeneca [mean_absolute_error] | 0.945 ± 0.002 | 0.935 ± 0.009 | -0.010 **WIN** | 0.717 | 0.456 |
| polaris/adme-fang-solu-1 [pearsonr] | 0.337 ± 0.008 | 0.319 ± 0.015 | -0.018 | 0.529 | 0.656 |
| tdcommons/ppbr-az [mean_absolute_error] | 9.442 ± 0.026 | 10.867 ± 0.333 | +1.424 | 9.887 | 7.815 |
| CHEMBL1862_Ki [mae] | 0.910 ± 0.005 | 0.834 ± 0.014 | -0.076 **WIN** | - | - |
| CHEMBL234_Ki [mae] | 0.856 ± 0.008 | 0.691 ± 0.013 | -0.164 **WIN** | - | - |
| CHEMBL4005_Ki [mae] | 0.767 ± 0.010 | 0.618 ± 0.017 | -0.148 **WIN** | - | - |
| CHEMBL2835_Ki [mae] | 0.393 ± 0.009 | 0.335 ± 0.029 | -0.059 **WIN** | - | - |
| moleculeACE suite mean MAE (30) | 0.893 | 0.717 | -0.176 | - | - |
| polaris/adme-fang-solu-1 [mae, supplementary] | 0.453 ± 0.001 | 0.511 ± 0.004 | +0.057 | - | - |

Two-stage beats single-stage (main metric, |delta| >= 0.5%): **polaris 25 W / 0 T / 3 L**, **moleculeace 30 W / 0 T / 0 L**, total **55/58**.
Shuffled-stage2 control (seed 42): two-stage eval beats the stage-2-shuffled control on polaris 28/28, moleculeace 30/30.

## Cliff-vs-noncliff gap significance (Welch t, per benchmark)

Nonsignificant cliff-vs-noncliff RMSE difference, /30 (higher = more uniform across strata):

| model | nonsig gaps |
|---|---|
| GraphTM | 13/30 (43%) |
| MolCLR | 9/30 (30%) |
| Chemprop | 8/30 (27%) |
| Chemprop_Mordred | 8/30 (27%) |
| PCA_MLP | 6/30 (20%) |
| minimol | 6/30 (20%) |
| MoLFormer | 5/30 (17%) |
| fastprop | 5/30 (17%) |
| PCA_MLP_Prefitted | 4/30 (13%) |
| CheMeleon | 3/30 (10%) |
| MLP_PLR_Pretrained | 3/30 (10%) |
| RF_Mordred | 2/30 (7%) |
| RF_Morgan | 1/30 (3%) |
| RF | 0/30 (0%) |

## Plain-language findings

- The two-stage model (frozen clause-firing representation + linear readout) improves the leaderboard placement: polaris avg rank 13.75 (was 14.86), MoleculeACE 13.07 (was 13.93).
- Per-benchmark it wins 55 of 58 head-to-heads; the linear readout recovers the signal the single-stage clause vote lost (biggest movers below in the compare tables).
- DILI ROC-AUC 0.822 (single-stage 0.753); lipo MAE 0.935 (single-stage 0.945); CHEMBL1862 MAE 0.834 (single-stage 0.910).
- GraphTM reaches the Tukey winner set on 2/28 polaris and 0/30 MoleculeACE benchmarks (single-stage: 0/28 and 0/30) — the gap to CheMeleon/RF-Morgan on the rest remains benchmark-scale, not head-scale; the shuffled-stage2 control confirms the stage-2 counts read real label structure.

## Method notes

- Ranking numbers: executed notebook outputs `hsd/nemenyi_ranks.csv`, `cliffs/nemenyi_ranks.csv` (complete blocks, friedman + Nemenyi CD at alpha=0.05), re-run against the **two-stage** GraphTM.md files.
- Single-stage reference columns: `output/benchmark_{polaris,moleculeace}_large/` (hpopt2 family bests, 2026-11-21).
- Head-to-head tables: `scripts/compare_2s_vs_single.py` -> `output/compare_2s_vs_single_{polaris,moleculeace}.md`.
- Headline metrics: per-seed JSONs of the sweep dirs (verify_sweep-checked).
- This digest is generated by `scripts/make_digest_2s_md.py`.
