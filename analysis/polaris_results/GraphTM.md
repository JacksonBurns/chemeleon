# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21T14:14:20.370486
## Random Seed 42

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            |  0.070336 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           |  0.001268 |
|  2 | test       | LOG_HLM_CLint  | explained_var       |  0.004945 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.408812 |
|  4 | test       | LOG_HLM_CLint  | r2                  | -0.052528 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.532545 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HPPB       | pearsonr            |  0.119783 |
|  1 | test       | LOG_HPPB       | spearmanr           |  0.101913 |
|  2 | test       | LOG_HPPB       | explained_var       |  0.005978 |
|  3 | test       | LOG_HPPB       | mean_squared_error  |  0.619621 |
|  4 | test       | LOG_HPPB       | r2                  | -0.023087 |
|  5 | test       | LOG_HPPB       | mean_absolute_error |  0.681569 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.443212 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.454447 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.195893 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.421275 |
|  4 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.149615 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.492246 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.169176 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.163959 |
|  2 | test       | LOG_RLM_CLint  | explained_var       | 0.025859 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.552280 |
|  4 | test       | LOG_RLM_CLint  | r2                  | 0.021722 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.619721 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | nan        |
|  1 | test       | LOG_RPPB       | spearmanr           | nan        |
|  2 | test       | LOG_RPPB       | explained_var       |   0.000000 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |   0.917006 |
|  4 | test       | LOG_RPPB       | r2                  |  -0.032104 |
|  5 | test       | LOG_RPPB       | mean_absolute_error |   0.820159 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            |  0.304245 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           |  0.323096 |
|  2 | test       | LOG_SOLUBILITY | explained_var       |  0.089929 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  |  0.553980 |
|  4 | test       | LOG_SOLUBILITY | r2                  | -0.021766 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error |  0.457164 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 862.531747 |
|  1 | test       | EGFR           | spearmanr           |  -0.040996 |
|  2 | test       | EGFR           | explained_var       |   0.000695 |
|  3 | test       | EGFR           | pearsonr            |   0.077828 |
|  4 | test       | EGFR           | r2                  |  -0.070446 |
|  5 | test       | EGFR           | mean_absolute_error |  20.932710 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.333501 |
|  1 | test       | CLS_KIT        | roc_auc     | 0.687863 |
|  2 | test       | CLS_KIT        | mcc         | 0.262582 |
|  3 | test       | CLS_KIT        | accuracy    | 0.629310 |
|  4 | test       | CLS_KIT        | f1          | 0.426667 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.216709 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1350.766077 |
|  1 | test       | KIT            | spearmanr           |    0.294903 |
|  2 | test       | KIT            | explained_var       |    0.055129 |
|  3 | test       | KIT            | pearsonr            |    0.245767 |
|  4 | test       | KIT            | r2                  |   -0.119403 |
|  5 | test       | KIT            | mean_absolute_error |   28.007622 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.250187 |
|  1 | test       | CLS_RET        | roc_auc     | 0.568077 |
|  2 | test       | CLS_RET        | mcc         | 0.000000 |
|  3 | test       | CLS_RET        | accuracy    | 0.839623 |
|  4 | test       | CLS_RET        | f1          | 0.000000 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1453.827310 |
|  1 | test       | RET            | spearmanr           |    0.359749 |
|  2 | test       | RET            | explained_var       |    0.108140 |
|  3 | test       | RET            | pearsonr            |    0.424584 |
|  4 | test       | RET            | r2                  |   -0.224373 |
|  5 | test       | RET            | mean_absolute_error |   26.182138 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.715810 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.768781 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.514134 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.585591 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.088070 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.273273 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.376234 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.547337 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.545208 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.829783 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | -0.045189 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.718409 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.737660 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.954688 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.795388 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.428488 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.204632 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.0703357884767065,
    "polaris/adme-fang-hppb-1": 0.11978277746039581,
    "polaris/adme-fang-perm-1": 0.4432123041912637,
    "polaris/adme-fang-rclint-1": 0.16917615469671593,
    "polaris/adme-fang-solu-1": 0.3042449031818111,
    "polaris/pkis2-egfr-wt-reg-v2": 862.531747270898,
    "polaris/pkis2-kit-wt-cls-v2": 0.3335013831900559,
    "polaris/pkis2-kit-wt-reg-v2": 1350.7660772873714,
    "polaris/pkis2-ret-wt-cls-v2": 0.250186956646503,
    "polaris/pkis2-ret-wt-reg-v2": 1453.8273101022382,
    "tdcommons/ames": 0.715809982572598,
    "tdcommons/bbb-martins": 0.7687812695434646,
    "tdcommons/bioavailability-ma": 0.5141336880611906,
    "tdcommons/caco2-wang": 0.5855907005494505,
    "tdcommons/clearance-hepatocyte-az": 0.08806956183313229,
    "tdcommons/clearance-microsome-az": 0.273273155861346,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.3762336532551106,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.5473367160922618,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.5452079566003616,
    "tdcommons/dili": 0.8297826086956522,
    "tdcommons/half-life-obach": -0.04518910549453044,
    "tdcommons/herg": 0.7184094256259205,
    "tdcommons/ld50-zhu": 0.7376596541233635,
    "tdcommons/lipophilicity-astrazeneca": 0.9546882812358456,
    "tdcommons/pgp-broccatelli": 0.795387896560917,
    "tdcommons/ppbr-az": 9.428487887337969,
    "tdcommons/vdss-lombardo": 0.20463247166110618,
}
```

## Random Seed 117

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            |  0.170295 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           |  0.159515 |
|  2 | test       | LOG_HLM_CLint  | explained_var       |  0.028944 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.398889 |
|  4 | test       | LOG_HLM_CLint  | r2                  | -0.026978 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.522215 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HPPB       | pearsonr            |  0.137509 |
|  1 | test       | LOG_HPPB       | spearmanr           |  0.178085 |
|  2 | test       | LOG_HPPB       | explained_var       | -0.002993 |
|  3 | test       | LOG_HPPB       | mean_squared_error  |  0.627631 |
|  4 | test       | LOG_HPPB       | r2                  | -0.036312 |
|  5 | test       | LOG_HPPB       | mean_absolute_error |  0.690619 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.329379 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.345867 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.108206 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.467550 |
|  4 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.056202 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.522470 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.150965 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.150165 |
|  2 | test       | LOG_RLM_CLint  | explained_var       | 0.019411 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.555959 |
|  4 | test       | LOG_RLM_CLint  | r2                  | 0.015206 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.621586 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | nan        |
|  1 | test       | LOG_RPPB       | spearmanr           | nan        |
|  2 | test       | LOG_RPPB       | explained_var       |   0.000000 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |   0.917006 |
|  4 | test       | LOG_RPPB       | r2                  |  -0.032104 |
|  5 | test       | LOG_RPPB       | mean_absolute_error |   0.820159 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            |  0.316926 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           |  0.349881 |
|  2 | test       | LOG_SOLUBILITY | explained_var       |  0.096747 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  |  0.547259 |
|  4 | test       | LOG_SOLUBILITY | r2                  | -0.009370 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error |  0.455477 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 818.996141 |
|  1 | test       | EGFR           | spearmanr           |   0.049610 |
|  2 | test       | EGFR           | explained_var       |   0.035018 |
|  3 | test       | EGFR           | pearsonr            |   0.210814 |
|  4 | test       | EGFR           | r2                  |  -0.016416 |
|  5 | test       | EGFR           | mean_absolute_error |  20.393496 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.331752 |
|  1 | test       | CLS_KIT        | roc_auc     | 0.675048 |
|  2 | test       | CLS_KIT        | mcc         | 0.102306 |
|  3 | test       | CLS_KIT        | accuracy    | 0.603448 |
|  4 | test       | CLS_KIT        | f1          | 0.323529 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.090041 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1329.829819 |
|  1 | test       | KIT            | spearmanr           |    0.300424 |
|  2 | test       | KIT            | explained_var       |    0.059952 |
|  3 | test       | KIT            | pearsonr            |    0.259661 |
|  4 | test       | KIT            | r2                  |   -0.102053 |
|  5 | test       | KIT            | mean_absolute_error |   27.888763 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |     Score |
|---:|:-----------|:---------------|:------------|----------:|
|  0 | test       | CLS_RET        | pr_auc      |  0.190535 |
|  1 | test       | CLS_RET        | roc_auc     |  0.566755 |
|  2 | test       | CLS_RET        | mcc         | -0.074588 |
|  3 | test       | CLS_RET        | accuracy    |  0.811321 |
|  4 | test       | CLS_RET        | f1          |  0.000000 |
|  5 | test       | CLS_RET        | cohen_kappa | -0.050545 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1465.391695 |
|  1 | test       | RET            | spearmanr           |    0.319311 |
|  2 | test       | RET            | explained_var       |    0.105074 |
|  3 | test       | RET            | pearsonr            |    0.465385 |
|  4 | test       | RET            | r2                  |   -0.234113 |
|  5 | test       | RET            | mean_absolute_error |   26.387486 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.687652 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.777205 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.477220 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.585591 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.103173 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.272171 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.354175 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.548140 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.572559 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.779565 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.081106 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.773638 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.727568 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.941288 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.836544 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.511673 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.222121 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.1702946709781954,
    "polaris/adme-fang-hppb-1": 0.13750949417522704,
    "polaris/adme-fang-perm-1": 0.3293785177962599,
    "polaris/adme-fang-rclint-1": 0.15096475456311984,
    "polaris/adme-fang-solu-1": 0.3169256481238145,
    "polaris/pkis2-egfr-wt-reg-v2": 818.9961409559551,
    "polaris/pkis2-kit-wt-cls-v2": 0.33175227516931394,
    "polaris/pkis2-kit-wt-reg-v2": 1329.8298187587052,
    "polaris/pkis2-ret-wt-cls-v2": 0.19053541882381717,
    "polaris/pkis2-ret-wt-reg-v2": 1465.3916951984459,
    "tdcommons/ames": 0.6876520002349762,
    "tdcommons/bbb-martins": 0.7772045028142588,
    "tdcommons/bioavailability-ma": 0.4772198204190222,
    "tdcommons/caco2-wang": 0.5855907005494505,
    "tdcommons/clearance-hepatocyte-az": 0.10317267930516319,
    "tdcommons/clearance-microsome-az": 0.272170965758252,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.35417487399073366,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.5481400428765785,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.5725587703435805,
    "tdcommons/dili": 0.7795652173913042,
    "tdcommons/half-life-obach": 0.08110575851467902,
    "tdcommons/herg": 0.7736377025036819,
    "tdcommons/ld50-zhu": 0.7275684903322733,
    "tdcommons/lipophilicity-astrazeneca": 0.9412882698580405,
    "tdcommons/pgp-broccatelli": 0.8365435883764328,
    "tdcommons/ppbr-az": 9.51167304391028,
    "tdcommons/vdss-lombardo": 0.22212064811316312,
}
```

