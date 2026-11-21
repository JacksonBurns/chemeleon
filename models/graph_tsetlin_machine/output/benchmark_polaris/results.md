# GraphTM (single impl) benchmark summary — polaris

Settings: clauses=1000 T=1000 s=1.0 s_norm=1.0 depth=2 epochs=25 features=rich reg_mode=rtm n_thresholds=16 hypervector_size=128 hypervector_bits=2 message_size=256 message_bits=2 max_included_literals=8 ensemble=1

Seeds: [42, 117, 709, 1701, 9001] (repo 5-seed convention from models/rf_fingerprint/evaluate.py; mean ± population std). Control columns: shuffled-label control, constant mean/median-of-train baseline (regression). Baselines parsed from analysis/*_results/RF_Morgan.md, RF_Mordred.md, CheMeleon.md ('-' = benchmark absent from that file; polaris CheMeleon = ChemProp-style D-MPNN published run).

Polaris test labels are hidden: scores go through `benchmark.evaluate()` on the official fixed split, so seed spread reflects TM randomness only.


## classification

| benchmark | n_train | seeds | ROC-AUC | PR-AUC | shuffled ROC | RF-Morgan ROC | RF-Mordred ROC | CheMeleon ROC |
|---|---|---|---|---|---|---|---|---|
| `polaris/pkis2-kit-wt-cls-v2` | 524 | 5 | 0.716 ± 0.043 | 0.381 ± 0.063 | - | 0.836 ± 0.013 | 0.791 ± 0.010 | 0.841 ± 0.015 |
| `polaris/pkis2-ret-wt-cls-v2` | 534 | 5 | 0.818 ± 0.039 | 0.457 ± 0.094 | - | 0.937 ± 0.008 | 0.752 ± 0.018 | 0.839 ± 0.017 |
| `tdcommons/ames` | 5821 | 5 | 0.596 ± 0.055 | - | - | 0.840 ± 0.003 | 0.849 ± 0.004 | 0.847 ± 0.005 |
| `tdcommons/bbb-martins` | 1624 | 5 | 0.783 ± 0.024 | - | - | 0.867 ± 0.006 | 0.877 ± 0.003 | 0.886 ± 0.013 |
| `tdcommons/bioavailability-ma` | 512 | 5 | 0.551 ± 0.047 | - | - | 0.642 ± 0.012 | 0.666 ± 0.018 | 0.579 ± 0.019 |
| `tdcommons/cyp2c9-substrate-carbonmangels` | 534 | 5 | - | 0.336 ± 0.019 | - | - | - | - |
| `tdcommons/cyp2d6-substrate-carbonmangels` | 532 | 5 | - | 0.583 ± 0.031 | - | - | - | - |
| `tdcommons/cyp3a4-substrate-carbonmangels` | 535 | 5 | 0.572 ± 0.014 | - | - | 0.654 ± 0.004 | 0.660 ± 0.010 | 0.609 ± 0.009 |
| `tdcommons/dili` | 379 | 5 | 0.732 ± 0.074 | - | - | 0.875 ± 0.010 | 0.933 ± 0.006 | 0.901 ± 0.025 |
| `tdcommons/herg` | 523 | 5 | 0.591 ± 0.053 | - | - | 0.789 ± 0.007 | 0.799 ± 0.012 | 0.867 ± 0.011 |
| `tdcommons/pgp-broccatelli` | 973 | 5 | 0.751 ± 0.054 | - | - | 0.915 ± 0.006 | 0.893 ± 0.004 | 0.927 ± 0.009 |

## regression

| benchmark | n_train | seeds | MAE | RMSE | Spearman | mean-const MAE | median-const MAE | shuffled MAE | RF-Morgan RMSE | RF-Mordred RMSE | CheMeleon RMSE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `polaris/adme-fang-hclint-1` | 2229 | 5 | - | - | - | - | - | - | - | - | - |
| `polaris/adme-fang-hppb-1` | 126 | 5 | - | - | - | - | - | - | - | - | - |
| `polaris/adme-fang-perm-1` | 1919 | 5 | - | - | - | - | - | - | - | - | - |
| `polaris/adme-fang-rclint-1` | 2218 | 5 | - | - | - | - | - | - | - | - | - |
| `polaris/adme-fang-rppb-1` | 111 | 1 | - | - | - | - | - | - | - | - | - |

## Skipped / failed runs

- `polaris/adme-fang-rppb-1`: seeds [117, 709, 1701, 9001] missing (partial coverage; n_seeds=1).
- `polaris/adme-fang-solu-1`: no successful eval run (full cell failure).
- `tdcommons/caco2-wang`: no successful eval run (full cell failure).
- `tdcommons/clearance-hepatocyte-az`: no successful eval run (full cell failure).
- `tdcommons/clearance-microsome-az`: no successful eval run (full cell failure).
- `tdcommons/half-life-obach`: no successful eval run (full cell failure).
- `tdcommons/ld50-zhu`: no successful eval run (full cell failure).
- `tdcommons/lipophilicity-astrazeneca`: no successful eval run (full cell failure).
- `tdcommons/ppbr-az`: no successful eval run (full cell failure).
- `tdcommons/vdss-lombardo`: no successful eval run (full cell failure).

Raw per-run JSONs: `output/benchmark_polaris/per_seed/`; ledger `output/ledger/runs.jsonl` (source evaluate_single:<polaris_eval>).
