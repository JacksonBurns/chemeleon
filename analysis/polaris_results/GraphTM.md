# Graph Tsetlin Machine Results (two-stage impl)
timestamp: 2026-11-22T13:46:45.646553
provenance: TWO-STAGE sweep (frozen per-family configs, models/graph_tsetlin_machine/twostage_sweep_config.yaml), output/benchmark_polaris_2s, commit 9f5f589. Stage 1 = CUDA GraphTM 2000 clauses d2 (cls: rich,xtra1 + logistic/full-binary head; reg: rich,xtra1,gnode + ridge/full-binary head, 24 thresholds). Single-stage history in git (commits 926534d..2a2a50e era).
## Random Seed 42

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.280966 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.070280 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.236598 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.361112 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.073647 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.509275 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.460430 |
|  1 | test       | LOG_HPPB       | r2                  | 0.059444 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.426956 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.569637 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.110213 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.621953 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.528265 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.277991 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.522332 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.357678 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.278692 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.483251 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.264829 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.066673 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.255033 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.526903 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.066674 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.605542 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.517165 |
|  1 | test       | LOG_RPPB       | r2                  | 0.208856 |
|  2 | test       | LOG_RPPB       | spearmanr           | 0.481409 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.702917 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.227110 |
|  5 | test       | LOG_RPPB       | mean_absolute_error | 0.641767 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.336038 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.103897 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.300012 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.485848 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.107254 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.504225 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 702.504604 |
|  1 | test       | EGFR           | r2                  |   0.128156 |
|  2 | test       | EGFR           | spearmanr           |   0.283778 |
|  3 | test       | EGFR           | explained_var       |   0.144953 |
|  4 | test       | EGFR           | mean_absolute_error |  21.666537 |
|  5 | test       | EGFR           | pearsonr            |   0.394191 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.462103 |
|  1 | test       | CLS_KIT        | f1          | 0.318841 |
|  2 | test       | CLS_KIT        | mcc         | 0.000000 |
|  3 | test       | CLS_KIT        | accuracy    | 0.189655 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.715667 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.000000 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1311.747690 |
|  1 | test       | KIT            | r2                  |   -0.087068 |
|  2 | test       | KIT            | spearmanr           |    0.160199 |
|  3 | test       | KIT            | explained_var       |   -0.086981 |
|  4 | test       | KIT            | mean_absolute_error |   30.246978 |
|  5 | test       | KIT            | pearsonr            |    0.186393 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.363143 |
|  1 | test       | CLS_RET        | f1          | 0.276423 |
|  2 | test       | CLS_RET        | mcc         | 0.000000 |
|  3 | test       | CLS_RET        | accuracy    | 0.160377 |
|  4 | test       | CLS_RET        | roc_auc     | 0.782221 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1070.218576 |
|  1 | test       | RET            | r2                  |    0.098691 |
|  2 | test       | RET            | spearmanr           |    0.289339 |
|  3 | test       | RET            | explained_var       |    0.123855 |
|  4 | test       | RET            | mean_absolute_error |   24.994976 |
|  5 | test       | RET            | pearsonr            |    0.365152 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.712252 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.862805 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.595111 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.559272 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.250354 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.272042 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.324961 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.552058 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.500678 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.857826 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.262722 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.721060 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.704787 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.929681 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.730672 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | Y              | mean_absolute_error | 11.228147 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.203832 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.2809658164986107,
    "polaris/adme-fang-hppb-1": 0.46042989239250454,
    "polaris/adme-fang-perm-1": 0.5282650167396066,
    "polaris/adme-fang-rclint-1": 0.2648285332018522,
    "polaris/adme-fang-rppb-1": 0.5171647579357546,
    "polaris/adme-fang-solu-1": 0.33603807961637044,
    "polaris/pkis2-egfr-wt-reg-v2": 702.5046038593032,
    "polaris/pkis2-kit-wt-cls-v2": 0.46210301263535175,
    "polaris/pkis2-kit-wt-reg-v2": 1311.7476903240104,
    "polaris/pkis2-ret-wt-cls-v2": 0.3631429514319313,
    "polaris/pkis2-ret-wt-reg-v2": 1070.2185759720664,
    "tdcommons/ames": 0.712252051146488,
    "tdcommons/bbb-martins": 0.8628048780487805,
    "tdcommons/bioavailability-ma": 0.5951114067176588,
    "tdcommons/caco2-wang": 0.5592716710520041,
    "tdcommons/clearance-hepatocyte-az": 0.25035350472800966,
    "tdcommons/clearance-microsome-az": 0.27204160841308916,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.32496096757950055,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.5520582510315919,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.5006781193490054,
    "tdcommons/dili": 0.8578260869565217,
    "tdcommons/half-life-obach": 0.26272221387743055,
    "tdcommons/herg": 0.721060382916053,
    "tdcommons/ld50-zhu": 0.7047865771492541,
    "tdcommons/lipophilicity-astrazeneca": 0.9296809984290313,
    "tdcommons/pgp-broccatelli": 0.7306718208477739,
    "tdcommons/ppbr-az": 11.228147119255418,
    "tdcommons/vdss-lombardo": 0.20383193619327591,
}
```

## Random Seed 117

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.207061 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.039077 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.156411 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.373232 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.042319 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.516981 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.467261 |
|  1 | test       | LOG_HPPB       | r2                  | 0.099653 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.375153 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.545285 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.190027 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.633898 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.468070 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.218164 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.467841 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.387316 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.218273 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.505648 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.204061 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.029015 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.191860 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.548163 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.029186 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.618112 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.549535 |
|  1 | test       | LOG_RPPB       | r2                  | 0.177761 |
|  2 | test       | LOG_RPPB       | spearmanr           | 0.689565 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.730545 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.224446 |
|  5 | test       | LOG_RPPB       | mean_absolute_error | 0.692156 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.297364 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.077971 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.269333 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.499905 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.081048 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.515668 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 737.086367 |
|  1 | test       | EGFR           | r2                  |   0.085238 |
|  2 | test       | EGFR           | spearmanr           |   0.235664 |
|  3 | test       | EGFR           | explained_var       |   0.088101 |
|  4 | test       | EGFR           | mean_absolute_error |  21.160745 |
|  5 | test       | EGFR           | pearsonr            |   0.315576 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.361248 |
|  1 | test       | CLS_KIT        | f1          | 0.318841 |
|  2 | test       | CLS_KIT        | mcc         | 0.000000 |
|  3 | test       | CLS_KIT        | accuracy    | 0.189655 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.632737 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.000000 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1356.813387 |
|  1 | test       | KIT            | r2                  |   -0.124415 |
|  2 | test       | KIT            | spearmanr           |    0.184193 |
|  3 | test       | KIT            | explained_var       |   -0.122132 |
|  4 | test       | KIT            | mean_absolute_error |   31.091502 |
|  5 | test       | KIT            | pearsonr            |    0.229797 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.432545 |
|  1 | test       | CLS_RET        | f1          | 0.276423 |
|  2 | test       | CLS_RET        | mcc         | 0.000000 |
|  3 | test       | CLS_RET        | accuracy    | 0.160377 |
|  4 | test       | CLS_RET        | roc_auc     | 0.770985 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 918.197482 |
|  1 | test       | RET            | r2                  |   0.226719 |
|  2 | test       | RET            | spearmanr           |   0.466750 |
|  3 | test       | RET            | explained_var       |   0.255675 |
|  4 | test       | RET            | mean_absolute_error |  23.008201 |
|  5 | test       | RET            | pearsonr            |   0.522286 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.715341 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.864994 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.643000 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.483792 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.223995 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.231690 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.346218 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.625306 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.609290 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.786087 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.137605 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.737113 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.673440 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.935873 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.742935 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | Y              | mean_absolute_error | 10.735220 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.163590 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.2070605922619307,
    "polaris/adme-fang-hppb-1": 0.46726067383761305,
    "polaris/adme-fang-perm-1": 0.46807029513327364,
    "polaris/adme-fang-rclint-1": 0.2040611180097177,
    "polaris/adme-fang-rppb-1": 0.5495346559510491,
    "polaris/adme-fang-solu-1": 0.2973635589105824,
    "polaris/pkis2-egfr-wt-reg-v2": 737.086367077151,
    "polaris/pkis2-kit-wt-cls-v2": 0.36124835245956605,
    "polaris/pkis2-kit-wt-reg-v2": 1356.813387344555,
    "polaris/pkis2-ret-wt-cls-v2": 0.43254469288196273,
    "polaris/pkis2-ret-wt-reg-v2": 918.1974823545181,
    "tdcommons/ames": 0.7153410092228162,
    "tdcommons/bbb-martins": 0.8649937460913071,
    "tdcommons/bioavailability-ma": 0.6429996674426338,
    "tdcommons/caco2-wang": 0.48379150060982723,
    "tdcommons/clearance-hepatocyte-az": 0.22399490462988764,
    "tdcommons/clearance-microsome-az": 0.23169035266961907,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.3462177937264545,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.6253062902507045,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6092902350813743,
    "tdcommons/dili": 0.7860869565217392,
    "tdcommons/half-life-obach": 0.13760538912211587,
    "tdcommons/herg": 0.7371134020618556,
    "tdcommons/ld50-zhu": 0.6734400719819238,
    "tdcommons/lipophilicity-astrazeneca": 0.9358726566444403,
    "tdcommons/pgp-broccatelli": 0.7429352172753932,
    "tdcommons/ppbr-az": 10.735219770044296,
    "tdcommons/vdss-lombardo": 0.16358990434594817,
}
```