## Random Seed 709

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            |  0.187202 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           |  0.169529 |
|  2 | test       | LOG_HLM_CLint  | explained_var       |  0.032414 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.401387 |
|  4 | test       | LOG_HLM_CLint  | r2                  | -0.033411 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.524991 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HPPB       | pearsonr            |  0.040520 |
|  1 | test       | LOG_HPPB       | spearmanr           |  0.043571 |
|  2 | test       | LOG_HPPB       | explained_var       | -0.030440 |
|  3 | test       | LOG_HPPB       | mean_squared_error  |  0.640227 |
|  4 | test       | LOG_HPPB       | r2                  | -0.057111 |
|  5 | test       | LOG_HPPB       | mean_absolute_error |  0.687541 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.388319 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.414368 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.150154 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.443174 |
|  4 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.105409 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.512993 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.196144 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.195137 |
|  2 | test       | LOG_RLM_CLint  | explained_var       | 0.034979 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.546426 |
|  4 | test       | LOG_RLM_CLint  | r2                  | 0.032092 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.619656 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | nan        |
|  1 | test       | LOG_RPPB       | spearmanr           | nan        |
|  2 | test       | LOG_RPPB       | explained_var       |   0.000000 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |   0.917006 |
|  4 | test       | LOG_RPPB       | r2                  |  -0.032104 |
|  5 | test       | LOG_RPPB       | mean_absolute_error |   0.820159 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            |  0.288243 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           |  0.221173 |
|  2 | test       | LOG_SOLUBILITY | explained_var       |  0.073041 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  |  0.571296 |
|  4 | test       | LOG_SOLUBILITY | r2                  | -0.053705 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error |  0.458895 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 837.330575 |
|  1 | test       | EGFR           | spearmanr           |  -0.050956 |
|  2 | test       | EGFR           | explained_var       |   0.018317 |
|  3 | test       | EGFR           | pearsonr            |   0.135451 |
|  4 | test       | EGFR           | r2                  |  -0.039170 |
|  5 | test       | EGFR           | mean_absolute_error |  20.628129 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.362595 |
|  1 | test       | CLS_KIT        | roc_auc     | 0.746373 |
|  2 | test       | CLS_KIT        | mcc         | 0.000000 |
|  3 | test       | CLS_KIT        | accuracy    | 0.810345 |
|  4 | test       | CLS_KIT        | f1          | 0.000000 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.000000 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1398.989888 |
|  1 | test       | KIT            | spearmanr           |    0.203908 |
|  2 | test       | KIT            | explained_var       |   -0.038074 |
|  3 | test       | KIT            | pearsonr            |    0.129393 |
|  4 | test       | KIT            | r2                  |   -0.159367 |
|  5 | test       | KIT            | mean_absolute_error |   28.418360 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.450566 |
|  1 | test       | CLS_RET        | roc_auc     | 0.723728 |
|  2 | test       | CLS_RET        | mcc         | 0.223293 |
|  3 | test       | CLS_RET        | accuracy    | 0.849057 |
|  4 | test       | CLS_RET        | f1          | 0.111111 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.094984 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1477.715736 |
|  1 | test       | RET            | spearmanr           |    0.332692 |
|  2 | test       | RET            | explained_var       |    0.095164 |
|  3 | test       | RET            | pearsonr            |    0.432665 |
|  4 | test       | RET            | r2                  |   -0.244492 |
|  5 | test       | RET            | mean_absolute_error |   26.391238 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.663178 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.780820 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.457599 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.585591 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.095056 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.361056 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.439973 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.623899 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.607708 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.796957 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | -0.006587 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.762739 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.749519 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.951034 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.780725 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.428583 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |   Score |
|---:|:-----------|:---------------|:----------|--------:|
|  0 | test       | Y              | spearmanr |     nan |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.18720213146935963,
    "polaris/adme-fang-hppb-1": 0.0405200519148728,
    "polaris/adme-fang-perm-1": 0.388319041437148,
    "polaris/adme-fang-rclint-1": 0.19614424794704038,
    "polaris/adme-fang-solu-1": 0.2882434393392904,
    "polaris/pkis2-egfr-wt-reg-v2": 837.330575447026,
    "polaris/pkis2-kit-wt-cls-v2": 0.362594599783701,
    "polaris/pkis2-kit-wt-reg-v2": 1398.9898881979811,
    "polaris/pkis2-ret-wt-cls-v2": 0.450565955606723,
    "polaris/pkis2-ret-wt-reg-v2": 1477.715736413575,
    "tdcommons/ames": 0.6631782490356184,
    "tdcommons/bbb-martins": 0.7808200437773608,
    "tdcommons/bioavailability-ma": 0.45759893581642835,
    "tdcommons/caco2-wang": 0.5855907005494505,
    "tdcommons/clearance-hepatocyte-az": 0.09505599680900091,
    "tdcommons/clearance-microsome-az": 0.36105598154871943,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.439972839175201,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.6238994714379332,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6077079566003617,
    "tdcommons/dili": 0.7969565217391305,
    "tdcommons/half-life-obach": -0.006587492574237602,
    "tdcommons/herg": 0.7627393225331369,
    "tdcommons/ld50-zhu": 0.7495189949155826,
    "tdcommons/lipophilicity-astrazeneca": 0.9510335445983439,
    "tdcommons/pgp-broccatelli": 0.7807251399626766,
    "tdcommons/ppbr-az": 9.428583305685837,
}
```

## Random Seed 1701

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            |  0.120282 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           |  0.106530 |
|  2 | test       | LOG_HLM_CLint  | explained_var       |  0.014277 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.406263 |
|  4 | test       | LOG_HLM_CLint  | r2                  | -0.045965 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.528840 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HPPB       | pearsonr            |  0.212520 |
|  1 | test       | LOG_HPPB       | spearmanr           |  0.270217 |
|  2 | test       | LOG_HPPB       | explained_var       |  0.030580 |
|  3 | test       | LOG_HPPB       | mean_squared_error  |  0.611862 |
|  4 | test       | LOG_HPPB       | r2                  | -0.010276 |
|  5 | test       | LOG_HPPB       | mean_absolute_error |  0.665960 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.425505 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.440647 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.179079 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.433532 |
|  4 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.124872 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.500178 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            |  0.079382 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           |  0.077475 |
|  2 | test       | LOG_RLM_CLint  | explained_var       |  0.001206 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  |  0.567453 |
|  4 | test       | LOG_RLM_CLint  | r2                  | -0.005154 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error |  0.629369 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | nan        |
|  1 | test       | LOG_RPPB       | spearmanr           | nan        |
|  2 | test       | LOG_RPPB       | explained_var       |   0.000000 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |   0.917006 |
|  4 | test       | LOG_RPPB       | r2                  |  -0.032104 |
|  5 | test       | LOG_RPPB       | mean_absolute_error |   0.820159 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            |  0.338860 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           |  0.305482 |
|  2 | test       | LOG_SOLUBILITY | explained_var       |  0.104796 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  |  0.546945 |
|  4 | test       | LOG_SOLUBILITY | r2                  | -0.008792 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error |  0.451198 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 823.536087 |
|  1 | test       | EGFR           | spearmanr           |   0.025674 |
|  2 | test       | EGFR           | explained_var       |   0.013757 |
|  3 | test       | EGFR           | pearsonr            |   0.131567 |
|  4 | test       | EGFR           | r2                  |  -0.022051 |
|  5 | test       | EGFR           | mean_absolute_error |  21.036271 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.358116 |
|  1 | test       | CLS_KIT        | roc_auc     | 0.729449 |
|  2 | test       | CLS_KIT        | mcc         | 0.206776 |
|  3 | test       | CLS_KIT        | accuracy    | 0.784483 |
|  4 | test       | CLS_KIT        | f1          | 0.324324 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.201542 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1335.733399 |
|  1 | test       | KIT            | spearmanr           |    0.251335 |
|  2 | test       | KIT            | explained_var       |    0.007964 |
|  3 | test       | KIT            | pearsonr            |    0.212552 |
|  4 | test       | KIT            | r2                  |   -0.106945 |
|  5 | test       | KIT            | mean_absolute_error |   27.898814 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.340556 |
|  1 | test       | CLS_RET        | roc_auc     | 0.639128 |
|  2 | test       | CLS_RET        | mcc         | 0.128346 |
|  3 | test       | CLS_RET        | accuracy    | 0.839623 |
|  4 | test       | CLS_RET        | f1          | 0.105263 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.073998 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1475.085808 |
|  1 | test       | RET            | spearmanr           |    0.330870 |
|  2 | test       | RET            | explained_var       |    0.093770 |
|  3 | test       | RET            | pearsonr            |    0.415775 |
|  4 | test       | RET            | r2                  |   -0.242277 |
|  5 | test       | RET            | mean_absolute_error |   26.483372 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.630318 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.749179 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.512138 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.585591 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.124036 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.238925 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.413889 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.599006 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.522943 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.807826 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | -0.088205 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.718409 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.732177 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.941142 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.853506 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.301868 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.133654 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.12028194310307744,
    "polaris/adme-fang-hppb-1": 0.21251992485727936,
    "polaris/adme-fang-perm-1": 0.4255050613022115,
    "polaris/adme-fang-rclint-1": 0.07938154125113257,
    "polaris/adme-fang-solu-1": 0.3388604169684345,
    "polaris/pkis2-egfr-wt-reg-v2": 823.5360869145743,
    "polaris/pkis2-kit-wt-cls-v2": 0.3581163015882215,
    "polaris/pkis2-kit-wt-reg-v2": 1335.733399384624,
    "polaris/pkis2-ret-wt-cls-v2": 0.3405560258899834,
    "polaris/pkis2-ret-wt-reg-v2": 1475.0858080618232,
    "tdcommons/ames": 0.6303178053222112,
    "tdcommons/bbb-martins": 0.7491791744840525,
    "tdcommons/bioavailability-ma": 0.5121383438643166,
    "tdcommons/caco2-wang": 0.5855907005494505,
    "tdcommons/clearance-hepatocyte-az": 0.12403581703332527,
    "tdcommons/clearance-microsome-az": 0.23892537735330727,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.4138892349666439,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.5990058702426884,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.5229430379746836,
    "tdcommons/dili": 0.8078260869565217,
    "tdcommons/half-life-obach": -0.08820457052762004,
    "tdcommons/herg": 0.7184094256259205,
    "tdcommons/ld50-zhu": 0.7321767632822315,
    "tdcommons/lipophilicity-astrazeneca": 0.9411418562355807,
    "tdcommons/pgp-broccatelli": 0.8535057318048521,
    "tdcommons/ppbr-az": 9.301867631221384,
    "tdcommons/vdss-lombardo": 0.1336540337647082,
}
```

