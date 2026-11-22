| benchmark | metric | untuned | tuned | delta | RF-Morgan | CheMeleon |
|---|---|---|---|---|---|---|
| `polaris/adme-fang-hclint-1` | pearsonr | 0.111 ± 0.024 | 0.203 ± 0.025 | +0.091 * | 0.5067 | 0.7182 |
| `polaris/adme-fang-hppb-1` | pearsonr | 0.204 ± 0.065 | 0.331 ± 0.027 | +0.127 * | 0.5686 | 0.7595 |
| `polaris/adme-fang-perm-1` | pearsonr | 0.425 ± 0.029 | 0.400 ± 0.020 | -0.025 | 0.6716 | 0.8045 |
| `polaris/adme-fang-rclint-1` | pearsonr | 0.166 ± 0.032 | 0.166 ± 0.007 | -0.000 | 0.5475 | 0.7462 |
| `polaris/adme-fang-rppb-1` | spearmanr | -0.208 ± 0.000 | -0.249 ± 0.055 | -0.041 | - | - |
| `polaris/adme-fang-solu-1` | pearsonr | 0.301 ± 0.017 | 0.337 ± 0.008 | +0.036 * | 0.5285 | 0.6557 |
| `polaris/pkis2-kit-wt-cls-v2` | pr_auc | 0.381 ± 0.063 | 0.271 ± 0.043 | -0.110 | 0.6098 | 0.6931 |
| `polaris/pkis2-ret-wt-cls-v2` | pr_auc | 0.457 ± 0.094 | 0.340 ± 0.024 | -0.116 | 0.6852 | 0.5846 |
| `tdcommons/ames` | roc_auc | 0.596 ± 0.055 | 0.603 ± 0.058 | +0.007 * | 0.8401 | 0.8471 |
| `tdcommons/bbb-martins` | roc_auc | 0.783 ± 0.024 | 0.734 ± 0.081 | -0.049 | 0.8671 | 0.8859 |
| `tdcommons/bioavailability-ma` | roc_auc | 0.551 ± 0.047 | 0.513 ± 0.012 | -0.038 | 0.6422 | 0.5789 |
| `tdcommons/caco2-wang` | mean_absolute_error | 0.586 ± 0.000 | 0.567 ± 0.007 | -0.019 * | 0.4146 | 0.3755 |
| `tdcommons/clearance-hepatocyte-az` | spearmanr | 0.025 ± 0.059 | 0.087 ± 0.014 | +0.062 * | - | - |
| `tdcommons/clearance-microsome-az` | spearmanr | 0.385 ± 0.043 | 0.322 ± 0.021 | -0.063 | - | - |
| `tdcommons/cyp2c9-substrate-carbonmangels` | pr_auc | 0.336 ± 0.019 | 0.319 ± 0.028 | -0.017 | 0.3663 | 0.4256 |
| `tdcommons/cyp2d6-substrate-carbonmangels` | pr_auc | 0.583 ± 0.031 | 0.509 ± 0.066 | -0.073 | 0.6506 | 0.6680 |
| `tdcommons/cyp3a4-substrate-carbonmangels` | roc_auc | 0.572 ± 0.014 | 0.563 ± 0.045 | -0.009 | 0.6545 | 0.6094 |
| `tdcommons/dili` | roc_auc | 0.732 ± 0.074 | 0.753 ± 0.058 | +0.020 * | 0.8753 | 0.9015 |
| `tdcommons/half-life-obach` | spearmanr | 0.042 ± 0.044 | -0.052 ± 0.050 | -0.094 | - | - |
| `tdcommons/herg` | roc_auc | 0.591 ± 0.053 | 0.609 ± 0.081 | +0.018 * | 0.7895 | 0.8671 |
| `tdcommons/ld50-zhu` | mean_absolute_error | 0.742 ± 0.005 | 0.721 ± 0.004 | -0.021 * | 0.6294 | 0.5269 |
| `tdcommons/lipophilicity-astrazeneca` | mean_absolute_error | 0.949 ± 0.004 | 0.945 ± 0.002 | -0.004 * | 0.7167 | 0.4557 |
| `tdcommons/pgp-broccatelli` | roc_auc | 0.751 ± 0.054 | 0.677 ± 0.064 | -0.074 | 0.9154 | 0.9269 |
| `tdcommons/ppbr-az` | mean_absolute_error | 9.641 ± 0.136 | 9.442 ± 0.026 | -0.199 * | 9.8873 | 7.8154 |
| `tdcommons/vdss-lombardo` | spearmanr | 0.188 ± 0.029 | 0.208 ± 0.003 | +0.019 * | - | - |

tuned beats untuned on 12/25 common benchmarks
tuned-only (new canonical) benchmarks: ['polaris/pkis2-egfr-wt-reg-v2', 'polaris/pkis2-kit-wt-reg-v2', 'polaris/pkis2-ret-wt-reg-v2']