## Random Seed 709

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.275257 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.069926 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.241400 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.361250 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.074222 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.505063 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.624398 |
|  1 | test       | LOG_HPPB       | r2                  | 0.271673 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.587363 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.441103 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.380840 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.573649 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.517318 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.266076 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.506905 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.363580 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.266103 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.486776 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.220590 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.039583 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.208822 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.542197 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.039638 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.612070 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.325564 |
|  1 | test       | LOG_RPPB       | r2                  | 0.034899 |
|  2 | test       | LOG_RPPB       | spearmanr           | 0.306588 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.857475 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.048019 |
|  5 | test       | LOG_RPPB       | mean_absolute_error | 0.618857 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.333660 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.099859 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.310201 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.488037 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.103438 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.507515 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 725.192704 |
|  1 | test       | EGFR           | r2                  |   0.099999 |
|  2 | test       | EGFR           | spearmanr           |   0.260316 |
|  3 | test       | EGFR           | explained_var       |   0.106727 |
|  4 | test       | EGFR           | mean_absolute_error |  21.009325 |
|  5 | test       | EGFR           | pearsonr            |   0.334107 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.288454 |
|  1 | test       | CLS_KIT        | f1          | 0.318841 |
|  2 | test       | CLS_KIT        | mcc         | 0.000000 |
|  3 | test       | CLS_KIT        | accuracy    | 0.189655 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.586799 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.000000 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1300.655245 |
|  1 | test       | KIT            | r2                  |   -0.077876 |
|  2 | test       | KIT            | spearmanr           |    0.181146 |
|  3 | test       | KIT            | explained_var       |   -0.077130 |
|  4 | test       | KIT            | mean_absolute_error |   30.024440 |
|  5 | test       | KIT            | pearsonr            |    0.212177 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.445321 |
|  1 | test       | CLS_RET        | f1          | 0.276423 |
|  2 | test       | CLS_RET        | mcc         | 0.000000 |
|  3 | test       | CLS_RET        | accuracy    | 0.160377 |
|  4 | test       | CLS_RET        | roc_auc     | 0.816920 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 915.530478 |
|  1 | test       | RET            | r2                  |   0.228965 |
|  2 | test       | RET            | spearmanr           |   0.471194 |
|  3 | test       | RET            | explained_var       |   0.261181 |
|  4 | test       | RET            | mean_absolute_error |  23.420093 |
|  5 | test       | RET            | pearsonr            |   0.532353 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.709786 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.870446 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.674094 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.571945 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.221122 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.269745 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.340272 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.591118 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.562387 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.823913 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.039761 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.677909 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.716783 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.920861 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.756332 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | Y              | mean_absolute_error | 10.500823 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.360767 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.27525655327905174,
    "polaris/adme-fang-hppb-1": 0.6243977040894185,
    "polaris/adme-fang-perm-1": 0.5173179760713421,
    "polaris/adme-fang-rclint-1": 0.2205904457413531,
    "polaris/adme-fang-rppb-1": 0.325563873164634,
    "polaris/adme-fang-solu-1": 0.3336600600517809,
    "polaris/pkis2-egfr-wt-reg-v2": 725.1927043915083,
    "polaris/pkis2-kit-wt-cls-v2": 0.2884536674382648,
    "polaris/pkis2-kit-wt-reg-v2": 1300.655244521044,
    "polaris/pkis2-ret-wt-cls-v2": 0.4453212340572362,
    "polaris/pkis2-ret-wt-reg-v2": 915.5304778991426,
    "tdcommons/ames": 0.709785780023106,
    "tdcommons/bbb-martins": 0.8704463727329581,
    "tdcommons/bioavailability-ma": 0.674093781177253,
    "tdcommons/caco2-wang": 0.5719445457842025,
    "tdcommons/clearance-hepatocyte-az": 0.22112207826997612,
    "tdcommons/clearance-microsome-az": 0.26974492755901874,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.3402719827853006,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.5911176217545301,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.5623869801084992,
    "tdcommons/dili": 0.8239130434782609,
    "tdcommons/half-life-obach": 0.03976080632055043,
    "tdcommons/herg": 0.6779086892488955,
    "tdcommons/ld50-zhu": 0.7167832459144625,
    "tdcommons/lipophilicity-astrazeneca": 0.9208614271893507,
    "tdcommons/pgp-broccatelli": 0.7563316448946947,
    "tdcommons/ppbr-az": 10.500822701066921,
    "tdcommons/vdss-lombardo": 0.36076732202851836,
}
```

## Random Seed 1701

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.274845 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.065187 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.236077 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.363091 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.068579 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.508927 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.628504 |
|  1 | test       | LOG_HPPB       | r2                  | 0.269765 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.599435 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.442259 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.382409 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.546884 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.453533 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.205330 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.462750 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.393673 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.205586 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.504764 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.192722 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.028481 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.170986 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.548464 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.028503 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.619872 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.372131 |
|  1 | test       | LOG_RPPB       | r2                  | 0.081671 |
|  2 | test       | LOG_RPPB       | spearmanr           | 0.244836 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.815919 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.082334 |
|  5 | test       | LOG_RPPB       | mean_absolute_error | 0.671846 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.309811 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.080353 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.287590 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.498613 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.084482 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.511442 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 748.721736 |
|  1 | test       | EGFR           | r2                  |   0.070798 |
|  2 | test       | EGFR           | spearmanr           |   0.216106 |
|  3 | test       | EGFR           | explained_var       |   0.080056 |
|  4 | test       | EGFR           | mean_absolute_error |  21.424004 |
|  5 | test       | EGFR           | pearsonr            |   0.299999 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.312944 |
|  1 | test       | CLS_KIT        | f1          | 0.318841 |
|  2 | test       | CLS_KIT        | mcc         | 0.000000 |
|  3 | test       | CLS_KIT        | accuracy    | 0.189655 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.706480 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.000000 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1423.993526 |
|  1 | test       | KIT            | r2                  |   -0.180088 |
|  2 | test       | KIT            | spearmanr           |    0.100477 |
|  3 | test       | KIT            | explained_var       |   -0.178635 |
|  4 | test       | KIT            | mean_absolute_error |   30.743188 |
|  5 | test       | KIT            | pearsonr            |    0.106694 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.451133 |
|  1 | test       | CLS_RET        | f1          | 0.276423 |
|  2 | test       | CLS_RET        | mcc         | 0.000000 |
|  3 | test       | CLS_RET        | accuracy    | 0.160377 |
|  4 | test       | CLS_RET        | roc_auc     | 0.731659 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 988.070207 |
|  1 | test       | RET            | r2                  |   0.167874 |
|  2 | test       | RET            | spearmanr           |   0.395903 |
|  3 | test       | RET            | explained_var       |   0.212050 |
|  4 | test       | RET            | mean_absolute_error |  23.831113 |
|  5 | test       | RET            | pearsonr            |   0.476709 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.699872 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.861808 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.672265 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.554067 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.273754 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.261670 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.344198 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.555826 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.608725 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.806957 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.034587 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.751399 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.678142 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.940365 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.759731 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | Y              | mean_absolute_error | 11.296965 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.503774 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.27484507616306336,
    "polaris/adme-fang-hppb-1": 0.6285042767165148,
    "polaris/adme-fang-perm-1": 0.45353316398189747,
    "polaris/adme-fang-rclint-1": 0.19272229895932605,
    "polaris/adme-fang-rppb-1": 0.3721312811909453,
    "polaris/adme-fang-solu-1": 0.30981055204555563,
    "polaris/pkis2-egfr-wt-reg-v2": 748.7217359733495,
    "polaris/pkis2-kit-wt-cls-v2": 0.31294425435527057,
    "polaris/pkis2-kit-wt-reg-v2": 1423.9935262550418,
    "polaris/pkis2-ret-wt-cls-v2": 0.45113327978029505,
    "polaris/pkis2-ret-wt-reg-v2": 988.0702073707963,
    "tdcommons/ames": 0.6998717421527737,
    "tdcommons/bbb-martins": 0.8618081613508443,
    "tdcommons/bioavailability-ma": 0.6722647156634519,
    "tdcommons/caco2-wang": 0.5540665939246937,
    "tdcommons/clearance-hepatocyte-az": 0.2737536744528491,
    "tdcommons/clearance-microsome-az": 0.26166958388447015,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.3441975421447544,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.555825717249357,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6087251356238698,
    "tdcommons/dili": 0.8069565217391305,
    "tdcommons/half-life-obach": 0.03458694173705054,
    "tdcommons/herg": 0.75139911634757,
    "tdcommons/ld50-zhu": 0.6781421160478489,
    "tdcommons/lipophilicity-astrazeneca": 0.9403650251078339,
    "tdcommons/pgp-broccatelli": 0.7597307384697415,
    "tdcommons/ppbr-az": 11.296965296877648,
    "tdcommons/vdss-lombardo": 0.5037743834897895,
}
```

