# GraphTM (single impl) benchmark summary — moleculeace

Settings: clauses=200 T=500 s=5.0 s_norm=1.0 depth=2 epochs=40 features=rich,xtra1,xtra2,bondx reg_mode=rtm n_thresholds=10 hypervector_size=128 hypervector_bits=2 message_size=256 message_bits=2 max_included_literals=16 ensemble=1

Seeds: [42, 117, 709, 1701, 9001] (repo 5-seed convention from models/rf_fingerprint/evaluate.py; mean ± population std). Control columns: shuffled-label control, constant mean/median-of-train baseline (regression). Baselines parsed from analysis/*_results/RF_Morgan.md, RF_Mordred.md, CheMeleon.md ('-' = benchmark absent from that file; polaris CheMeleon = ChemProp-style D-MPNN published run).

MoleculeACE has a fixed official split (regression, log activity); all 12 benchmarks use 5 seeds. The suite metric is RMSE (paper convention); MAE/Spearman also reported.


## regression

| benchmark | n_train | seeds | MAE | RMSE | Spearman | mean-const MAE | median-const MAE | shuffled MAE | RF-Morgan RMSE | RF-Mordred RMSE | CheMeleon RMSE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `CHEMBL1862_Ki` | 633 | 5 | 0.874 ± 0.024 | 1.097 ± 0.028 | 0.669 ± 0.018 | 1.246 ± 0.000 | 1.246 ± 0.000 | 1.246 ± 0.015 | 0.776 ± 0.009 | 0.769 ± 0.006 | 0.752 ± 0.027 |
| `CHEMBL1871_Ki` | 525 | 5 | 0.731 ± 0.030 | 0.906 ± 0.030 | 0.550 ± 0.040 | 0.912 ± 0.000 | 0.906 ± 0.000 | 0.908 ± 0.012 | 0.665 ± 0.002 | 0.699 ± 0.005 | 0.640 ± 0.043 |
| `CHEMBL2034_Ki` | 598 | 5 | 0.695 ± 0.004 | 0.873 ± 0.011 | 0.453 ± 0.014 | 0.828 ± 0.000 | 0.822 ± 0.000 | 0.815 ± 0.007 | 0.736 ± 0.009 | 0.670 ± 0.007 | 0.698 ± 0.052 |
| `CHEMBL2047_EC50` | 503 | 5 | 0.745 ± 0.010 | 0.921 ± 0.009 | 0.384 ± 0.045 | 0.776 ± 0.000 | 0.783 ± 0.000 | 0.782 ± 0.005 | 0.622 ± 0.007 | 0.659 ± 0.008 | 0.610 ± 0.008 |
| `CHEMBL204_Ki` | 2201 | 5 | 1.067 ± 0.025 | 1.312 ± 0.025 | 0.510 ± 0.029 | 1.284 ± 0.000 | 1.260 ± 0.000 | 1.256 ± 0.005 | 0.754 ± 0.005 | 0.835 ± 0.006 | 0.704 ± 0.015 |
| `CHEMBL2147_Ki` | 1162 | 5 | 1.035 ± 0.037 | 1.263 ± 0.039 | 0.748 ± 0.014 | 1.799 ± 0.000 | 1.799 ± 0.000 | 1.767 ± 0.011 | 0.668 ± 0.004 | 0.737 ± 0.006 | 0.569 ± 0.007 |
| `CHEMBL214_Ki` | 2651 | 5 | 0.864 ± 0.009 | 1.061 ± 0.013 | 0.338 ± 0.029 | 0.936 ± 0.000 | 0.936 ± 0.000 | 0.936 ± 0.000 | 0.704 ± 0.003 | 0.736 ± 0.002 | 0.639 ± 0.016 |
| `CHEMBL218_EC50` | 823 | 5 | 0.839 ± 0.017 | 1.029 ± 0.018 | 0.191 ± 0.054 | 0.863 ± 0.000 | 0.866 ± 0.000 | 0.862 ± 0.004 | 0.679 ± 0.003 | 0.750 ± 0.005 | 0.683 ± 0.009 |
| `CHEMBL219_Ki` | 1491 | 5 | 0.871 ± 0.006 | 1.083 ± 0.007 | 0.089 ± 0.042 | 0.875 ± 0.000 | 0.876 ± 0.000 | 0.876 ± 0.001 | 0.709 ± 0.006 | 0.777 ± 0.004 | 0.686 ± 0.020 |
| `CHEMBL228_Ki` | 1362 | 5 | 0.928 ± 0.020 | 1.131 ± 0.022 | 0.309 ± 0.056 | 0.986 ± 0.000 | 0.983 ± 0.000 | 0.981 ± 0.002 | 0.693 ± 0.004 | 0.763 ± 0.004 | 0.661 ± 0.006 |
| `CHEMBL231_Ki` | 776 | 5 | 0.984 ± 0.033 | 1.167 ± 0.027 | 0.438 ± 0.043 | 1.108 ± 0.000 | 1.108 ± 0.000 | 1.113 ± 0.006 | 0.771 ± 0.010 | 0.726 ± 0.005 | 0.655 ± 0.012 |
| `CHEMBL233_Ki` | 2512 | 5 | 0.917 ± 0.017 | 1.140 ± 0.016 | 0.497 ± 0.025 | 1.073 ± 0.000 | 1.073 ± 0.000 | 1.068 ± 0.001 | 0.798 ± 0.004 | 0.821 ± 0.003 | 0.763 ± 0.007 |
| `CHEMBL234_Ki` | 2924 | 5 | 0.807 ± 0.013 | 1.012 ± 0.013 | 0.459 ± 0.021 | 0.945 ± 0.000 | 0.937 ± 0.000 | 0.931 ± 0.002 | 0.668 ± 0.002 | 0.737 ± 0.005 | 0.621 ± 0.008 |
| `CHEMBL235_EC50` | 1877 | 5 | 0.784 ± 0.024 | 0.990 ± 0.020 | 0.435 ± 0.044 | 0.874 ± 0.000 | 0.872 ± 0.000 | 0.868 ± 0.001 | 0.640 ± 0.002 | 0.664 ± 0.005 | 0.654 ± 0.020 |
| `CHEMBL236_Ki` | 2077 | 5 | 0.936 ± 0.014 | 1.157 ± 0.013 | 0.500 ± 0.016 | 1.099 ± 0.000 | 1.097 ± 0.000 | 1.094 ± 0.005 | 0.714 ± 0.004 | 0.788 ± 0.005 | 0.726 ± 0.014 |
| `CHEMBL237_EC50` | 762 | 5 | 1.078 ± 0.030 | 1.270 ± 0.033 | 0.473 ± 0.039 | 1.210 ± 0.000 | 1.210 ± 0.000 | 1.205 ± 0.006 | 0.720 ± 0.005 | 0.839 ± 0.004 | 0.753 ± 0.025 |
| `CHEMBL237_Ki` | 2081 | 5 | 0.892 ± 0.015 | 1.124 ± 0.017 | 0.569 ± 0.025 | 1.113 ± 0.000 | 1.116 ± 0.000 | 1.108 ± 0.010 | 0.730 ± 0.005 | 0.781 ± 0.004 | 0.703 ± 0.013 |
| `CHEMBL238_Ki` | 839 | 5 | 0.845 ± 0.030 | 1.027 ± 0.023 | 0.486 ± 0.043 | 1.003 ± 0.000 | 1.006 ± 0.000 | 1.006 ± 0.002 | 0.623 ± 0.009 | 0.696 ± 0.006 | 0.627 ± 0.015 |
| `CHEMBL239_EC50` | 1374 | 5 | 0.823 ± 0.025 | 1.019 ± 0.025 | 0.392 ± 0.055 | 0.905 ± 0.000 | 0.887 ± 0.000 | 0.884 ± 0.003 | 0.689 ± 0.004 | 0.771 ± 0.004 | 0.717 ± 0.022 |
| `CHEMBL244_Ki` | 2476 | 5 | 1.052 ± 0.036 | 1.292 ± 0.033 | 0.610 ± 0.026 | 1.386 ± 0.000 | 1.389 ± 0.000 | 1.384 ± 0.002 | 0.734 ± 0.004 | 0.844 ± 0.004 | 0.688 ± 0.014 |
| `CHEMBL262_Ki` | 683 | 5 | 0.902 ± 0.008 | 1.081 ± 0.011 | 0.196 ± 0.024 | 0.912 ± 0.000 | 0.913 ± 0.000 | 0.920 ± 0.004 | 0.689 ± 0.005 | 0.788 ± 0.009 | 0.682 ± 0.006 |
| `CHEMBL264_Ki` | 2288 | 5 | 0.835 ± 0.011 | 1.039 ± 0.012 | 0.328 ± 0.043 | 0.886 ± 0.000 | 0.890 ± 0.000 | 0.890 ± 0.001 | 0.660 ± 0.002 | 0.647 ± 0.002 | 0.591 ± 0.011 |
| `CHEMBL2835_Ki` | 489 | 5 | 0.397 ± 0.010 | 0.605 ± 0.021 | 0.677 ± 0.027 | 0.738 ± 0.000 | 0.662 ± 0.000 | 0.652 ± 0.010 | 0.393 ± 0.004 | 0.410 ± 0.003 | 0.431 ± 0.009 |
| `CHEMBL287_Ki` | 1061 | 5 | 0.839 ± 0.007 | 1.036 ± 0.008 | 0.127 ± 0.048 | 0.855 ± 0.000 | 0.850 ± 0.000 | 0.853 ± 0.005 | 0.760 ± 0.006 | 0.702 ± 0.007 | 0.664 ± 0.015 |
| `CHEMBL2971_Ki` | 779 | 5 | 0.734 ± 0.016 | 0.963 ± 0.016 | 0.694 ± 0.013 | 1.240 ± 0.000 | 1.177 ± 0.000 | 1.168 ± 0.013 | 0.646 ± 0.003 | 0.685 ± 0.010 | 0.627 ± 0.016 |
| `CHEMBL3979_EC50` | 899 | 5 | 0.810 ± 0.036 | 0.969 ± 0.032 | 0.501 ± 0.048 | 0.968 ± 0.000 | 0.964 ± 0.000 | 0.958 ± 0.005 | 0.649 ± 0.004 | 0.677 ± 0.006 | 0.610 ± 0.014 |
| `CHEMBL4005_Ki` | 767 | 5 | 0.728 ± 0.009 | 0.907 ± 0.008 | 0.554 ± 0.015 | 0.873 ± 0.000 | 0.876 ± 0.000 | 0.871 ± 0.005 | 0.650 ± 0.006 | 0.685 ± 0.005 | 0.680 ± 0.015 |
| `CHEMBL4203_Ki` | 582 | 5 | 0.828 ± 0.004 | 1.051 ± 0.005 | 0.218 ± 0.035 | 0.859 ± 0.000 | 0.846 ± 0.000 | 0.844 ± 0.003 | 0.846 ± 0.005 | 0.947 ± 0.005 | 0.855 ± 0.017 |
| `CHEMBL4616_EC50` | 543 | 5 | 0.739 ± 0.007 | 0.888 ± 0.003 | 0.250 ± 0.027 | 0.769 ± 0.000 | 0.770 ± 0.000 | 0.766 ± 0.003 | 0.708 ± 0.006 | 0.710 ± 0.005 | 0.726 ± 0.046 |
| `CHEMBL4792_Ki` | 1174 | 5 | 0.902 ± 0.017 | 1.101 ± 0.025 | 0.298 ± 0.069 | 0.962 ± 0.000 | 0.950 ± 0.000 | 0.952 ± 0.004 | 0.719 ± 0.002 | 0.747 ± 0.005 | 0.574 ± 0.009 |

## Skipped / failed runs

- none

Raw per-run JSONs: `output/benchmark_moleculeace_tuned/per_seed/`; ledger `output/ledger/runs.jsonl` (sources evaluate_single:moleculeace_eval, regfix_baseline:moleculeace_meanbase, evaluate_single:moleculeace_shuffled*).


## Tuned vs untuned (hpopt per-family bests)

Main-metric mean over seeds; `*` = tuned beats untuned (lower-better metrics
inverted). Untuned = global aeb6da1-era config (clauses=1000, features=rich,
reg-mode=rtm) in output/benchmark_{polaris,moleculeace}/. RF-Morgan/CheMeleon
columns = the benchmark main metric parsed from analysis/*_results/*.md.


Tuned beats untuned on 10/12 shared benchmarks (MAE, lower better). The
moleculeace family config (rich,xtra1,xtra2,bondx / 200 clauses / T=500 /
s=5 / mil=16 / epochs=40 / n_thresholds=10) also extends coverage to all 30
canonical MoleculeACE tasks. RMSE stays above published RF-Morgan on most
tasks; the TM beats the constant baseline on 28/30 MAE.


| benchmark | metric | untuned | tuned | delta | RF-Morgan | CheMeleon |
|---|---|---|---|---|---|---|
| `CHEMBL1862_Ki` | mae | 0.870 ± 0.045 | 0.874 ± 0.024 | +0.004 | - | - |
| `CHEMBL231_Ki` | mae | 1.094 ± 0.019 | 0.984 ± 0.033 | -0.110 * | - | - |
| `CHEMBL233_Ki` | mae | 0.968 ± 0.017 | 0.917 ± 0.017 | -0.051 * | - | - |
| `CHEMBL234_Ki` | mae | 0.826 ± 0.007 | 0.807 ± 0.013 | -0.019 * | - | - |
| `CHEMBL235_EC50` | mae | 0.799 ± 0.015 | 0.784 ± 0.024 | -0.014 * | - | - |
| `CHEMBL237_Ki` | mae | 0.893 ± 0.014 | 0.892 ± 0.015 | -0.001 * | - | - |
| `CHEMBL238_Ki` | mae | 0.897 ± 0.022 | 0.845 ± 0.030 | -0.051 * | - | - |
| `CHEMBL239_EC50` | mae | 0.841 ± 0.018 | 0.823 ± 0.025 | -0.018 * | - | - |
| `CHEMBL244_Ki` | mae | 1.137 ± 0.009 | 1.052 ± 0.036 | -0.085 * | - | - |
| `CHEMBL262_Ki` | mae | 0.924 ± 0.016 | 0.902 ± 0.008 | -0.023 * | - | - |
| `CHEMBL2835_Ki` | mae | 0.387 ± 0.022 | 0.397 ± 0.010 | +0.011 | - | - |
| `CHEMBL4005_Ki` | mae | 0.801 ± 0.009 | 0.728 ± 0.009 | -0.073 * | - | - |

tuned beats untuned on 10/12 common benchmarks
tuned-only (new canonical) benchmarks: ['CHEMBL1871_Ki', 'CHEMBL2034_Ki', 'CHEMBL2047_EC50', 'CHEMBL204_Ki', 'CHEMBL2147_Ki', 'CHEMBL214_Ki', 'CHEMBL218_EC50', 'CHEMBL219_Ki', 'CHEMBL228_Ki', 'CHEMBL236_Ki', 'CHEMBL237_EC50', 'CHEMBL264_Ki', 'CHEMBL287_Ki', 'CHEMBL2971_Ki', 'CHEMBL3979_EC50', 'CHEMBL4203_Ki', 'CHEMBL4616_EC50', 'CHEMBL4792_Ki']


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