## Random Seed 9001

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            |  0.127484 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           |  0.080529 |
|  2 | test       | LOG_HLM_CLint  | explained_var       |  0.016166 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.402821 |
|  4 | test       | LOG_HLM_CLint  | r2                  | -0.037102 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.529600 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HPPB       | pearsonr            |  0.180085 |
|  1 | test       | LOG_HPPB       | spearmanr           |  0.198303 |
|  2 | test       | LOG_HPPB       | explained_var       |  0.015422 |
|  3 | test       | LOG_HPPB       | mean_squared_error  |  0.622689 |
|  4 | test       | LOG_HPPB       | r2                  | -0.028153 |
|  5 | test       | LOG_HPPB       | mean_absolute_error |  0.689377 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.433984 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.448491 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.188208 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.424009 |
|  4 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.144096 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.493577 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.151237 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.155431 |
|  2 | test       | LOG_RLM_CLint  | explained_var       | 0.019469 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.555475 |
|  4 | test       | LOG_RLM_CLint  | r2                  | 0.016063 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.623248 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | nan        |
|  1 | test       | LOG_RPPB       | spearmanr           | nan        |
|  2 | test       | LOG_RPPB       | explained_var       |   0.000000 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |   0.917006 |
|  4 | test       | LOG_RPPB       | r2                  |  -0.032104 |
|  5 | test       | LOG_RPPB       | mean_absolute_error |   0.820159 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            |  0.322838 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           |  0.321351 |
|  2 | test       | LOG_SOLUBILITY | explained_var       |  0.094450 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  |  0.554875 |
|  4 | test       | LOG_SOLUBILITY | r2                  | -0.023417 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error |  0.454354 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 857.848750 |
|  1 | test       | EGFR           | spearmanr           | nan        |
|  2 | test       | EGFR           | explained_var       |  -0.000000 |
|  3 | test       | EGFR           | pearsonr            | nan        |
|  4 | test       | EGFR           | r2                  |  -0.064634 |
|  5 | test       | EGFR           | mean_absolute_error |  20.570833 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.408385 |
|  1 | test       | CLS_KIT        | roc_auc     | 0.663926 |
|  2 | test       | CLS_KIT        | mcc         | 0.284178 |
|  3 | test       | CLS_KIT        | accuracy    | 0.827586 |
|  4 | test       | CLS_KIT        | f1          | 0.285714 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.222520 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1463.667365 |
|  1 | test       | KIT            | spearmanr           |    0.197786 |
|  2 | test       | KIT            | explained_var       |   -0.086623 |
|  3 | test       | KIT            | pearsonr            |    0.100911 |
|  4 | test       | KIT            | r2                  |   -0.212967 |
|  5 | test       | KIT            | mean_absolute_error |   29.575564 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |     Score |
|---:|:-----------|:---------------|:------------|----------:|
|  0 | test       | CLS_RET        | pr_auc      |  0.264230 |
|  1 | test       | CLS_RET        | roc_auc     |  0.567085 |
|  2 | test       | CLS_RET        | mcc         | -0.042652 |
|  3 | test       | CLS_RET        | accuracy    |  0.830189 |
|  4 | test       | CLS_RET        | f1          |  0.000000 |
|  5 | test       | CLS_RET        | cohen_kappa | -0.018143 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1479.562435 |
|  1 | test       | RET            | spearmanr           |    0.310218 |
|  2 | test       | RET            | explained_var       |    0.089773 |
|  3 | test       | RET            | pearsonr            |    0.424132 |
|  4 | test       | RET            | r2                  |   -0.246047 |
|  5 | test       | RET            | mean_absolute_error |   26.467412 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.697502 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.807419 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.475557 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.581613 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.073036 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.337613 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.347547 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.697470 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.633363 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.752391 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.021938 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.602946 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.717403 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.947962 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.821981 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.237389 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |   Score |
|---:|:-----------|:---------------|:----------|--------:|
|  0 | test       | Y              | spearmanr |     nan |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.1274838526339604,
    "polaris/adme-fang-hppb-1": 0.18008543453087972,
    "polaris/adme-fang-perm-1": 0.43398354038558806,
    "polaris/adme-fang-rclint-1": 0.15123705890936548,
    "polaris/adme-fang-solu-1": 0.32283803576960607,
    "polaris/pkis2-egfr-wt-reg-v2": 857.84875,
    "polaris/pkis2-kit-wt-cls-v2": 0.4083854230799481,
    "polaris/pkis2-kit-wt-reg-v2": 1463.667364525494,
    "polaris/pkis2-ret-wt-cls-v2": 0.2642296842575265,
    "polaris/pkis2-ret-wt-reg-v2": 1479.5624352207938,
    "tdcommons/ames": 0.6975023987154634,
    "tdcommons/bbb-martins": 0.8074186991869918,
    "tdcommons/bioavailability-ma": 0.47555703358829393,
    "tdcommons/caco2-wang": 0.5816132576829277,
    "tdcommons/clearance-hepatocyte-az": 0.07303606076886926,
    "tdcommons/clearance-microsome-az": 0.3376126297893508,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.34754718126045303,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.6974698978902121,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.633363471971067,
    "tdcommons/dili": 0.752391304347826,
    "tdcommons/half-life-obach": 0.021938476689104165,
    "tdcommons/herg": 0.6029455081001474,
    "tdcommons/ld50-zhu": 0.7174027799273642,
    "tdcommons/lipophilicity-astrazeneca": 0.9479617734668796,
    "tdcommons/pgp-broccatelli": 0.821980805118635,
    "tdcommons/ppbr-az": 9.23738920037132,
}
```
