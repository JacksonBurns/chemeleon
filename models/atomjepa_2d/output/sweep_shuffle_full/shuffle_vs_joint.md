# Atom-JEPA-2D Phase F — shuffled-pretrain control vs joint

Delta = joint - shuffle, quality direction (positive = pretraining signal helped). Arms: `output/sweep_joint_full` (real targets) vs `output/sweep_shuffle_full` (targets permuted within batch). 58 benchmarks x 5 seeds, identical frozen fine-tune config.

| benchmark | set | metric | joint mean ± std | shuffle mean ± std | Δ quality (mean) | per-seed Δ ± popstd | seeds J/S/T |
|---|---|---|---|---|---|---|---|
| `polaris/pkis2-ret-wt-reg-v2` | polaris | mean_squared_error | 711.3490 ± 56.0125 | 767.9372 ± 70.5453 | +56.5881 * | +56.5881 ± 17.8833 | 5/0/0 |
| `polaris/pkis2-egfr-wt-reg-v2` | polaris | mean_squared_error | 432.5540 ± 12.6449 | 459.1539 ± 9.2563 | +26.5999 * | +26.5999 ± 13.3603 | 5/0/0 |
| `polaris/adme-fang-rppb-1` | polaris | pearsonr | 0.5904 ± 0.3284 | 0.2324 ± 0.1623 | +0.3580 * | +0.3580 ± 0.4692 | 4/1/0 |
| `tdcommons/ppbr-az` | polaris | mean_absolute_error | 7.6941 ± 0.1865 | 7.9189 ± 0.1599 | +0.2248 * | +0.2248 ± 0.1420 | 5/0/0 |
| `polaris/adme-fang-hppb-1` | polaris | pearsonr | 0.7080 ± 0.0154 | 0.5591 ± 0.0230 | +0.1489 * | +0.1489 ± 0.0246 | 5/0/0 |
| `tdcommons/caco2-wang` | polaris | mean_absolute_error | 0.4017 ± 0.0309 | 0.5487 ± 0.0316 | +0.1470 * | +0.1470 ± 0.0200 | 5/0/0 |
| `tdcommons/cyp2c9-substrate-carbonmangels` | polaris | pr_auc | 0.5376 ± 0.0149 | 0.4343 ± 0.0158 | +0.1032 * | +0.1032 ± 0.0233 | 5/0/0 |
| `polaris/pkis2-ret-wt-cls-v2` | polaris | pr_auc | 0.7932 ± 0.0368 | 0.6953 ± 0.1111 | +0.0979 * | +0.0979 ± 0.0846 | 5/0/0 |
| `CHEMBL231_Ki` | moleculeace | overall_test_rmse | 0.6933 ± 0.0083 | 0.7870 ± 0.0144 | +0.0938 * | +0.0938 ± 0.0108 | 5/0/0 |
| `tdcommons/dili` | polaris | roc_auc | 0.9409 ± 0.0037 | 0.8591 ± 0.0122 | +0.0817 * | +0.0817 ± 0.0098 | 5/0/0 |
| `tdcommons/cyp3a4-substrate-carbonmangels` | polaris | roc_auc | 0.6292 ± 0.0103 | 0.5588 ± 0.0379 | +0.0704 * | +0.0704 ± 0.0370 | 5/0/0 |
| `tdcommons/bioavailability-ma` | polaris | roc_auc | 0.6927 ± 0.0259 | 0.6246 ± 0.0407 | +0.0681 * | +0.0681 ± 0.0230 | 5/0/0 |
| `CHEMBL2971_Ki` | moleculeace | overall_test_rmse | 0.5726 ± 0.0070 | 0.6375 ± 0.0080 | +0.0649 * | +0.0649 ± 0.0120 | 5/0/0 |
| `tdcommons/vdss-lombardo` | polaris | spearmanr | 0.5404 ± 0.0075 | 0.4761 ± 0.0095 | +0.0643 * | +0.0643 ± 0.0157 | 5/0/0 |
| `polaris/adme-fang-perm-1` | polaris | pearsonr | 0.8090 ± 0.0020 | 0.7547 ± 0.0025 | +0.0542 * | +0.0542 ± 0.0025 | 5/0/0 |
| `CHEMBL1862_Ki` | moleculeace | overall_test_rmse | 0.7225 ± 0.0094 | 0.7746 ± 0.0109 | +0.0521 * | +0.0521 ± 0.0112 | 5/0/0 |
| `CHEMBL4616_EC50` | moleculeace | overall_test_rmse | 0.6748 ± 0.0102 | 0.7255 ± 0.0055 | +0.0507 * | +0.0507 ± 0.0112 | 5/0/0 |
| `CHEMBL2047_EC50` | moleculeace | overall_test_rmse | 0.5876 ± 0.0110 | 0.6379 ± 0.0085 | +0.0503 * | +0.0503 ± 0.0058 | 5/0/0 |
| `tdcommons/clearance-microsome-az` | polaris | spearmanr | 0.6032 ± 0.0051 | 0.5532 ± 0.0097 | +0.0499 * | +0.0499 ± 0.0109 | 5/0/0 |
| `CHEMBL4005_Ki` | moleculeace | overall_test_rmse | 0.6545 ± 0.0187 | 0.7029 ± 0.0149 | +0.0484 * | +0.0484 ± 0.0089 | 5/0/0 |
| `tdcommons/cyp2d6-substrate-carbonmangels` | polaris | pr_auc | 0.6588 ± 0.1174 | 0.6151 ± 0.1072 | +0.0437 * | +0.0437 ± 0.0242 | 5/0/0 |
| `CHEMBL218_EC50` | moleculeace | overall_test_rmse | 0.6927 ± 0.0082 | 0.7326 ± 0.0032 | +0.0399 * | +0.0399 ± 0.0075 | 5/0/0 |
| `CHEMBL2835_Ki` | moleculeace | overall_test_rmse | 0.4282 ± 0.0130 | 0.4680 ± 0.0242 | +0.0399 * | +0.0399 ± 0.0126 | 5/0/0 |
| `CHEMBL262_Ki` | moleculeace | overall_test_rmse | 0.7050 ± 0.0073 | 0.7449 ± 0.0209 | +0.0398 * | +0.0398 ± 0.0207 | 5/0/0 |
| `tdcommons/herg` | polaris | roc_auc | 0.8108 ± 0.0138 | 0.7721 ± 0.0110 | +0.0387 * | +0.0387 ± 0.0071 | 5/0/0 |
| `polaris/adme-fang-solu-1` | polaris | pearsonr | 0.6757 ± 0.0068 | 0.6381 ± 0.0104 | +0.0376 * | +0.0376 ± 0.0118 | 5/0/0 |
| `CHEMBL237_EC50` | moleculeace | overall_test_rmse | 0.7354 ± 0.0252 | 0.7723 ± 0.0190 | +0.0369 * | +0.0369 ± 0.0097 | 5/0/0 |
| `CHEMBL287_Ki` | moleculeace | overall_test_rmse | 0.6729 ± 0.0073 | 0.7058 ± 0.0121 | +0.0328 * | +0.0328 ± 0.0154 | 5/0/0 |
| `tdcommons/ld50-zhu` | polaris | mean_absolute_error | 0.5506 ± 0.0255 | 0.5815 ± 0.0180 | +0.0308 * | +0.0308 ± 0.0154 | 5/0/0 |
| `polaris/adme-fang-hclint-1` | polaris | pearsonr | 0.6983 ± 0.0060 | 0.6687 ± 0.0026 | +0.0296 * | +0.0296 ± 0.0042 | 5/0/0 |
| `CHEMBL1871_Ki` | moleculeace | overall_test_rmse | 0.6458 ± 0.0116 | 0.6752 ± 0.0087 | +0.0294 * | +0.0294 ± 0.0119 | 5/0/0 |
| `CHEMBL228_Ki` | moleculeace | overall_test_rmse | 0.6332 ± 0.0164 | 0.6602 ± 0.0141 | +0.0270 * | +0.0270 ± 0.0043 | 5/0/0 |
| `tdcommons/pgp-broccatelli` | polaris | roc_auc | 0.9340 ± 0.0015 | 0.9104 ± 0.0065 | +0.0236 * | +0.0236 ± 0.0054 | 5/0/0 |
| `tdcommons/clearance-hepatocyte-az` | polaris | spearmanr | 0.3990 ± 0.0103 | 0.3771 ± 0.0141 | +0.0219 * | +0.0219 ± 0.0074 | 5/0/0 |
| `CHEMBL264_Ki` | moleculeace | overall_test_rmse | 0.5988 ± 0.0069 | 0.6169 ± 0.0036 | +0.0181 * | +0.0181 ± 0.0049 | 5/0/0 |
| `tdcommons/half-life-obach` | polaris | spearmanr | 0.3011 ± 0.0472 | 0.2837 ± 0.0497 | +0.0174 * | +0.0174 ± 0.0885 | 3/2/0 |
| `CHEMBL239_EC50` | moleculeace | overall_test_rmse | 0.7190 ± 0.0059 | 0.7360 ± 0.0054 | +0.0170 * | +0.0170 ± 0.0063 | 5/0/0 |
| `CHEMBL204_Ki` | moleculeace | overall_test_rmse | 0.7421 ± 0.0070 | 0.7567 ± 0.0056 | +0.0146 * | +0.0146 ± 0.0068 | 5/0/0 |
| `CHEMBL4203_Ki` | moleculeace | overall_test_rmse | 0.8867 ± 0.0145 | 0.9007 ± 0.0172 | +0.0140 * | +0.0140 ± 0.0121 | 4/1/0 |
| `CHEMBL3979_EC50` | moleculeace | overall_test_rmse | 0.6419 ± 0.0051 | 0.6558 ± 0.0044 | +0.0139 * | +0.0139 ± 0.0092 | 4/1/0 |
| `CHEMBL4792_Ki` | moleculeace | overall_test_rmse | 0.6093 ± 0.0200 | 0.6217 ± 0.0075 | +0.0124 * | +0.0124 ± 0.0150 | 4/1/0 |
| `CHEMBL2147_Ki` | moleculeace | overall_test_rmse | 0.5991 ± 0.0116 | 0.6069 ± 0.0093 | +0.0078 * | +0.0078 ± 0.0123 | 3/2/0 |
| `polaris/adme-fang-rclint-1` | polaris | pearsonr | 0.7306 ± 0.0042 | 0.7232 ± 0.0051 | +0.0073 * | +0.0073 ± 0.0068 | 3/2/0 |
| `CHEMBL237_Ki` | moleculeace | overall_test_rmse | 0.7196 ± 0.0102 | 0.7251 ± 0.0058 | +0.0056 * | +0.0056 ± 0.0063 | 4/1/0 |
| `CHEMBL238_Ki` | moleculeace | overall_test_rmse | 0.6378 ± 0.0102 | 0.6422 ± 0.0055 | +0.0044 * | +0.0044 ± 0.0103 | 3/2/0 |
| `tdcommons/lipophilicity-astrazeneca` | polaris | mean_absolute_error | 0.4667 ± 0.0061 | 0.4711 ± 0.0063 | +0.0044 * | +0.0044 ± 0.0053 | 4/1/0 |
| `CHEMBL235_EC50` | moleculeace | overall_test_rmse | 0.6646 ± 0.0147 | 0.6680 ± 0.0093 | +0.0035 * | +0.0035 ± 0.0069 | 3/2/0 |
| `tdcommons/bbb-martins` | polaris | roc_auc | 0.9019 ± 0.0034 | 0.8989 ± 0.0034 | +0.0031 * | +0.0031 ± 0.0016 | 5/0/0 |
| `CHEMBL244_Ki` | moleculeace | overall_test_rmse | 0.6825 ± 0.0042 | 0.6855 ± 0.0040 | +0.0031 * | +0.0031 ± 0.0049 | 4/1/0 |
| `CHEMBL214_Ki` | moleculeace | overall_test_rmse | 0.6508 ± 0.0039 | 0.6508 ± 0.0081 | +0.0000 * | +0.0000 ± 0.0064 | 3/2/0 |
| `tdcommons/ames` | polaris | roc_auc | 0.8523 ± 0.0017 | 0.8538 ± 0.0048 | -0.0015 | -0.0015 ± 0.0041 | 2/3/0 |
| `CHEMBL234_Ki` | moleculeace | overall_test_rmse | 0.6555 ± 0.0106 | 0.6525 ± 0.0039 | -0.0029 | -0.0029 ± 0.0085 | 2/3/0 |
| `CHEMBL236_Ki` | moleculeace | overall_test_rmse | 0.7348 ± 0.0128 | 0.7315 ± 0.0160 | -0.0032 | -0.0032 ± 0.0062 | 1/4/0 |
| `CHEMBL219_Ki` | moleculeace | overall_test_rmse | 0.6991 ± 0.0116 | 0.6946 ± 0.0037 | -0.0045 | -0.0045 ± 0.0100 | 2/3/0 |
| `CHEMBL233_Ki` | moleculeace | overall_test_rmse | 0.8086 ± 0.0097 | 0.7992 ± 0.0075 | -0.0093 | -0.0093 ± 0.0063 | 0/5/0 |
| `CHEMBL2034_Ki` | moleculeace | overall_test_rmse | 0.7214 ± 0.0159 | 0.7079 ± 0.0196 | -0.0135 | -0.0135 ± 0.0103 | 0/5/0 |
| `polaris/pkis2-kit-wt-cls-v2` | polaris | pr_auc | 0.6924 ± 0.0368 | 0.7174 ± 0.0130 | -0.0250 | -0.0250 ± 0.0332 | 0/5/0 |
| `polaris/pkis2-kit-wt-reg-v2` | polaris | mean_squared_error | 845.0790 ± 26.4390 | 797.1408 ± 9.4471 | -47.9381 | -47.9381 ± 32.4288 | 0/5/0 |

