# Atom-JEPA 2D Phase G — patchb arm vs ego arm

Delta = patchb - ego, quality direction (positive = patchb better). Arms: `output/sweep_patchb_full` (patchb: recipe-B patch views) vs `output/sweep_joint_full` (ego: recipe-A ego views, phase-E leaderboard arm). 58 benchmarks x 5 seeds, identical frozen fine-tune config (`atomjepa2d_sweep_config.yaml`, 50 epochs, patience 10).

| benchmark | set | metric | patchb mean ± std | ego mean ± std | Δ quality | per-seed Δ ± popstd | seeds A/B/T |
|---|---|---|---|---|---|---|---|
| `tdcommons/bioavailability-ma` | polaris | roc_auc | 0.7283 ± 0.0204 | 0.6927 ± 0.0259 | +0.0356 * | +0.0356 ± 0.0066 | 5/0/0 |
| `polaris/pkis2-egfr-wt-reg-v2` | polaris | mean_squared_error | 432.5282 ± 11.3875 | 432.5540 ± 12.6449 | +0.0258 * | +0.0258 ± 6.2479 | 3/2/0 |
| `CHEMBL219_Ki` | moleculeace | overall_test_rmse | 0.6753 ± 0.0095 | 0.6991 ± 0.0116 | +0.0238 * | +0.0238 ± 0.0156 | 5/0/0 |
| `CHEMBL233_Ki` | moleculeace | overall_test_rmse | 0.7885 ± 0.0104 | 0.8086 ± 0.0097 | +0.0200 * | +0.0200 ± 0.0039 | 5/0/0 |
| `polaris/pkis2-kit-wt-cls-v2` | polaris | pr_auc | 0.7082 ± 0.0284 | 0.6924 ± 0.0368 | +0.0158 * | +0.0158 ± 0.0167 | 4/1/0 |
| `tdcommons/bbb-martins` | polaris | roc_auc | 0.9156 ± 0.0045 | 0.9019 ± 0.0034 | +0.0137 * | +0.0137 ± 0.0029 | 5/0/0 |
| `tdcommons/clearance-hepatocyte-az` | polaris | spearmanr | 0.4126 ± 0.0118 | 0.3990 ± 0.0103 | +0.0136 * | +0.0136 ± 0.0077 | 5/0/0 |
| `CHEMBL238_Ki` | moleculeace | overall_test_rmse | 0.6256 ± 0.0111 | 0.6378 ± 0.0102 | +0.0122 * | +0.0122 ± 0.0026 | 5/0/0 |
| `tdcommons/cyp2d6-substrate-carbonmangels` | polaris | pr_auc | 0.6696 ± 0.1346 | 0.6588 ± 0.1174 | +0.0108 * | +0.0108 ± 0.0178 | 4/1/0 |
| `tdcommons/cyp3a4-substrate-carbonmangels` | polaris | roc_auc | 0.6395 ± 0.0125 | 0.6292 ± 0.0103 | +0.0103 * | +0.0103 ± 0.0058 | 5/0/0 |
| `tdcommons/pgp-broccatelli` | polaris | roc_auc | 0.9419 ± 0.0019 | 0.9340 ± 0.0015 | +0.0078 * | +0.0078 ± 0.0006 | 5/0/0 |
| `CHEMBL239_EC50` | moleculeace | overall_test_rmse | 0.7123 ± 0.0073 | 0.7190 ± 0.0059 | +0.0067 * | +0.0067 ± 0.0059 | 4/1/0 |
| `CHEMBL237_Ki` | moleculeace | overall_test_rmse | 0.7147 ± 0.0079 | 0.7196 ± 0.0102 | +0.0049 * | +0.0049 ± 0.0076 | 4/1/0 |
| `tdcommons/ames` | polaris | roc_auc | 0.8552 ± 0.0022 | 0.8523 ± 0.0017 | +0.0029 * | +0.0029 ± 0.0012 | 5/0/0 |
| `CHEMBL214_Ki` | moleculeace | overall_test_rmse | 0.6484 ± 0.0064 | 0.6508 ± 0.0039 | +0.0023 * | +0.0023 ± 0.0039 | 4/1/0 |
| `tdcommons/caco2-wang` | polaris | mean_absolute_error | 0.4024 ± 0.0427 | 0.4017 ± 0.0309 | -0.0007 | -0.0007 ± 0.0231 | 2/3/0 |
| `CHEMBL262_Ki` | moleculeace | overall_test_rmse | 0.7059 ± 0.0102 | 0.7050 ± 0.0073 | -0.0009 | -0.0009 ± 0.0141 | 2/3/0 |
| `CHEMBL2835_Ki` | moleculeace | overall_test_rmse | 0.4294 ± 0.0222 | 0.4282 ± 0.0130 | -0.0012 | -0.0012 ± 0.0136 | 3/2/0 |
| `CHEMBL2034_Ki` | moleculeace | overall_test_rmse | 0.7249 ± 0.0191 | 0.7214 ± 0.0159 | -0.0035 | -0.0035 ± 0.0100 | 1/4/0 |
| `tdcommons/clearance-microsome-az` | polaris | spearmanr | 0.5988 ± 0.0083 | 0.6032 ± 0.0051 | -0.0043 | -0.0043 ± 0.0088 | 1/4/0 |
| `CHEMBL234_Ki` | moleculeace | overall_test_rmse | 0.6601 ± 0.0062 | 0.6555 ± 0.0106 | -0.0047 | -0.0047 ± 0.0109 | 2/3/0 |
| `CHEMBL236_Ki` | moleculeace | overall_test_rmse | 0.7396 ± 0.0092 | 0.7348 ± 0.0128 | -0.0049 | -0.0049 ± 0.0068 | 1/4/0 |
| `tdcommons/lipophilicity-astrazeneca` | polaris | mean_absolute_error | 0.4718 ± 0.0017 | 0.4667 ± 0.0061 | -0.0051 | -0.0051 ± 0.0053 | 1/4/0 |
| `CHEMBL1871_Ki` | moleculeace | overall_test_rmse | 0.6524 ± 0.0184 | 0.6458 ± 0.0116 | -0.0066 | -0.0066 ± 0.0101 | 2/3/0 |
| `tdcommons/dili` | polaris | roc_auc | 0.9315 ± 0.0092 | 0.9409 ± 0.0037 | -0.0094 | -0.0094 ± 0.0064 | 0/5/0 |
| `CHEMBL4203_Ki` | moleculeace | overall_test_rmse | 0.8962 ± 0.0177 | 0.8867 ± 0.0145 | -0.0095 | -0.0095 ± 0.0039 | 0/5/0 |
| `tdcommons/half-life-obach` | polaris | spearmanr | 0.2908 ± 0.0445 | 0.3011 ± 0.0472 | -0.0103 | -0.0103 ± 0.0295 | 3/2/0 |
| `CHEMBL204_Ki` | moleculeace | overall_test_rmse | 0.7524 ± 0.0147 | 0.7421 ± 0.0070 | -0.0104 | -0.0104 ± 0.0152 | 1/4/0 |
| `tdcommons/herg` | polaris | roc_auc | 0.7996 ± 0.0156 | 0.8108 ± 0.0138 | -0.0111 | -0.0111 ± 0.0106 | 1/4/0 |
| `CHEMBL4616_EC50` | moleculeace | overall_test_rmse | 0.6874 ± 0.0122 | 0.6748 ± 0.0102 | -0.0126 | -0.0126 ± 0.0072 | 1/4/0 |
| `polaris/adme-fang-rclint-1` | polaris | pearsonr | 0.7178 ± 0.0059 | 0.7306 ± 0.0042 | -0.0128 | -0.0128 ± 0.0089 | 0/5/0 |
| `CHEMBL235_EC50` | moleculeace | overall_test_rmse | 0.6775 ± 0.0122 | 0.6646 ± 0.0147 | -0.0129 | -0.0129 ± 0.0039 | 0/5/0 |
| `CHEMBL4792_Ki` | moleculeace | overall_test_rmse | 0.6238 ± 0.0075 | 0.6093 ± 0.0200 | -0.0144 | -0.0144 ± 0.0148 | 2/3/0 |
| `CHEMBL264_Ki` | moleculeace | overall_test_rmse | 0.6136 ± 0.0045 | 0.5988 ± 0.0069 | -0.0148 | -0.0148 ± 0.0048 | 0/5/0 |
| `CHEMBL1862_Ki` | moleculeace | overall_test_rmse | 0.7376 ± 0.0083 | 0.7225 ± 0.0094 | -0.0151 | -0.0151 ± 0.0067 | 0/5/0 |
| `polaris/adme-fang-solu-1` | polaris | pearsonr | 0.6604 ± 0.0071 | 0.6757 ± 0.0068 | -0.0153 | -0.0153 ± 0.0108 | 0/5/0 |
| `CHEMBL3979_EC50` | moleculeace | overall_test_rmse | 0.6576 ± 0.0027 | 0.6419 ± 0.0051 | -0.0157 | -0.0157 ± 0.0065 | 0/5/0 |
| `CHEMBL4005_Ki` | moleculeace | overall_test_rmse | 0.6703 ± 0.0207 | 0.6545 ± 0.0187 | -0.0158 | -0.0158 ± 0.0088 | 0/5/0 |
| `polaris/adme-fang-rppb-1` | polaris | pearsonr | 0.5736 ± 0.2615 | 0.5904 ± 0.3284 | -0.0169 | -0.0169 ± 0.4705 | 1/4/0 |
| `CHEMBL228_Ki` | moleculeace | overall_test_rmse | 0.6511 ± 0.0219 | 0.6332 ± 0.0164 | -0.0179 | -0.0179 ± 0.0071 | 0/5/0 |
| `polaris/adme-fang-perm-1` | polaris | pearsonr | 0.7887 ± 0.0026 | 0.8090 ± 0.0020 | -0.0203 | -0.0203 ± 0.0034 | 0/5/0 |
| `CHEMBL218_EC50` | moleculeace | overall_test_rmse | 0.7152 ± 0.0088 | 0.6927 ± 0.0082 | -0.0225 | -0.0225 ± 0.0100 | 0/5/0 |
| `CHEMBL244_Ki` | moleculeace | overall_test_rmse | 0.7052 ± 0.0059 | 0.6825 ± 0.0042 | -0.0227 | -0.0227 ± 0.0049 | 0/5/0 |
| `CHEMBL231_Ki` | moleculeace | overall_test_rmse | 0.7184 ± 0.0107 | 0.6933 ± 0.0083 | -0.0252 | -0.0252 ± 0.0065 | 0/5/0 |
| `polaris/adme-fang-hclint-1` | polaris | pearsonr | 0.6728 ± 0.0080 | 0.6983 ± 0.0060 | -0.0256 | -0.0256 ± 0.0094 | 0/5/0 |
| `CHEMBL2047_EC50` | moleculeace | overall_test_rmse | 0.6136 ± 0.0089 | 0.5876 ± 0.0110 | -0.0259 | -0.0259 ± 0.0046 | 0/5/0 |
| `CHEMBL2147_Ki` | moleculeace | overall_test_rmse | 0.6269 ± 0.0135 | 0.5991 ± 0.0116 | -0.0277 | -0.0277 ± 0.0117 | 0/5/0 |
| `tdcommons/ld50-zhu` | polaris | mean_absolute_error | 0.5789 ± 0.0276 | 0.5506 ± 0.0255 | -0.0282 | -0.0282 ± 0.0062 | 0/5/0 |
| `CHEMBL2971_Ki` | moleculeace | overall_test_rmse | 0.6009 ± 0.0087 | 0.5726 ± 0.0070 | -0.0283 | -0.0283 ± 0.0059 | 0/5/0 |
| `tdcommons/ppbr-az` | polaris | mean_absolute_error | 7.7235 ± 0.0892 | 7.6941 ± 0.1865 | -0.0294 | -0.0294 ± 0.1593 | 2/3/0 |
| `CHEMBL287_Ki` | moleculeace | overall_test_rmse | 0.7046 ± 0.0090 | 0.6729 ± 0.0073 | -0.0317 | -0.0317 ± 0.0061 | 0/5/0 |
| `polaris/adme-fang-hppb-1` | polaris | pearsonr | 0.6714 ± 0.0102 | 0.7080 ± 0.0154 | -0.0366 | -0.0366 ± 0.0172 | 0/5/0 |
| `CHEMBL237_EC50` | moleculeace | overall_test_rmse | 0.7788 ± 0.0135 | 0.7354 ± 0.0252 | -0.0434 | -0.0434 ± 0.0126 | 0/5/0 |
| `tdcommons/vdss-lombardo` | polaris | spearmanr | 0.4952 ± 0.0238 | 0.5404 ± 0.0075 | -0.0452 | -0.0452 ± 0.0280 | 0/5/0 |
| `tdcommons/cyp2c9-substrate-carbonmangels` | polaris | pr_auc | 0.4794 ± 0.0279 | 0.5376 ± 0.0149 | -0.0582 | -0.0582 ± 0.0234 | 0/5/0 |
| `polaris/pkis2-ret-wt-cls-v2` | polaris | pr_auc | 0.6604 ± 0.0663 | 0.7932 ± 0.0368 | -0.1328 | -0.1328 ± 0.0437 | 0/5/0 |
| `polaris/pkis2-kit-wt-reg-v2` | polaris | mean_squared_error | 949.4501 ± 25.4156 | 845.0790 ± 26.4390 | -104.3711 | -104.3711 ± 18.3556 | 0/5/0 |
| `polaris/pkis2-ret-wt-reg-v2` | polaris | mean_squared_error | 818.6898 ± 97.9308 | 711.3490 ± 56.0125 | -107.3407 | -107.3407 ± 46.8824 | 0/5/0 |

