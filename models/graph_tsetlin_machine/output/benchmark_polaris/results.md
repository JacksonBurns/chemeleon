# GraphTM (single impl) benchmark summary — polaris

Settings: clauses=1000 T=1000 s=1.0 s_norm=1.0 depth=2 epochs=25 features=rich reg_mode=rtm n_thresholds=16 hypervector_size=128 hypervector_bits=2 message_size=256 message_bits=2 max_included_literals=8 ensemble=1

Seeds: [42, 117, 709, 1701, 9001] (repo 5-seed convention from models/rf_fingerprint/evaluate.py; mean ± population std). Control columns: shuffled-label control, constant mean/median-of-train baseline (regression). Baselines parsed from analysis/*_results/RF_Morgan.md, RF_Mordred.md, CheMeleon.md ('-' = benchmark absent from that file; polaris CheMeleon = ChemProp-style D-MPNN published run).

Polaris test labels are hidden: scores go through `benchmark.evaluate()` on the official fixed split, so seed spread reflects TM randomness only.


## classification

| benchmark | n_train | seeds | ROC-AUC | PR-AUC | shuffled ROC | RF-Morgan ROC | RF-Mordred ROC | CheMeleon ROC |
|---|---|---|---|---|---|---|---|---|
| `polaris/pkis2-kit-wt-cls-v2` | 524 | 5 | 0.716 ± 0.043 | 0.381 ± 0.063 | 0.497 | 0.836 ± 0.013 | 0.791 ± 0.010 | 0.841 ± 0.015 |
| `polaris/pkis2-ret-wt-cls-v2` | 534 | 5 | 0.818 ± 0.039 | 0.457 ± 0.094 | 0.657 | 0.937 ± 0.008 | 0.752 ± 0.018 | 0.839 ± 0.017 |
| `tdcommons/ames` | 5821 | 5 | 0.596 ± 0.055 | - | 0.476 | 0.840 ± 0.003 | 0.849 ± 0.004 | 0.847 ± 0.005 |
| `tdcommons/bbb-martins` | 1624 | 5 | 0.783 ± 0.024 | - | 0.505 | 0.867 ± 0.006 | 0.877 ± 0.003 | 0.886 ± 0.013 |
| `tdcommons/bioavailability-ma` | 512 | 5 | 0.551 ± 0.047 | - | 0.490 | 0.642 ± 0.012 | 0.666 ± 0.018 | 0.579 ± 0.019 |
| `tdcommons/cyp2c9-substrate-carbonmangels` | 534 | 5 | - | 0.336 ± 0.019 | - | - | - | - |
| `tdcommons/cyp2d6-substrate-carbonmangels` | 532 | 5 | - | 0.583 ± 0.031 | - | - | - | - |
| `tdcommons/cyp3a4-substrate-carbonmangels` | 535 | 5 | 0.572 ± 0.014 | - | 0.461 | 0.654 ± 0.004 | 0.660 ± 0.010 | 0.609 ± 0.009 |
| `tdcommons/dili` | 379 | 5 | 0.732 ± 0.074 | - | 0.543 | 0.875 ± 0.010 | 0.933 ± 0.006 | 0.901 ± 0.025 |
| `tdcommons/herg` | 523 | 5 | 0.591 ± 0.053 | - | 0.500 | 0.789 ± 0.007 | 0.799 ± 0.012 | 0.867 ± 0.011 |
| `tdcommons/pgp-broccatelli` | 973 | 5 | 0.751 ± 0.054 | - | 0.522 | 0.915 ± 0.006 | 0.893 ± 0.004 | 0.927 ± 0.009 |

## regression

| benchmark | n_train | seeds | MAE | RMSE | Spearman | mean-const MAE | median-const MAE | shuffled MAE | RF-Morgan RMSE | RF-Mordred RMSE | CheMeleon RMSE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `polaris/adme-fang-hclint-1` | 2229 | 5 | 0.528 ± 0.002 | 0.634 ± 0.003 | 0.104 ± 0.021 | 0.528 ± 0.000 | - | 0.529 | - | - | - |
| `polaris/adme-fang-hppb-1` | 126 | 5 | 0.678 ± 0.010 | 0.781 ± 0.016 | 0.217 ± 0.107 | 0.694 ± 0.000 | - | 0.690 | - | - | - |
| `polaris/adme-fang-perm-1` | 1919 | 5 | 0.501 ± 0.009 | 0.657 ± 0.010 | 0.433 ± 0.025 | 0.597 ± 0.000 | - | 0.549 | - | - | - |
| `polaris/adme-fang-rclint-1` | 2218 | 5 | 0.621 ± 0.006 | 0.743 ± 0.005 | 0.163 ± 0.036 | 0.635 ± 0.000 | - | 0.635 | - | - | - |
| `polaris/adme-fang-rppb-1` | 111 | 5 | 0.820 ± 0.000 | 0.958 ± 0.000 | -0.190 | 0.810 ± 0.000 | - | 0.869 | - | - | - |
| `polaris/adme-fang-solu-1` | 1578 | 5 | 0.457 ± 0.002 | 0.749 ± 0.006 | 0.317 ± 0.022 | 0.539 ± 0.000 | - | 0.465 | - | - | - |
| `tdcommons/caco2-wang` | 728 | 5 | 0.586 ± 0.000 | - | - | 0.565 ± 0.000 | 0.586 ± 0.000 | 0.586 | - | - | - |
| `tdcommons/clearance-hepatocyte-az` | 970 | 5 | - | - | 0.025 ± 0.059 | - | - | - | - | - | - |
| `tdcommons/clearance-microsome-az` | 881 | 5 | - | - | 0.385 ± 0.043 | - | - | - | - | - | - |
| `tdcommons/half-life-obach` | 532 | 5 | - | - | 0.042 ± 0.044 | - | - | - | - | - | - |
| `tdcommons/ld50-zhu` | 5907 | 5 | 0.742 ± 0.005 | - | - | 0.812 ± 0.000 | 0.836 ± 0.000 | 0.830 | - | - | - |
| `tdcommons/lipophilicity-astrazeneca` | 3360 | 5 | 0.949 ± 0.004 | - | - | 0.992 ± 0.000 | 0.964 ± 0.000 | 0.964 | - | - | - |
| `tdcommons/ppbr-az` | 2231 | 5 | 9.641 ± 0.136 | - | - | 11.860 ± 0.000 | 9.921 ± 0.000 | 9.921 | - | - | - |
| `tdcommons/vdss-lombardo` | 904 | 5 | - | - | 0.188 ± 0.029 | - | - | - | - | - | - |

## Skipped / failed runs

- none

Raw per-run JSONs: `output/benchmark_polaris/per_seed/`; ledger `output/ledger/runs.jsonl` (sources evaluate_single:polaris_eval, regfix_baseline:polaris_meanbase, evaluate_single:polaris_shuffled*).
