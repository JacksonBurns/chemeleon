| benchmark | type | metric | single (large) | two-stage | delta | 2s>ctrl | RF-Morgan | CheMeleon |
|---|---|---|---|---|---|---|---|---|
| `polaris/adme-fang-hclint-1` | reg | pearsonr | 0.203 ± 0.025 | 0.259 ± 0.027 | +0.057* | 0.119 PASS | 0.507 | 0.718 |
| `polaris/adme-fang-hppb-1` | reg | pearsonr | 0.331 ± 0.027 | 0.570 ± 0.088 | +0.239* | 0.208 PASS | 0.569 | 0.760 |
| `polaris/adme-fang-perm-1` | reg | pearsonr | 0.400 ± 0.020 | 0.480 ± 0.036 | +0.080* | 0.025 PASS | 0.672 | 0.804 |
| `polaris/adme-fang-rclint-1` | reg | pearsonr | 0.166 ± 0.007 | 0.231 ± 0.032 | +0.065* | -0.019 PASS | 0.548 | 0.746 |
| `polaris/adme-fang-rppb-1` | reg | pearsonr | -0.249 ± 0.055 | 0.450 ± 0.086 | +0.699* | 0.053 PASS | 0.699 | 0.788 |
| `polaris/adme-fang-solu-1` | reg | pearsonr | 0.337 ± 0.008 | 0.319 ± 0.015 | -0.018 | 0.111 PASS | 0.529 | 0.656 |
| `polaris/pkis2-egfr-wt-reg-v2` | reg | mean_squared_error | 834.774 ± 15.967 | 740.619 ± 28.868 | -94.155* | 880.883 PASS | 464.028 | 475.795 |
| `polaris/pkis2-kit-wt-cls-v2` | cls | pr_auc | 0.271 ± 0.043 | 0.352 ± 0.060 | +0.081* | 0.285 PASS | 0.610 | 0.693 |
| `polaris/pkis2-kit-wt-reg-v2` | reg | mean_squared_error | 1363.918 ± 27.905 | 1336.369 ± 49.510 | -27.549* | 1359.559 PASS | 903.943 | 799.941 |
| `polaris/pkis2-ret-wt-cls-v2` | cls | pr_auc | 0.340 ± 0.024 | 0.428 ± 0.033 | +0.087* | 0.211 PASS | 0.685 | 0.585 |
| `polaris/pkis2-ret-wt-reg-v2` | reg | mean_squared_error | 1445.312 ± 5.652 | 985.172 ± 61.556 | -460.139* | 1461.529 PASS | 682.185 | 637.808 |
| `tdcommons/ames` | cls | roc_auc | 0.603 ± 0.058 | 0.712 ± 0.007 | +0.109* | 0.516 PASS | 0.840 | 0.847 |
| `tdcommons/bbb-martins` | cls | roc_auc | 0.734 ± 0.081 | 0.863 ± 0.006 | +0.128* | 0.585 PASS | 0.867 | 0.886 |
| `tdcommons/bioavailability-ma` | cls | roc_auc | 0.513 ± 0.012 | 0.652 ± 0.031 | +0.139* | 0.518 PASS | 0.642 | 0.579 |
| `tdcommons/caco2-wang` | reg | mean_absolute_error | 0.567 ± 0.007 | 0.531 ± 0.038 | -0.036* | 0.534 PASS | 0.415 | 0.376 |
| `tdcommons/clearance-hepatocyte-az` | reg | spearmanr | 0.087 ± 0.014 | 0.235 ± 0.024 | +0.148* | -0.063 PASS | 0.264 | 0.381 |
| `tdcommons/clearance-microsome-az` | reg | spearmanr | 0.322 ± 0.021 | 0.257 ± 0.015 | -0.065 | 0.180 PASS | 0.438 | 0.603 |
| `tdcommons/cyp2c9-substrate-carbonmangels` | cls | pr_auc | 0.319 ± 0.028 | 0.342 ± 0.009 | +0.022* | 0.307 PASS | 0.366 | 0.426 |
| `tdcommons/cyp2d6-substrate-carbonmangels` | cls | pr_auc | 0.509 ± 0.066 | 0.573 ± 0.031 | +0.064* | 0.341 PASS | 0.651 | 0.668 |
| `tdcommons/cyp3a4-substrate-carbonmangels` | cls | roc_auc | 0.563 ± 0.045 | 0.582 ± 0.046 | +0.019* | 0.464 PASS | 0.654 | 0.609 |
| `tdcommons/dili` | cls | roc_auc | 0.753 ± 0.058 | 0.822 ± 0.024 | +0.069* | 0.467 PASS | 0.875 | 0.901 |
| `tdcommons/half-life-obach` | reg | spearmanr | -0.052 ± 0.050 | 0.156 ± 0.112 | +0.208* | -0.096 PASS | 0.306 | 0.325 |
| `tdcommons/herg` | cls | roc_auc | 0.609 ± 0.081 | 0.727 ± 0.027 | +0.118* | 0.514 PASS | 0.789 | 0.867 |
| `tdcommons/ld50-zhu` | reg | mean_absolute_error | 0.721 ± 0.004 | 0.695 ± 0.017 | -0.026* | 0.817 PASS | 0.629 | 0.527 |
| `tdcommons/lipophilicity-astrazeneca` | reg | mean_absolute_error | 0.945 ± 0.002 | 0.935 ± 0.009 | -0.010* | 1.006 PASS | 0.717 | 0.456 |
| `tdcommons/pgp-broccatelli` | cls | roc_auc | 0.677 ± 0.064 | 0.749 ± 0.011 | +0.071* | 0.465 PASS | 0.915 | 0.927 |
| `tdcommons/ppbr-az` | reg | mean_absolute_error | 9.442 ± 0.026 | 10.867 ± 0.333 | +1.424 | 11.786 PASS | 9.887 | 7.815 |
| `tdcommons/vdss-lombardo` | reg | spearmanr | 0.208 ± 0.003 | 0.332 ± 0.130 | +0.125* | 0.274 PASS | 0.512 | 0.546 |

TOTAL 28: two-stage beats single on 25 (11 cls / 14 reg), ties 0, losses 3
shuffled-stage2 control: two-stage beats control on 28/28 scored benchmarks

Top movers (relative |delta|):
  tdcommons/half-life-obach                     -0.052 -> 0.156 (WIN 402.6%)
  polaris/adme-fang-rppb-1                      -0.249 -> 0.450 (WIN 280.5%)
  tdcommons/clearance-hepatocyte-az             0.087 -> 0.235 (WIN 169.4%)
  polaris/adme-fang-hppb-1                      0.331 -> 0.570 (WIN 72.3%)
  tdcommons/vdss-lombardo                       0.208 -> 0.332 (WIN 60.1%)
  polaris/adme-fang-rclint-1                    0.166 -> 0.231 (WIN 39.1%)
  polaris/pkis2-ret-wt-reg-v2                   1445.312 -> 985.172 (WIN 31.8%)
  polaris/pkis2-kit-wt-cls-v2                   0.271 -> 0.352 (WIN 29.9%)

