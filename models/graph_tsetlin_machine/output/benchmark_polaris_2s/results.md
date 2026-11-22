# GraphTM (two-stage impl) benchmark summary — polaris

Settings: clauses=2000 T=200 s=2.0 s_norm=1.0 depth=2 epochs=25 features=rich,xtra1,gnode reg_mode=rtm n_thresholds=24 hypervector_size=256 hypervector_bits=2 message_size=256 message_bits=2 max_included_literals=8 ensemble=1

Seeds: [42, 117, 709, 1701, 9001] (repo 5-seed convention from models/rf_fingerprint/evaluate.py; mean ± population std). Control columns: shuffled-label control, constant mean/median-of-train baseline (regression). Baselines parsed from analysis/*_results/RF_Morgan.md, RF_Mordred.md, CheMeleon.md ('-' = benchmark absent from that file; polaris CheMeleon = ChemProp-style D-MPNN published run).

Polaris test labels are hidden: scores go through `benchmark.evaluate()` on the official fixed split, so seed spread reflects TM randomness only.


## classification

| benchmark | n_train | seeds | ROC-AUC | PR-AUC | shuffled ROC | RF-Morgan ROC | RF-Mordred ROC | CheMeleon ROC |
|---|---|---|---|---|---|---|---|---|
| `polaris/pkis2-kit-wt-cls-v2` | 524 | 5 | 0.658 ± 0.048 | 0.352 ± 0.060 | 0.584 | 0.836 ± 0.013 | 0.791 ± 0.010 | 0.841 ± 0.015 |
| `polaris/pkis2-ret-wt-cls-v2` | 534 | 5 | 0.778 ± 0.028 | 0.428 ± 0.033 | 0.542 | 0.937 ± 0.008 | 0.752 ± 0.018 | 0.839 ± 0.017 |
| `tdcommons/ames` | 5821 | 5 | 0.712 ± 0.007 | - | 0.516 | 0.840 ± 0.003 | 0.849 ± 0.004 | 0.847 ± 0.005 |
| `tdcommons/bbb-martins` | 1624 | 5 | 0.863 ± 0.006 | - | 0.585 | 0.867 ± 0.006 | 0.877 ± 0.003 | 0.886 ± 0.013 |
| `tdcommons/bioavailability-ma` | 512 | 5 | 0.652 ± 0.031 | - | 0.518 | 0.642 ± 0.012 | 0.666 ± 0.018 | 0.579 ± 0.019 |
| `tdcommons/cyp2c9-substrate-carbonmangels` | 534 | 5 | - | 0.342 ± 0.009 | - | - | - | - |
| `tdcommons/cyp2d6-substrate-carbonmangels` | 532 | 5 | - | 0.573 ± 0.031 | - | - | - | - |
| `tdcommons/cyp3a4-substrate-carbonmangels` | 535 | 5 | 0.582 ± 0.046 | - | 0.464 | 0.654 ± 0.004 | 0.660 ± 0.010 | 0.609 ± 0.009 |
| `tdcommons/dili` | 379 | 5 | 0.822 ± 0.024 | - | 0.467 | 0.875 ± 0.010 | 0.933 ± 0.006 | 0.901 ± 0.025 |
| `tdcommons/herg` | 523 | 5 | 0.727 ± 0.027 | - | 0.514 | 0.789 ± 0.007 | 0.799 ± 0.012 | 0.867 ± 0.011 |
| `tdcommons/pgp-broccatelli` | 973 | 5 | 0.749 ± 0.011 | - | 0.465 | 0.915 ± 0.006 | 0.893 ± 0.004 | 0.927 ± 0.009 |

## regression

| benchmark | n_train | seeds | MAE | RMSE | Spearman | mean-const MAE | median-const MAE | shuffled MAE | RF-Morgan RMSE | RF-Mordred RMSE | CheMeleon RMSE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `polaris/adme-fang-hclint-1` | 2229 | 5 | 0.510 ± 0.004 | 0.604 ± 0.004 | 0.218 ± 0.032 | 0.528 ± 0.000 | - | 0.526 | - | - | - |
| `polaris/adme-fang-hppb-1` | 126 | 5 | 0.584 ± 0.037 | 0.691 ± 0.048 | 0.538 ± 0.119 | 0.694 ± 0.000 | - | 0.732 | - | - | - |
| `polaris/adme-fang-perm-1` | 1919 | 5 | 0.500 ± 0.014 | 0.617 ± 0.014 | 0.480 ± 0.030 | 0.597 ± 0.000 | - | 0.596 | - | - | - |
| `polaris/adme-fang-rclint-1` | 2218 | 5 | 0.612 ± 0.006 | 0.734 ± 0.007 | 0.219 ± 0.037 | 0.635 ± 0.000 | - | 0.640 | - | - | - |
| `polaris/adme-fang-rppb-1` | 111 | 5 | 0.671 ± 0.039 | 0.891 ± 0.038 | 0.457 ± 0.163 | 0.810 ± 0.000 | - | 0.796 | - | - | - |
| `polaris/adme-fang-solu-1` | 1578 | 5 | 0.511 ± 0.004 | 0.702 ± 0.004 | 0.287 ± 0.017 | 0.539 ± 0.000 | - | 0.535 | - | - | - |
| `polaris/pkis2-egfr-wt-reg-v2` | 496 | 5 | 21.466 ± 0.377 | 27.209 ± 0.528 | 0.234 ± 0.038 | 21.152 ± 0.000 | 857.849 ± 0.000 | 21.987 | - | - | - |
| `polaris/pkis2-kit-wt-reg-v2` | 524 | 5 | 30.331 ± 0.540 | 36.550 ± 0.672 | 0.164 ± 0.034 | 30.196 ± 0.000 | 1527.001 ± 0.000 | 31.963 | - | - | - |
| `polaris/pkis2-ret-wt-reg-v2` | 534 | 5 | 23.965 ± 0.729 | 31.372 ± 0.980 | 0.390 ± 0.073 | 27.014 ± 0.000 | 1634.408 ± 0.000 | 29.404 | - | - | - |
| `tdcommons/caco2-wang` | 728 | 5 | 0.531 ± 0.038 | - | - | 0.565 ± 0.000 | 0.586 ± 0.000 | 0.534 | - | - | - |
| `tdcommons/clearance-hepatocyte-az` | 970 | 5 | - | - | 0.235 ± 0.024 | - | - | - | - | - | - |
| `tdcommons/clearance-microsome-az` | 881 | 5 | - | - | 0.257 ± 0.015 | - | - | - | - | - | - |
| `tdcommons/half-life-obach` | 532 | 5 | - | - | 0.156 ± 0.112 | - | - | - | - | - | - |
| `tdcommons/ld50-zhu` | 5907 | 5 | 0.695 ± 0.017 | - | - | 0.812 ± 0.000 | 0.836 ± 0.000 | 0.817 | - | - | - |
| `tdcommons/lipophilicity-astrazeneca` | 3360 | 5 | 0.935 ± 0.009 | - | - | 0.992 ± 0.000 | 0.964 ± 0.000 | 1.006 | - | - | - |
| `tdcommons/ppbr-az` | 2231 | 5 | 10.867 ± 0.333 | - | - | 11.860 ± 0.000 | 9.921 ± 0.000 | 11.786 | - | - | - |
| `tdcommons/vdss-lombardo` | 904 | 5 | - | - | 0.332 ± 0.130 | - | - | - | - | - | - |

## Skipped / failed runs

- none

Raw per-run JSONs: `output/benchmark_polaris_2s/per_seed/`; ledger `output/ledger/runs.jsonl` (sources evaluate_two-stage:polaris_eval, regfix_baseline:polaris_meanbase, evaluate_two-stage:polaris_shuffled*).