**patchb beats ego on 15/58 benchmarks** (43 ego-better, 0 ties); mean Δ quality = -3.6613 (polaris -7.5728, moleculeace -0.0106); mean rank patchb 1.741 vs ego 1.259.

MACE aggregate (mean over 30 tasks, RMSE lower-better): patchb **0.6836** vs ego **0.6730** → Δ quality -0.0106; cliff 0.7809 vs 0.7663 (-0.0146); noncliff 0.6307 vs 0.6212 (-0.0094). Published: CheMeleon 0.6681, Chemprop 0.8272.

## Win/tie/loss vs published baselines (patchb arm)
| baseline | set | win | tie | loss | n |
|---|---|---|---|---|---|
| CheMeleon | polaris | 12 | 0 | 16 | 28 |
| CheMeleon | moleculeace | 9 | 0 | 21 | 30 |
| CheMeleon | overall | 21 | 0 | 37 | 58 |
| Chemprop | polaris | 25 | 0 | 3 | 28 |
| Chemprop | moleculeace | 30 | 0 | 0 | 30 |
| Chemprop | overall | 55 | 0 | 3 | 58 |

## Win/tie/loss vs published baselines (ego arm, reference)
| baseline | set | win | tie | loss | n |
|---|---|---|---|---|---|
| CheMeleon | polaris | 13 | 0 | 15 | 28 |
| CheMeleon | moleculeace | 14 | 0 | 16 | 30 |
| CheMeleon | overall | 27 | 0 | 31 | 58 |
| Chemprop | polaris | 25 | 0 | 3 | 28 |
| Chemprop | moleculeace | 30 | 0 | 0 | 30 |
| Chemprop | overall | 55 | 0 | 3 | 58 |

