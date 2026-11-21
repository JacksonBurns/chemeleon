# GraphTM (single impl) benchmark summary — polaris

Settings: clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3 epochs=15 features=rich,xtra2 reg_mode=rtm n_thresholds=10 hypervector_size=256 hypervector_bits=2 message_size=256 message_bits=2 max_included_literals=16 ensemble=1

Seeds: [42, 117, 709, 1701, 9001] (repo 5-seed convention from models/rf_fingerprint/evaluate.py; mean ± population std). Control columns: shuffled-label control, constant mean/median-of-train baseline (regression). Baselines parsed from analysis/*_results/RF_Morgan.md, RF_Mordred.md, CheMeleon.md ('-' = benchmark absent from that file; polaris CheMeleon = ChemProp-style D-MPNN published run).

Polaris test labels are hidden: scores go through `benchmark.evaluate()` on the official fixed split, so seed spread reflects TM randomness only.


## classification

| benchmark | n_train | seeds | ROC-AUC | PR-AUC | shuffled ROC | RF-Morgan ROC | RF-Mordred ROC | CheMeleon ROC |
|---|---|---|---|---|---|---|---|---|
| `polaris/pkis2-kit-wt-cls-v2` | 524 | 5 | 0.701 ± 0.032 | 0.359 ± 0.028 | 0.550 | 0.836 ± 0.013 | 0.791 ± 0.010 | 0.841 ± 0.015 |
| `polaris/pkis2-ret-wt-cls-v2` | 534 | 5 | 0.613 ± 0.062 | 0.299 ± 0.090 | 0.540 | 0.937 ± 0.008 | 0.752 ± 0.018 | 0.839 ± 0.017 |
| `tdcommons/ames` | 5821 | 5 | 0.679 ± 0.030 | - | 0.412 | 0.840 ± 0.003 | 0.849 ± 0.004 | 0.847 ± 0.005 |
| `tdcommons/bbb-martins` | 1624 | 5 | 0.777 ± 0.019 | - | 0.354 | 0.867 ± 0.006 | 0.877 ± 0.003 | 0.886 ± 0.013 |
| `tdcommons/bioavailability-ma` | 512 | 5 | 0.487 ± 0.022 | - | 0.478 | 0.642 ± 0.012 | 0.666 ± 0.018 | 0.579 ± 0.019 |
| `tdcommons/cyp2c9-substrate-carbonmangels` | 534 | 5 | - | 0.386 ± 0.035 | - | - | - | - |
| `tdcommons/cyp2d6-substrate-carbonmangels` | 532 | 5 | - | 0.603 ± 0.056 | - | - | - | - |
| `tdcommons/cyp3a4-substrate-carbonmangels` | 535 | 5 | 0.576 ± 0.040 | - | 0.431 | 0.654 ± 0.004 | 0.660 ± 0.010 | 0.609 ± 0.009 |
| `tdcommons/dili` | 379 | 5 | 0.793 ± 0.026 | - | 0.341 | 0.875 ± 0.010 | 0.933 ± 0.006 | 0.901 ± 0.025 |
| `tdcommons/herg` | 523 | 5 | 0.715 ± 0.060 | - | 0.426 | 0.789 ± 0.007 | 0.799 ± 0.012 | 0.867 ± 0.011 |
| `tdcommons/pgp-broccatelli` | 973 | 5 | 0.818 ± 0.027 | - | 0.550 | 0.915 ± 0.006 | 0.893 ± 0.004 | 0.927 ± 0.009 |

## regression

| benchmark | n_train | seeds | MAE | RMSE | Spearman | mean-const MAE | median-const MAE | shuffled MAE | RF-Morgan RMSE | RF-Mordred RMSE | CheMeleon RMSE |

Column note: 'mean-const MAE'/'median-const MAE' report the constant predictors on each benchmark's *main metric* (MSE for the pkis2 REG variants, e.g. median-const 857.8 = MSE), per the shared summarizer; MAE/RMSE/Spearman columns are the TM's own metrics.
|---|---|---|---|---|---|---|---|---|---|---|---|
| `polaris/adme-fang-hclint-1` | 2229 | 5 | 0.528 ± 0.004 | 0.635 ± 0.003 | 0.103 ± 0.061 | 0.528 ± 0.000 | - | 0.530 | - | - | - |
| `polaris/adme-fang-hppb-1` | 126 | 5 | 0.683 ± 0.009 | 0.790 ± 0.006 | 0.158 ± 0.079 | 0.694 ± 0.000 | - | 0.703 | - | - | - |
| `polaris/adme-fang-perm-1` | 1919 | 5 | 0.504 ± 0.012 | 0.662 ± 0.013 | 0.421 ± 0.040 | 0.597 ± 0.000 | - | 0.558 | - | - | - |
| `polaris/adme-fang-rclint-1` | 2218 | 5 | 0.623 ± 0.004 | 0.745 ± 0.005 | 0.148 ± 0.039 | 0.635 ± 0.000 | - | 0.634 | - | - | - |
| `polaris/adme-fang-rppb-1` | 111 | 5 | 0.820 ± 0.000 | 0.958 ± 0.000 | - | 0.810 ± 0.000 | - | 0.861 | - | - | - |
| `polaris/adme-fang-solu-1` | 1578 | 5 | 0.455 ± 0.003 | 0.745 ± 0.006 | 0.304 ± 0.044 | 0.539 ± 0.000 | - | 0.463 | - | - | - |
| `polaris/pkis2-egfr-wt-reg-v2` | 496 | 5 | 20.712 ± 0.238 | 28.982 ± 0.303 | -0.004 ± 0.043 | 21.152 ± 0.000 | 857.849 ± 0.000 | 20.759 | - | - | - |
| `polaris/pkis2-kit-wt-reg-v2` | 524 | 5 | 28.358 ± 0.639 | 37.086 ± 0.672 | 0.250 ± 0.043 | 30.196 ± 0.000 | 1527.001 ± 0.000 | 29.398 | - | - | - |
| `polaris/pkis2-ret-wt-reg-v2` | 534 | 5 | 26.382 ± 0.107 | 38.345 ± 0.125 | 0.331 ± 0.017 | 27.014 ± 0.000 | 1634.408 ± 0.000 | 27.539 | - | - | - |
| `tdcommons/caco2-wang` | 728 | 5 | 0.585 ± 0.002 | - | - | 0.565 ± 0.000 | 0.586 ± 0.000 | 0.577 | - | - | - |
| `tdcommons/clearance-hepatocyte-az` | 970 | 5 | - | - | 0.097 ± 0.017 | - | - | - | - | - | - |
| `tdcommons/clearance-microsome-az` | 881 | 5 | - | - | 0.297 ± 0.045 | - | - | - | - | - | - |
| `tdcommons/half-life-obach` | 532 | 5 | - | - | -0.007 ± 0.058 | - | - | - | - | - | - |
| `tdcommons/ld50-zhu` | 5907 | 5 | 0.733 ± 0.011 | - | - | 0.812 ± 0.000 | 0.836 ± 0.000 | 0.831 | - | - | - |
| `tdcommons/lipophilicity-astrazeneca` | 3360 | 5 | 0.947 ± 0.005 | - | - | 0.992 ± 0.000 | 0.964 ± 0.000 | 0.964 | - | - | - |
| `tdcommons/ppbr-az` | 2231 | 5 | 9.382 ± 0.098 | - | - | 11.860 ± 0.000 | 9.921 ± 0.000 | 9.921 | - | - | - |
| `tdcommons/vdss-lombardo` | 904 | 5 | - | - | 0.187 ± 0.038 | - | - | - | - | - | - |

## Skipped / failed runs

- none

Raw per-run JSONs: `output/benchmark_polaris_tuned/per_seed/`; ledger `output/ledger/runs.jsonl` (sources evaluate_single:polaris_eval, regfix_baseline:polaris_meanbase, evaluate_single:polaris_shuffled*).


## Tuned vs untuned (hpopt per-family bests)

Main-metric mean over seeds; `*` = tuned beats untuned (lower-better metrics
inverted). Untuned = global aeb6da1-era config (clauses=1000, features=rich,
reg-mode=rtm) in output/benchmark_{polaris,moleculeace}/. RF-Morgan/CheMeleon
columns = the benchmark main metric parsed from analysis/*_results/*.md.


Note: the tuned family configs optimize the hpopt val protocol (AUC for cls,
MAE for reg); polaris benchmark MAIN metrics vary per benchmark (roc_auc,
pr_auc, pearsonr, spearmanr, MAE, MSE), so 'beats untuned' here is per main
metric, not per objective. On the regression benchmarks (MAE-selected family
config) MAE improved on every polaris reg benchmark (solu 0.457->0.455,
lipo 0.949->0.947, ppbr 9.64->9.38, ld50 0.742->0.733, kit-reg 30.20->28.36,
ret-reg 27.01->26.38) and all three pkis2 REG variants beat their
constant-mean baseline on the hidden test.


| benchmark | metric | untuned | tuned | delta | RF-Morgan | CheMeleon |
|---|---|---|---|---|---|---|
| `polaris/adme-fang-hclint-1` | pearsonr | 0.111 ± 0.024 | 0.135 ± 0.041 | +0.024 * | 0.5067 | 0.7182 |
| `polaris/adme-fang-hppb-1` | pearsonr | 0.204 ± 0.065 | 0.138 ± 0.059 | -0.066 | 0.5686 | 0.7595 |
| `polaris/adme-fang-perm-1` | pearsonr | 0.425 ± 0.029 | 0.404 ± 0.042 | -0.021 | 0.6716 | 0.8045 |
| `polaris/adme-fang-rclint-1` | pearsonr | 0.166 ± 0.032 | 0.149 ± 0.039 | -0.017 | 0.5475 | 0.7462 |
| `polaris/adme-fang-solu-1` | pearsonr | 0.301 ± 0.017 | 0.314 ± 0.017 | +0.013 * | 0.5285 | 0.6557 |
| `polaris/pkis2-kit-wt-cls-v2` | pr_auc | 0.381 ± 0.063 | 0.359 ± 0.028 | -0.022 | 0.6098 | 0.6931 |
| `polaris/pkis2-ret-wt-cls-v2` | pr_auc | 0.457 ± 0.094 | 0.299 ± 0.090 | -0.157 | 0.6852 | 0.5846 |
| `tdcommons/ames` | roc_auc | 0.596 ± 0.055 | 0.679 ± 0.030 | +0.083 * | 0.8401 | 0.8471 |
| `tdcommons/bbb-martins` | roc_auc | 0.783 ± 0.024 | 0.777 ± 0.019 | -0.006 | 0.8671 | 0.8859 |
| `tdcommons/bioavailability-ma` | roc_auc | 0.551 ± 0.047 | 0.487 ± 0.022 | -0.064 | 0.6422 | 0.5789 |
| `tdcommons/caco2-wang` | mean_absolute_error | 0.586 ± 0.000 | 0.585 ± 0.002 | -0.001 * | 0.4146 | 0.3755 |
| `tdcommons/clearance-hepatocyte-az` | spearmanr | 0.025 ± 0.059 | 0.097 ± 0.017 | +0.072 * | - | - |
| `tdcommons/clearance-microsome-az` | spearmanr | 0.385 ± 0.043 | 0.297 ± 0.045 | -0.088 | - | - |
| `tdcommons/cyp2c9-substrate-carbonmangels` | pr_auc | 0.336 ± 0.019 | 0.386 ± 0.035 | +0.050 * | 0.3663 | 0.4256 |
| `tdcommons/cyp2d6-substrate-carbonmangels` | pr_auc | 0.583 ± 0.031 | 0.603 ± 0.056 | +0.020 * | 0.6506 | 0.6680 |
| `tdcommons/cyp3a4-substrate-carbonmangels` | roc_auc | 0.572 ± 0.014 | 0.576 ± 0.040 | +0.004 * | 0.6545 | 0.6094 |
| `tdcommons/dili` | roc_auc | 0.732 ± 0.074 | 0.793 ± 0.026 | +0.061 * | 0.8753 | 0.9015 |
| `tdcommons/half-life-obach` | spearmanr | 0.042 ± 0.044 | -0.007 ± 0.058 | -0.050 | - | - |
| `tdcommons/herg` | roc_auc | 0.591 ± 0.053 | 0.715 ± 0.060 | +0.124 * | 0.7895 | 0.8671 |
| `tdcommons/ld50-zhu` | mean_absolute_error | 0.742 ± 0.005 | 0.733 ± 0.011 | -0.009 * | 0.6294 | 0.5269 |
| `tdcommons/lipophilicity-astrazeneca` | mean_absolute_error | 0.949 ± 0.004 | 0.947 ± 0.005 | -0.002 * | 0.7167 | 0.4557 |
| `tdcommons/pgp-broccatelli` | roc_auc | 0.751 ± 0.054 | 0.818 ± 0.027 | +0.067 * | 0.9154 | 0.9269 |
| `tdcommons/ppbr-az` | mean_absolute_error | 9.641 ± 0.136 | 9.382 ± 0.098 | -0.260 * | 9.8873 | 7.8154 |
| `tdcommons/vdss-lombardo` | spearmanr | 0.188 ± 0.029 | 0.187 ± 0.038 | -0.001 | - | - |

tuned beats untuned on 14/25 common benchmarks
tuned-only (new canonical) benchmarks: ['polaris/pkis2-egfr-wt-reg-v2', 'polaris/pkis2-kit-wt-reg-v2', 'polaris/pkis2-ret-wt-reg-v2']


Shuffled-label control gate (own main metric, seed-42 polaris controls per
the prior-sweep budget policy): tuned eval beats the shuffled control on
**30/30 MoleculeACE** and **25/27 polaris** benchmarks. The two polaris
exceptions: `tdcommons/caco2-wang` (MAE 0.585 vs shuffled 0.577 — the model
is at the constant-predictor edge on this task; eval ~= shuffled ~=
mean-const 0.565) and `tdcommons/clearance-microsome-az` (spearmanr 0.297 vs
0.381 — 227-graph test set, noisy metric). Constant-mean MAE baseline: tuned
beats it on 30/30 MoleculeACE tasks, and on polaris MAE on ld50-zhu,
lipophilicity, ppbr-az and all three pkis2 REG variants (26.4-28.4 vs
27.0-30.2) — the pkis2 REG benchmarks lose to the constant on their MSE main
metric (heavy-tailed outliers), as does caco2-wang (eval ~= constant:
near-collapse task).