**Joint beats shuffle on 50/58 benchmarks** (8 shuffle-better, 0 ties); mean Δ quality = +0.6489 (polaris +1.3197, moleculeace +0.0229).

MACE aggregate (mean over 30 tasks, RMSE lower-better): joint 0.6730 vs shuffle 0.6959 → Δ quality +0.0229; cliff 0.7663 vs 0.7905; noncliff 0.6212 vs 0.6462.

## Key proxies
- **dili** (roc_auc): joint 0.9409 vs shuffle 0.8591 → Δ +0.0817, seeds 5/0/0
- **bbb** (roc_auc): joint 0.9019 vs shuffle 0.8989 → Δ +0.0031, seeds 5/0/0
- **herg** (roc_auc): joint 0.8108 vs shuffle 0.7721 → Δ +0.0387, seeds 5/0/0
- **lipo** (mean_absolute_error): joint 0.4667 vs shuffle 0.4711 → Δ +0.0044, seeds 4/1/0
- **solu-1** (pearsonr): joint 0.6757 vs shuffle 0.6381 → Δ +0.0376, seeds 5/0/0
- **pkis2-ret-wt-reg** (mean_squared_error): joint 711.3490 vs shuffle 767.9372 → Δ +56.5881, seeds 5/0/0
- **pgp** (roc_auc): joint 0.9340 vs shuffle 0.9104 → Δ +0.0236, seeds 5/0/0
- **ames** (roc_auc): joint 0.8523 vs shuffle 0.8538 → Δ -0.0015, seeds 2/3/0

