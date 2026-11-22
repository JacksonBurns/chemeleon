# GraphTM (single impl) benchmark summary — polaris

Settings: clauses=2000 T=200 s=1.0 s_norm=0.2 depth=3 epochs=25 features=rich,xtra1 reg_mode=rtm n_thresholds=24 hypervector_size=256 hypervector_bits=2 message_size=256 message_bits=2 max_included_literals=8 ensemble=1

Seeds: [42, 117, 709, 1701, 9001] (repo 5-seed convention from models/rf_fingerprint/evaluate.py; mean ± population std). Control columns: shuffled-label control, constant mean/median-of-train baseline (regression). Baselines parsed from analysis/*_results/RF_Morgan.md, RF_Mordred.md, CheMeleon.md ('-' = benchmark absent from that file; polaris CheMeleon = ChemProp-style D-MPNN published run).

Polaris test labels are hidden: scores go through `benchmark.evaluate()` on the official fixed split, so seed spread reflects TM randomness only.


## classification

| benchmark | n_train | seeds | ROC-AUC | PR-AUC | shuffled ROC | RF-Morgan ROC | RF-Mordred ROC | CheMeleon ROC |
|---|---|---|---|---|---|---|---|---|
| `polaris/pkis2-kit-wt-cls-v2` | 524 | 5 | 0.580 ± 0.025 | 0.271 ± 0.043 | 0.485 | 0.836 ± 0.013 | 0.791 ± 0.010 | 0.841 ± 0.015 |
| `polaris/pkis2-ret-wt-cls-v2` | 534 | 5 | 0.671 ± 0.007 | 0.340 ± 0.024 | 0.433 | 0.937 ± 0.008 | 0.752 ± 0.018 | 0.839 ± 0.017 |
| `tdcommons/ames` | 5821 | 5 | 0.603 ± 0.058 | - | 0.500 | 0.840 ± 0.003 | 0.849 ± 0.004 | 0.847 ± 0.005 |
| `tdcommons/bbb-martins` | 1624 | 5 | 0.734 ± 0.081 | - | 0.497 | 0.867 ± 0.006 | 0.877 ± 0.003 | 0.886 ± 0.013 |
| `tdcommons/bioavailability-ma` | 512 | 5 | 0.513 ± 0.012 | - | 0.500 | 0.642 ± 0.012 | 0.666 ± 0.018 | 0.579 ± 0.019 |
| `tdcommons/cyp2c9-substrate-carbonmangels` | 534 | 5 | - | 0.319 ± 0.028 | - | - | - | - |
| `tdcommons/cyp2d6-substrate-carbonmangels` | 532 | 5 | - | 0.509 ± 0.066 | - | - | - | - |
| `tdcommons/cyp3a4-substrate-carbonmangels` | 535 | 5 | 0.563 ± 0.045 | - | 0.569 | 0.654 ± 0.004 | 0.660 ± 0.010 | 0.609 ± 0.009 |
| `tdcommons/dili` | 379 | 5 | 0.753 ± 0.058 | - | 0.341 | 0.875 ± 0.010 | 0.933 ± 0.006 | 0.901 ± 0.025 |
| `tdcommons/herg` | 523 | 5 | 0.609 ± 0.081 | - | 0.479 | 0.789 ± 0.007 | 0.799 ± 0.012 | 0.867 ± 0.011 |
| `tdcommons/pgp-broccatelli` | 973 | 5 | 0.677 ± 0.064 | - | 0.481 | 0.915 ± 0.006 | 0.893 ± 0.004 | 0.927 ± 0.009 |

## regression

| benchmark | n_train | seeds | MAE | RMSE | Spearman | mean-const MAE | median-const MAE | shuffled MAE | RF-Morgan RMSE | RF-Mordred RMSE | CheMeleon RMSE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `polaris/adme-fang-hclint-1` | 2229 | 5 | 0.520 ± 0.003 | 0.627 ± 0.003 | 0.178 ± 0.042 | 0.528 ± 0.000 | - | 0.531 | - | - | - |
| `polaris/adme-fang-hppb-1` | 126 | 5 | 0.659 ± 0.005 | 0.751 ± 0.007 | 0.361 ± 0.028 | 0.694 ± 0.000 | - | 0.694 | - | - | - |
| `polaris/adme-fang-perm-1` | 1919 | 5 | 0.504 ± 0.007 | 0.661 ± 0.006 | 0.443 ± 0.019 | 0.597 ± 0.000 | - | 0.550 | - | - | - |
| `polaris/adme-fang-rclint-1` | 2218 | 5 | 0.620 ± 0.001 | 0.745 ± 0.001 | 0.163 ± 0.008 | 0.635 ± 0.000 | - | 0.636 | - | - | - |
| `polaris/adme-fang-rppb-1` | 111 | 5 | 0.824 ± 0.003 | 0.964 ± 0.006 | -0.294 ± 0.055 | 0.810 ± 0.000 | - | 0.898 | - | - | - |
| `polaris/adme-fang-solu-1` | 1578 | 5 | 0.453 ± 0.001 | 0.737 ± 0.003 | 0.331 ± 0.014 | 0.539 ± 0.000 | - | 0.465 | - | - | - |
| `polaris/pkis2-egfr-wt-reg-v2` | 496 | 5 | 21.125 ± 0.364 | 28.891 ± 0.275 | -0.036 ± 0.036 | 21.152 ± 0.000 | 857.849 ± 0.000 | 20.744 | - | - | - |
| `polaris/pkis2-kit-wt-reg-v2` | 524 | 5 | 28.421 ± 0.423 | 36.929 ± 0.377 | 0.225 ± 0.031 | 30.196 ± 0.000 | 1527.001 ± 0.000 | 29.585 | - | - | - |
| `polaris/pkis2-ret-wt-reg-v2` | 534 | 5 | 26.346 ± 0.049 | 38.017 ± 0.074 | 0.295 ± 0.025 | 27.014 ± 0.000 | 1634.408 ± 0.000 | 27.522 | - | - | - |
| `tdcommons/caco2-wang` | 728 | 5 | 0.567 ± 0.007 | - | - | 0.565 ± 0.000 | 0.586 ± 0.000 | 0.579 | - | - | - |
| `tdcommons/clearance-hepatocyte-az` | 970 | 5 | - | - | 0.087 ± 0.014 | - | - | - | - | - | - |
| `tdcommons/clearance-microsome-az` | 881 | 5 | - | - | 0.322 ± 0.021 | - | - | - | - | - | - |
| `tdcommons/half-life-obach` | 532 | 5 | - | - | -0.052 ± 0.050 | - | - | - | - | - | - |
| `tdcommons/ld50-zhu` | 5907 | 5 | 0.721 ± 0.004 | - | - | 0.812 ± 0.000 | 0.836 ± 0.000 | 0.828 | - | - | - |
| `tdcommons/lipophilicity-astrazeneca` | 3360 | 5 | 0.945 ± 0.002 | - | - | 0.992 ± 0.000 | 0.964 ± 0.000 | 0.963 | - | - | - |
| `tdcommons/ppbr-az` | 2231 | 5 | 9.442 ± 0.026 | - | - | 11.860 ± 0.000 | 9.921 ± 0.000 | 9.920 | - | - | - |
| `tdcommons/vdss-lombardo` | 904 | 5 | - | - | 0.208 ± 0.003 | - | - | - | - | - | - |

## Skipped / failed runs

- none

Raw per-run JSONs: `output/benchmark_polaris_large/per_seed/`; ledger `output/ledger/runs.jsonl` (sources evaluate_single:polaris_eval, regfix_baseline:polaris_meanbase, evaluate_single:polaris_shuffled*).