## Random Seed 9001

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.259314 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.058505 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.218818 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.365686 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.062149 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.510684 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.669651 |
|  1 | test       | LOG_HPPB       | r2                  | 0.343539 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.699366 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.397578 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.445017 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.544141 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.434566 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.186914 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.441902 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.402797 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.186974 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.520387 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.270361 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.066829 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.268883 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.526816 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.066910 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.603925 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.483624 |
|  1 | test       | LOG_RPPB       | r2                  | 0.018952 |
|  2 | test       | LOG_RPPB       | spearmanr           | 0.560557 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.871644 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.097628 |
|  5 | test       | LOG_RPPB       | mean_absolute_error | 0.730049 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.319657 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.096190 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.265878 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.490026 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.098930 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.514718 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 789.589151 |
|  1 | test       | EGFR           | r2                  |   0.020079 |
|  2 | test       | EGFR           | spearmanr           |   0.172361 |
|  3 | test       | EGFR           | explained_var       |   0.023377 |
|  4 | test       | EGFR           | mean_absolute_error |  22.070640 |
|  5 | test       | EGFR           | pearsonr            |   0.247984 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.335864 |
|  1 | test       | CLS_KIT        | f1          | 0.318841 |
|  2 | test       | CLS_KIT        | mcc         | 0.000000 |
|  3 | test       | CLS_KIT        | accuracy    | 0.189655 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.647727 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.000000 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1288.637295 |
|  1 | test       | KIT            | r2                  |   -0.067916 |
|  2 | test       | KIT            | spearmanr           |    0.195382 |
|  3 | test       | KIT            | explained_var       |   -0.067906 |
|  4 | test       | KIT            | mean_absolute_error |   29.549341 |
|  5 | test       | KIT            | pearsonr            |    0.254433 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.445853 |
|  1 | test       | CLS_RET        | f1          | 0.276423 |
|  2 | test       | CLS_RET        | mcc         | 0.000000 |
|  3 | test       | CLS_RET        | accuracy    | 0.160377 |
|  4 | test       | CLS_RET        | roc_auc     | 0.789161 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1033.845418 |
|  1 | test       | RET            | r2                  |    0.129324 |
|  2 | test       | RET            | spearmanr           |    0.327831 |
|  3 | test       | RET            | explained_var       |    0.161476 |
|  4 | test       | RET            | mean_absolute_error |   24.568691 |
|  5 | test       | RET            | pearsonr            |    0.403618 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.722077 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.852818 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.674759 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.488226 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.207158 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.247854 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.352684 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.541866 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.626808 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.835652 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.306108 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.749632 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.703210 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.946065 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.754399 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | Y              | mean_absolute_error | 10.573135 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.430096 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.259313590911627,
    "polaris/adme-fang-hppb-1": 0.6696510307730984,
    "polaris/adme-fang-perm-1": 0.4345661124602465,
    "polaris/adme-fang-rclint-1": 0.2703609642727741,
    "polaris/adme-fang-rppb-1": 0.4836239139177314,
    "polaris/adme-fang-solu-1": 0.3196573778760202,
    "polaris/pkis2-egfr-wt-reg-v2": 789.5891511356889,
    "polaris/pkis2-kit-wt-cls-v2": 0.33586418848039634,
    "polaris/pkis2-kit-wt-reg-v2": 1288.6372949467714,
    "polaris/pkis2-ret-wt-cls-v2": 0.4458533772199301,
    "polaris/pkis2-ret-wt-reg-v2": 1033.8454184480363,
    "tdcommons/ames": 0.7220769938710372,
    "tdcommons/bbb-martins": 0.8528181676047529,
    "tdcommons/bioavailability-ma": 0.6747588959095444,
    "tdcommons/caco2-wang": 0.4882261311586003,
    "tdcommons/clearance-hepatocyte-az": 0.20715842868786508,
    "tdcommons/clearance-microsome-az": 0.2478542650851015,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.3526840705072891,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.5418659636760267,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6268083182640145,
    "tdcommons/dili": 0.8356521739130435,
    "tdcommons/half-life-obach": 0.30610849454507644,
    "tdcommons/herg": 0.7496318114874816,
    "tdcommons/ld50-zhu": 0.7032100903699935,
    "tdcommons/lipophilicity-astrazeneca": 0.9460645340301418,
    "tdcommons/pgp-broccatelli": 0.7543988269794721,
    "tdcommons/ppbr-az": 10.573135228828113,
    "tdcommons/vdss-lombardo": 0.43009604500771215,
}
```
