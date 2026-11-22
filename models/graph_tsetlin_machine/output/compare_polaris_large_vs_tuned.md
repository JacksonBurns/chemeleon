| benchmark | metric | untuned | tuned | delta | RF-Morgan | CheMeleon |
|---|---|---|---|---|---|---|
| `polaris/adme-fang-hclint-1` | pearsonr | 0.135 ± 0.041 | 0.203 ± 0.025 | +0.068 * | 0.5067 | 0.7182 |
| `polaris/adme-fang-hppb-1` | pearsonr | 0.138 ± 0.059 | 0.331 ± 0.027 | +0.193 * | 0.5686 | 0.7595 |
| `polaris/adme-fang-perm-1` | pearsonr | 0.404 ± 0.042 | 0.400 ± 0.020 | -0.004 | 0.6716 | 0.8045 |
| `polaris/adme-fang-rclint-1` | pearsonr | 0.149 ± 0.039 | 0.166 ± 0.007 | +0.016 * | 0.5475 | 0.7462 |
| `polaris/adme-fang-solu-1` | pearsonr | 0.314 ± 0.017 | 0.337 ± 0.008 | +0.023 * | 0.5285 | 0.6557 |
| `polaris/pkis2-egfr-wt-reg-v2` | mean_squared_error | 840.049 ± 17.582 | 834.774 ± 15.967 | -5.275 * | - | - |
| `polaris/pkis2-kit-wt-cls-v2` | pr_auc | 0.359 ± 0.028 | 0.271 ± 0.043 | -0.088 | 0.6098 | 0.6931 |
| `polaris/pkis2-kit-wt-reg-v2` | mean_squared_error | 1375.797 ± 50.207 | 1363.918 ± 27.905 | -11.879 * | - | - |
| `polaris/pkis2-ret-wt-cls-v2` | pr_auc | 0.299 ± 0.090 | 0.340 ± 0.024 | +0.041 * | 0.6852 | 0.5846 |
| `polaris/pkis2-ret-wt-reg-v2` | mean_squared_error | 1470.317 ± 9.583 | 1445.312 ± 5.652 | -25.005 * | - | - |
| `tdcommons/ames` | roc_auc | 0.679 ± 0.030 | 0.603 ± 0.058 | -0.076 | 0.8401 | 0.8471 |
| `tdcommons/bbb-martins` | roc_auc | 0.777 ± 0.019 | 0.734 ± 0.081 | -0.043 | 0.8671 | 0.8859 |
| `tdcommons/bioavailability-ma` | roc_auc | 0.487 ± 0.022 | 0.513 ± 0.012 | +0.026 * | 0.6422 | 0.5789 |
| `tdcommons/caco2-wang` | mean_absolute_error | 0.585 ± 0.002 | 0.567 ± 0.007 | -0.018 * | 0.4146 | 0.3755 |
| `tdcommons/clearance-hepatocyte-az` | spearmanr | 0.097 ± 0.017 | 0.087 ± 0.014 | -0.009 | - | - |
| `tdcommons/clearance-microsome-az` | spearmanr | 0.297 ± 0.045 | 0.322 ± 0.021 | +0.025 * | - | - |
| `tdcommons/cyp2c9-substrate-carbonmangels` | pr_auc | 0.386 ± 0.035 | 0.319 ± 0.028 | -0.067 | 0.3663 | 0.4256 |
| `tdcommons/cyp2d6-substrate-carbonmangels` | pr_auc | 0.603 ± 0.056 | 0.509 ± 0.066 | -0.094 | 0.6506 | 0.6680 |
| `tdcommons/cyp3a4-substrate-carbonmangels` | roc_auc | 0.576 ± 0.040 | 0.563 ± 0.045 | -0.014 | 0.6545 | 0.6094 |
| `tdcommons/dili` | roc_auc | 0.793 ± 0.026 | 0.753 ± 0.058 | -0.041 | 0.8753 | 0.9015 |
| `tdcommons/half-life-obach` | spearmanr | -0.007 ± 0.058 | -0.052 ± 0.050 | -0.044 | - | - |
| `tdcommons/herg` | roc_auc | 0.715 ± 0.060 | 0.609 ± 0.081 | -0.106 | 0.7895 | 0.8671 |
| `tdcommons/ld50-zhu` | mean_absolute_error | 0.733 ± 0.011 | 0.721 ± 0.004 | -0.012 * | 0.6294 | 0.5269 |
| `tdcommons/lipophilicity-astrazeneca` | mean_absolute_error | 0.947 ± 0.005 | 0.945 ± 0.002 | -0.002 * | 0.7167 | 0.4557 |
| `tdcommons/pgp-broccatelli` | roc_auc | 0.818 ± 0.027 | 0.677 ± 0.064 | -0.140 | 0.9154 | 0.9269 |
| `tdcommons/ppbr-az` | mean_absolute_error | 9.382 ± 0.098 | 9.442 ± 0.026 | +0.061 | 9.8873 | 7.8154 |
| `tdcommons/vdss-lombardo` | spearmanr | 0.187 ± 0.038 | 0.208 ± 0.003 | +0.021 * | - | - |

tuned beats untuned on 14/28 common benchmarks