## Key proxies
| proxy | metric | patchb | ego | Δ quality | seeds A/B/T |
|---|---|---|---|---|---|
| dili (`tdcommons/dili`) | roc_auc | 0.9315 | 0.9409 | -0.0094 | 0/5/0 |
| bbb (`tdcommons/bbb-martins`) | roc_auc | 0.9156 | 0.9019 | +0.0137 | 5/0/0 |
| herg (`tdcommons/herg`) | roc_auc | 0.7996 | 0.8108 | -0.0111 | 1/4/0 |
| lipo (`tdcommons/lipophilicity-astrazeneca`) | mean_absolute_error | 0.4718 | 0.4667 | -0.0051 | 1/4/0 |
| solu-1 (`polaris/adme-fang-solu-1`) | pearsonr | 0.6604 | 0.6757 | -0.0153 | 0/5/0 |
| pkis2-ret-wt-reg (`polaris/pkis2-ret-wt-reg-v2`) | mean_squared_error | 818.6898 | 711.3490 | -107.3407 | 0/5/0 |
| pkis2-kit-wt-reg (`polaris/pkis2-kit-wt-reg-v2`) | mean_squared_error | 949.4501 | 845.0790 | -104.3711 | 0/5/0 |
| pgp (`tdcommons/pgp-broccatelli`) | roc_auc | 0.9419 | 0.9340 | +0.0078 | 5/0/0 |
| ames (`tdcommons/ames`) | roc_auc | 0.8552 | 0.8523 | +0.0029 | 5/0/0 |