## Top-5 / bottom-5 by Δ quality
Top: `polaris/pkis2-ret-wt-reg-v2` (+56.5881), `polaris/pkis2-egfr-wt-reg-v2` (+26.5999), `polaris/adme-fang-rppb-1` (+0.3580), `tdcommons/ppbr-az` (+0.2248), `polaris/adme-fang-hppb-1` (+0.1489)

Bottom: `polaris/pkis2-kit-wt-reg-v2` (-47.9381), `polaris/pkis2-kit-wt-cls-v2` (-0.0250), `CHEMBL2034_Ki` (-0.0135), `CHEMBL233_Ki` (-0.0093), `CHEMBL219_Ki` (-0.0045)

## Inflation cross-reference (joint wins vs published baselines)
A joint-vs-baseline win is *real pretraining signal* only if joint beats the shuffled arm on that benchmark; if the shuffled arm beats the baseline too, the leaderboard gain is **inflation**.

- joint beats **Chemprop** on 55/58 benchmarks; of those wins, 47 (85.5%) go to benchmarks where the joint arm also beats the shuffled arm → gated by real pretraining signal; 8 are reproduced by the shuffled-target arm → **inflation**.
- joint beats **CheMeleon** on 27/58 benchmarks; of those wins, 26 (96.3%) go to benchmarks where the joint arm also beats the shuffled arm → gated by real pretraining signal; 1 are reproduced by the shuffled-target arm → **inflation**.
