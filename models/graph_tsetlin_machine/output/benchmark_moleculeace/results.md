# GraphTM (single impl) benchmark summary — moleculeace

Settings: clauses=1000 T=1000 s=1.0 s_norm=1.0 depth=2 epochs=25 features=rich reg_mode=rtm n_thresholds=16 hypervector_size=128 hypervector_bits=2 message_size=256 message_bits=2 max_included_literals=8 ensemble=1

Seeds: [42, 117, 709, 1701, 9001] (repo 5-seed convention from models/rf_fingerprint/evaluate.py; mean ± population std). Control columns: shuffled-label control, constant mean/median-of-train baseline (regression). Baselines parsed from analysis/*_results/RF_Morgan.md, RF_Mordred.md, CheMeleon.md ('-' = benchmark absent from that file; polaris CheMeleon = ChemProp-style D-MPNN published run).

MoleculeACE has a fixed official split (regression, log activity); all 12 benchmarks use 5 seeds. The suite metric is RMSE (paper convention); MAE/Spearman also reported.


## regression

| benchmark | n_train | seeds | MAE | RMSE | Spearman | mean-const MAE | median-const MAE | shuffled MAE | RF-Morgan RMSE | RF-Mordred RMSE | CheMeleon RMSE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `CHEMBL1862_Ki` | 633 | 5 | 0.870 ± 0.045 | 1.100 ± 0.049 | 0.670 ± 0.042 | 1.246 ± 0.000 | 1.246 ± 0.000 | 1.252 ± 0.011 | 0.776 ± 0.009 | 0.769 ± 0.006 | 0.752 ± 0.027 |
| `CHEMBL231_Ki` | 776 | 5 | 1.094 ± 0.019 | 1.296 ± 0.021 | 0.106 ± 0.078 | 1.108 ± 0.000 | 1.108 ± 0.000 | 1.110 ± 0.005 | 0.771 ± 0.010 | 0.726 ± 0.005 | 0.655 ± 0.012 |
| `CHEMBL233_Ki` | 2512 | 5 | 0.968 ± 0.017 | 1.196 ± 0.015 | 0.400 ± 0.035 | 1.073 ± 0.000 | 1.073 ± 0.000 | 1.070 ± 0.002 | 0.798 ± 0.004 | 0.821 ± 0.003 | 0.763 ± 0.007 |
| `CHEMBL234_Ki` | 2924 | 5 | 0.826 ± 0.007 | 1.042 ± 0.006 | 0.405 ± 0.015 | 0.945 ± 0.000 | 0.937 ± 0.000 | 0.931 ± 0.004 | 0.668 ± 0.002 | 0.737 ± 0.005 | 0.621 ± 0.008 |
| `CHEMBL235_EC50` | 1877 | 5 | 0.799 ± 0.015 | 1.013 ± 0.014 | 0.386 ± 0.033 | 0.874 ± 0.000 | 0.872 ± 0.000 | 0.867 ± 0.002 | 0.640 ± 0.002 | 0.664 ± 0.005 | 0.654 ± 0.020 |
| `CHEMBL237_Ki` | 2081 | 5 | 0.893 ± 0.014 | 1.129 ± 0.018 | 0.556 ± 0.026 | 1.113 ± 0.000 | 1.116 ± 0.000 | 1.104 ± 0.010 | 0.730 ± 0.005 | 0.781 ± 0.004 | 0.703 ± 0.013 |
| `CHEMBL238_Ki` | 839 | 5 | 0.897 ± 0.022 | 1.063 ± 0.024 | 0.429 ± 0.042 | 1.003 ± 0.000 | 1.006 ± 0.000 | 1.006 ± 0.000 | 0.623 ± 0.009 | 0.696 ± 0.006 | 0.627 ± 0.015 |
| `CHEMBL239_EC50` | 1374 | 5 | 0.841 ± 0.018 | 1.039 ± 0.021 | 0.316 ± 0.047 | 0.905 ± 0.000 | 0.887 ± 0.000 | 0.883 ± 0.003 | 0.689 ± 0.004 | 0.771 ± 0.004 | 0.717 ± 0.022 |
| `CHEMBL244_Ki` | 2476 | 5 | 1.137 ± 0.009 | 1.391 ± 0.009 | 0.513 ± 0.011 | 1.386 ± 0.000 | 1.389 ± 0.000 | 1.385 ± 0.008 | 0.734 ± 0.004 | 0.844 ± 0.004 | 0.688 ± 0.014 |
| `CHEMBL262_Ki` | 683 | 5 | 0.924 ± 0.016 | 1.102 ± 0.018 | 0.151 ± 0.049 | 0.912 ± 0.000 | 0.913 ± 0.000 | 0.921 ± 0.008 | 0.689 ± 0.005 | 0.788 ± 0.009 | 0.682 ± 0.006 |
| `CHEMBL2835_Ki` | 489 | 5 | 0.387 ± 0.022 | 0.572 ± 0.030 | 0.668 ± 0.038 | 0.738 ± 0.000 | 0.662 ± 0.000 | 0.649 ± 0.011 | 0.393 ± 0.004 | 0.410 ± 0.003 | 0.431 ± 0.009 |
| `CHEMBL4005_Ki` | 767 | 5 | 0.801 ± 0.009 | 0.986 ± 0.010 | 0.395 ± 0.024 | 0.873 ± 0.000 | 0.876 ± 0.000 | 0.870 ± 0.003 | 0.650 ± 0.006 | 0.685 ± 0.005 | 0.680 ± 0.015 |

## Skipped / failed runs

- none

Raw per-run JSONs: `output/benchmark_moleculeace/per_seed/`; ledger `output/ledger/runs.jsonl` (sources evaluate_single:moleculeace_eval, regfix_baseline:moleculeace_meanbase, evaluate_single:moleculeace_shuffled*).