## Top-5 / bottom-5 by Δ quality
Top: `tdcommons/bioavailability-ma` (+0.0356), `polaris/pkis2-egfr-wt-reg-v2` (+0.0258), `CHEMBL219_Ki` (+0.0238), `CHEMBL233_Ki` (+0.0200), `polaris/pkis2-kit-wt-cls-v2` (+0.0158)

Bottom: `polaris/pkis2-ret-wt-reg-v2` (-107.3407), `polaris/pkis2-kit-wt-reg-v2` (-104.3711), `polaris/pkis2-ret-wt-cls-v2` (-0.1328), `tdcommons/cyp2c9-substrate-carbonmangels` (-0.0582), `tdcommons/vdss-lombardo` (-0.0452)

## Verdict

**The full-scale evidence INVERTS the mini shoot-out (patches > ego at 20k steps; ego > patches at 684k).**
The ego arm (recipe-A joint views) beats the patch arm on **43/58 benchmarks** (patchb 15/58, 0 ties;
27 of the 43 unanimous 5/5 seeds; patchb's 15 wins include 9 unanimous), mean rank 1.2586 vs 1.7414, mean Δ quality −3.66 (polaris −7.57 —
pkis2-reg scale: ret −107.3 MSE, kit −104.3 MSE, both 0/5 seeds; moleculeace −0.0106 RMSE). Aggregate
quality: MACE overall patchb **0.6836** vs ego **0.6730** (cliff 0.7809 vs 0.7663; noncliff 0.6307 vs
0.6212 — the ego arm's cliff advantage over CheMeleon 0.7733 survives, the patch arm's does not:
0.7809 > 0.7733). Baselines: patchb 55W/3L vs Chemprop — identical to ego — but 21W/37L vs CheMeleon
vs ego's 27W/31L: the patch arm is strictly dominated by the ego arm on the leaderboard.
Where the mini budget favored patch views (minib mean rank 1.60 vs mini_jointA 3.20) the 34×-larger
budget favors ego views; the patchb mid-run RankMe compression (262.1@300k → 196.9@564k → 218.5@684k,
vs joint 241.0@684k) is consistent with a representation-collapse penalty that the 5-proxy ckpt-axis
pass (seed 42, 20 epochs) did not resolve — the pass is the arbiter, and it says ego wins.
Shuffle-target patchb pretrain (step 4, launched 2026-11-28) is the pending rigor control: it will
tell how much of the patch arm's 55 Chemprop wins is recipe and how much is pretraining signal.
