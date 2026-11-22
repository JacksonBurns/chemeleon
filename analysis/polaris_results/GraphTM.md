# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21T23:57:54.457376
provenance: LARGE sweep (post-IMA-fix scale search), output/benchmark_polaris_large, hpopt_best_large.yaml family bests (cls 2000cl/200T/s2/d2/15ep; reg 2000cl/d3), commit d7dbdb9
## Random Seed 42

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            |  0.169570 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           |  0.119414 |
|  2 | test       | LOG_HLM_CLint  | explained_var       |  0.026867 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.398853 |
|  4 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.524649 |
|  5 | test       | LOG_HLM_CLint  | r2                  | -0.026887 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.318261 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.317191 |
|  2 | test       | LOG_HPPB       | explained_var       | 0.100335 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.569002 |
|  4 | test       | LOG_HPPB       | mean_absolute_error | 0.662424 |
|  5 | test       | LOG_HPPB       | r2                  | 0.060493 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.395732 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.431275 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.154795 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.438203 |
|  4 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.506835 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.115444 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.152936 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.151090 |
|  2 | test       | LOG_RLM_CLint  | explained_var       | 0.016320 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.557986 |
|  4 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.621497 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.011615 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | -0.214750 |
|  1 | test       | LOG_RPPB       | spearmanr           | -0.214628 |
|  2 | test       | LOG_RPPB       | explained_var       | -0.040194 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |  0.948509 |
|  4 | test       | LOG_RPPB       | mean_absolute_error |  0.829498 |
|  5 | test       | LOG_RPPB       | r2                  | -0.067561 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.344237 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           | 0.348950 |
|  2 | test       | LOG_SOLUBILITY | explained_var       | 0.110050 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.541551 |
|  4 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.451447 |
|  5 | test       | LOG_SOLUBILITY | r2                  | 0.001158 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 863.442888 |
|  1 | test       | EGFR           | spearmanr           |  -0.040772 |
|  2 | test       | EGFR           | explained_var       |  -0.042709 |
|  3 | test       | EGFR           | pearsonr            |   0.006663 |
|  4 | test       | EGFR           | mean_absolute_error |  21.783048 |
|  5 | test       | EGFR           | r2                  |  -0.071577 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.311002 |
|  1 | test       | CLS_KIT        | accuracy    | 0.724138 |
|  2 | test       | CLS_KIT        | cohen_kappa | 0.070140 |
|  3 | test       | CLS_KIT        | roc_auc     | 0.577369 |
|  4 | test       | CLS_KIT        | mcc         | 0.070259 |
|  5 | test       | CLS_KIT        | f1          | 0.238095 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1400.022210 |
|  1 | test       | KIT            | spearmanr           |    0.187987 |
|  2 | test       | KIT            | explained_var       |   -0.013942 |
|  3 | test       | KIT            | pearsonr            |    0.152469 |
|  4 | test       | KIT            | mean_absolute_error |   28.901690 |
|  5 | test       | KIT            | r2                  |   -0.160223 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.329918 |
|  1 | test       | CLS_RET        | accuracy    | 0.764151 |
|  2 | test       | CLS_RET        | cohen_kappa | 0.305919 |
|  3 | test       | CLS_RET        | roc_auc     | 0.681097 |
|  4 | test       | CLS_RET        | mcc         | 0.321268 |
|  5 | test       | CLS_RET        | f1          | 0.444444 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1440.690300 |
|  1 | test       | RET            | spearmanr           |    0.330582 |
|  2 | test       | RET            | explained_var       |    0.104361 |
|  3 | test       | RET            | pearsonr            |    0.426672 |
|  4 | test       | RET            | mean_absolute_error |   26.307613 |
|  5 | test       | RET            | r2                  |   -0.213310 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.539252 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.832356 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.516129 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.569709 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.100549 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.321338 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.305551 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.444920 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.491184 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.665652 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | -0.014888 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.623270 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.714588 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.947423 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.753599 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.431730 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.210594 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.16957045311784116,
    "polaris/adme-fang-hppb-1": 0.3182613189494991,
    "polaris/adme-fang-perm-1": 0.3957321279315499,
    "polaris/adme-fang-rclint-1": 0.1529360384302986,
    "polaris/adme-fang-rppb-1": -0.21474979711840103,
    "polaris/adme-fang-solu-1": 0.34423682816526274,
    "polaris/pkis2-egfr-wt-reg-v2": 863.4428881516811,
    "polaris/pkis2-kit-wt-cls-v2": 0.31100150083023104,
    "polaris/pkis2-kit-wt-reg-v2": 1400.0222099869404,
    "polaris/pkis2-ret-wt-cls-v2": 0.3299183060125388,
    "polaris/pkis2-ret-wt-reg-v2": 1440.6902999817805,
    "tdcommons/ames": 0.5392517965889287,
    "tdcommons/bbb-martins": 0.8323561601000625,
    "tdcommons/bioavailability-ma": 0.5161290322580645,
    "tdcommons/caco2-wang": 0.5697092798101335,
    "tdcommons/clearance-hepatocyte-az": 0.10054858843454059,
    "tdcommons/clearance-microsome-az": 0.32133822292483316,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.30555094427967167,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.44491989640407437,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.4911844484629295,
    "tdcommons/dili": 0.6656521739130434,
    "tdcommons/half-life-obach": -0.014887946434263654,
    "tdcommons/herg": 0.6232695139911635,
    "tdcommons/ld50-zhu": 0.714587705869661,
    "tdcommons/lipophilicity-astrazeneca": 0.9474228614743345,
    "tdcommons/pgp-broccatelli": 0.7535990402559318,
    "tdcommons/ppbr-az": 9.431730178858874,
    "tdcommons/vdss-lombardo": 0.21059379413998766,
}
```

## Random Seed 117

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.236440 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           | 0.214860 |
|  2 | test       | LOG_HLM_CLint  | explained_var       | 0.052744 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.387615 |
|  4 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.516689 |
|  5 | test       | LOG_HLM_CLint  | r2                  | 0.002046 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.331163 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.352703 |
|  2 | test       | LOG_HPPB       | explained_var       | 0.109491 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.562057 |
|  4 | test       | LOG_HPPB       | mean_absolute_error | 0.654691 |
|  5 | test       | LOG_HPPB       | r2                  | 0.071960 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.420997 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.465608 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.176723 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.428534 |
|  4 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.495713 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.134961 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.173112 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.172825 |
|  2 | test       | LOG_RLM_CLint  | explained_var       | 0.023090 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.553900 |
|  4 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.618694 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.018852 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | -0.248736 |
|  1 | test       | LOG_RPPB       | spearmanr           | -0.280183 |
|  2 | test       | LOG_RPPB       | explained_var       | -0.011217 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |  0.926420 |
|  4 | test       | LOG_RPPB       | mean_absolute_error |  0.821636 |
|  5 | test       | LOG_RPPB       | r2                  | -0.042700 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.349541 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           | 0.327067 |
|  2 | test       | LOG_SOLUBILITY | explained_var       | 0.114165 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.538558 |
|  4 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.452398 |
|  5 | test       | LOG_SOLUBILITY | r2                  | 0.006678 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 834.684320 |
|  1 | test       | EGFR           | spearmanr           |  -0.080410 |
|  2 | test       | EGFR           | explained_var       |   0.015680 |
|  3 | test       | EGFR           | pearsonr            |   0.125219 |
|  4 | test       | EGFR           | mean_absolute_error |  20.760063 |
|  5 | test       | EGFR           | r2                  |  -0.035886 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |     Score |
|---:|:-----------|:---------------|:------------|----------:|
|  0 | test       | CLS_KIT        | pr_auc      |  0.206222 |
|  1 | test       | CLS_KIT        | accuracy    |  0.775862 |
|  2 | test       | CLS_KIT        | cohen_kappa | -0.061972 |
|  3 | test       | CLS_KIT        | roc_auc     |  0.557544 |
|  4 | test       | CLS_KIT        | mcc         | -0.091426 |
|  5 | test       | CLS_KIT        | f1          |  0.000000 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1395.513887 |
|  1 | test       | KIT            | spearmanr           |    0.186305 |
|  2 | test       | KIT            | explained_var       |   -0.010525 |
|  3 | test       | KIT            | pearsonr            |    0.161363 |
|  4 | test       | KIT            | mean_absolute_error |   28.946659 |
|  5 | test       | KIT            | r2                  |   -0.156487 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.316785 |
|  1 | test       | CLS_RET        | accuracy    | 0.839623 |
|  2 | test       | CLS_RET        | cohen_kappa | 0.000000 |
|  3 | test       | CLS_RET        | roc_auc     | 0.674488 |
|  4 | test       | CLS_RET        | mcc         | 0.000000 |
|  5 | test       | CLS_RET        | f1          | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1438.254257 |
|  1 | test       | RET            | spearmanr           |    0.302983 |
|  2 | test       | RET            | explained_var       |    0.102536 |
|  3 | test       | RET            | pearsonr            |    0.414516 |
|  4 | test       | RET            | mean_absolute_error |   26.277328 |
|  5 | test       | RET            | r2                  |   -0.211258 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.661316 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.675911 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.489691 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.559084 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.063202 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.349141 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.350771 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.633977 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.544078 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.717391 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | -0.110882 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.750957 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.723316 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.944474 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.583978 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.464672 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.204632 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.23644028961429586,
    "polaris/adme-fang-hppb-1": 0.3311631022015604,
    "polaris/adme-fang-perm-1": 0.4209970451891459,
    "polaris/adme-fang-rclint-1": 0.1731122718289287,
    "polaris/adme-fang-rppb-1": -0.2487358933548814,
    "polaris/adme-fang-solu-1": 0.34954086348510716,
    "polaris/pkis2-egfr-wt-reg-v2": 834.6843203721556,
    "polaris/pkis2-kit-wt-cls-v2": 0.2062215253410189,
    "polaris/pkis2-kit-wt-reg-v2": 1395.5138869896239,
    "polaris/pkis2-ret-wt-cls-v2": 0.31678465226775704,
    "polaris/pkis2-ret-wt-reg-v2": 1438.254257477086,
    "tdcommons/ames": 0.6613160625819969,
    "tdcommons/bbb-martins": 0.6759107254534085,
    "tdcommons/bioavailability-ma": 0.4896907216494845,
    "tdcommons/caco2-wang": 0.5590838133392081,
    "tdcommons/clearance-hepatocyte-az": 0.0632017477338453,
    "tdcommons/clearance-microsome-az": 0.3491410825152775,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.3507709395872186,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.6339769790789639,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.5440777576853526,
    "tdcommons/dili": 0.7173913043478262,
    "tdcommons/half-life-obach": -0.11088177965503174,
    "tdcommons/herg": 0.7509572901325479,
    "tdcommons/ld50-zhu": 0.7233156121666628,
    "tdcommons/lipophilicity-astrazeneca": 0.9444738586792295,
    "tdcommons/pgp-broccatelli": 0.583977605971741,
    "tdcommons/ppbr-az": 9.46467217032659,
    "tdcommons/vdss-lombardo": 0.20463247166110618,
}
```

## Random Seed 709

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            |  0.178087 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           |  0.142740 |
|  2 | test       | LOG_HLM_CLint  | explained_var       |  0.031711 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.394522 |
|  4 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.521905 |
|  5 | test       | LOG_HLM_CLint  | r2                  | -0.015736 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.308172 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.396758 |
|  2 | test       | LOG_HPPB       | explained_var       | 0.093789 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.574733 |
|  4 | test       | LOG_HPPB       | mean_absolute_error | 0.665851 |
|  5 | test       | LOG_HPPB       | r2                  | 0.051030 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.380218 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.426899 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.141525 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.446446 |
|  4 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.509637 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.098803 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.167159 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.162390 |
|  2 | test       | LOG_RLM_CLint  | explained_var       | 0.022480 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.554229 |
|  4 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.618305 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.018270 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | -0.337715 |
|  1 | test       | LOG_RPPB       | spearmanr           | -0.367282 |
|  2 | test       | LOG_RPPB       | explained_var       | -0.005532 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |  0.921751 |
|  4 | test       | LOG_RPPB       | mean_absolute_error |  0.822115 |
|  5 | test       | LOG_RPPB       | r2                  | -0.037444 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            |  0.330475 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           |  0.344563 |
|  2 | test       | LOG_SOLUBILITY | explained_var       |  0.104961 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  |  0.543053 |
|  4 | test       | LOG_SOLUBILITY | mean_absolute_error |  0.453604 |
|  5 | test       | LOG_SOLUBILITY | r2                  | -0.001613 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 827.419383 |
|  1 | test       | EGFR           | spearmanr           |  -0.016025 |
|  2 | test       | EGFR           | explained_var       |   0.015061 |
|  3 | test       | EGFR           | pearsonr            |   0.130103 |
|  4 | test       | EGFR           | mean_absolute_error |  20.970442 |
|  5 | test       | EGFR           | r2                  |  -0.026870 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.318827 |
|  1 | test       | CLS_KIT        | accuracy    | 0.810345 |
|  2 | test       | CLS_KIT        | cohen_kappa | 0.000000 |
|  3 | test       | CLS_KIT        | roc_auc     | 0.627176 |
|  4 | test       | CLS_KIT        | mcc         | 0.000000 |
|  5 | test       | CLS_KIT        | f1          | 0.000000 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1345.674986 |
|  1 | test       | KIT            | spearmanr           |    0.254359 |
|  2 | test       | KIT            | explained_var       |    0.012935 |
|  3 | test       | KIT            | pearsonr            |    0.208569 |
|  4 | test       | KIT            | mean_absolute_error |   28.150237 |
|  5 | test       | KIT            | r2                  |   -0.115184 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.376472 |
|  1 | test       | CLS_RET        | accuracy    | 0.867925 |
|  2 | test       | CLS_RET        | cohen_kappa | 0.394286 |
|  3 | test       | CLS_RET        | roc_auc     | 0.673166 |
|  4 | test       | CLS_RET        | mcc         | 0.420262 |
|  5 | test       | CLS_RET        | f1          | 0.461538 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1448.215987 |
|  1 | test       | RET            | spearmanr           |    0.303188 |
|  2 | test       | RET            | explained_var       |    0.098549 |
|  3 | test       | RET            | pearsonr            |    0.414477 |
|  4 | test       | RET            | mean_absolute_error |   26.371909 |
|  5 | test       | RET            | r2                  |   -0.219648 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.548114 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.769837 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.521616 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.563623 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.081582 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.332578 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.330993 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.464337 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.593015 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.752609 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | -0.093941 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.523122 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.722064 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.944577 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.619268 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.420924 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |   Score |
|---:|:-----------|:---------------|:----------|--------:|
|  0 | test       | Y              | spearmanr |     nan |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.17808715634025088,
    "polaris/adme-fang-hppb-1": 0.3081717232115749,
    "polaris/adme-fang-perm-1": 0.3802183123257971,
    "polaris/adme-fang-rclint-1": 0.16715943285532278,
    "polaris/adme-fang-rppb-1": -0.3377152356158939,
    "polaris/adme-fang-solu-1": 0.33047533136521745,
    "polaris/pkis2-egfr-wt-reg-v2": 827.4193830371288,
    "polaris/pkis2-kit-wt-cls-v2": 0.318826780090037,
    "polaris/pkis2-kit-wt-reg-v2": 1345.6749864598949,
    "polaris/pkis2-ret-wt-cls-v2": 0.37647199538406234,
    "polaris/pkis2-ret-wt-reg-v2": 1448.2159873681055,
    "tdcommons/ames": 0.5481143159255126,
    "tdcommons/bbb-martins": 0.7698366166353972,
    "tdcommons/bioavailability-ma": 0.5216162287994679,
    "tdcommons/caco2-wang": 0.5636229671285727,
    "tdcommons/clearance-hepatocyte-az": 0.08158152254304547,
    "tdcommons/clearance-microsome-az": 0.3325777453006505,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.33099311678961785,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.4643371769930418,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.5930153707052441,
    "tdcommons/dili": 0.7526086956521739,
    "tdcommons/half-life-obach": -0.09394116775026623,
    "tdcommons/herg": 0.5231222385861561,
    "tdcommons/ld50-zhu": 0.7220639046529317,
    "tdcommons/lipophilicity-astrazeneca": 0.9445770811576505,
    "tdcommons/pgp-broccatelli": 0.6192681951479605,
    "tdcommons/ppbr-az": 9.420924075560144,
}
```

## Random Seed 1701

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            |  0.219985 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           |  0.229067 |
|  2 | test       | LOG_HLM_CLint  | explained_var       |  0.047772 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.389538 |
|  4 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.515760 |
|  5 | test       | LOG_HLM_CLint  | r2                  | -0.002905 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.383381 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.385045 |
|  2 | test       | LOG_HPPB       | explained_var       | 0.146004 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.543004 |
|  4 | test       | LOG_HPPB       | mean_absolute_error | 0.650838 |
|  5 | test       | LOG_HPPB       | r2                  | 0.103419 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.425893 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.468204 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.181123 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.426832 |
|  4 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.494670 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.138396 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.172871 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.168749 |
|  2 | test       | LOG_RLM_CLint  | explained_var       | 0.026541 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.552287 |
|  4 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.619470 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.021711 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | -0.195042 |
|  1 | test       | LOG_RPPB       | spearmanr           | -0.315263 |
|  2 | test       | LOG_RPPB       | explained_var       | -0.021771 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |  0.931180 |
|  4 | test       | LOG_RPPB       | mean_absolute_error |  0.825483 |
|  5 | test       | LOG_RPPB       | r2                  | -0.048057 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            |  0.327933 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           |  0.312976 |
|  2 | test       | LOG_SOLUBILITY | explained_var       |  0.099503 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  |  0.550370 |
|  4 | test       | LOG_SOLUBILITY | mean_absolute_error |  0.455056 |
|  5 | test       | LOG_SOLUBILITY | r2                  | -0.015108 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 814.850168 |
|  1 | test       | EGFR           | spearmanr           |   0.021893 |
|  2 | test       | EGFR           | explained_var       |   0.018161 |
|  3 | test       | EGFR           | pearsonr            |   0.151913 |
|  4 | test       | EGFR           | mean_absolute_error |  21.232787 |
|  5 | test       | EGFR           | r2                  |  -0.011271 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.280636 |
|  1 | test       | CLS_KIT        | accuracy    | 0.767241 |
|  2 | test       | CLS_KIT        | cohen_kappa | 0.137665 |
|  3 | test       | CLS_KIT        | roc_auc     | 0.559961 |
|  4 | test       | CLS_KIT        | mcc         | 0.141240 |
|  5 | test       | CLS_KIT        | f1          | 0.270270 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1334.958263 |
|  1 | test       | KIT            | spearmanr           |    0.247605 |
|  2 | test       | KIT            | explained_var       |    0.024444 |
|  3 | test       | KIT            | pearsonr            |    0.218862 |
|  4 | test       | KIT            | mean_absolute_error |   27.906259 |
|  5 | test       | KIT            | r2                  |   -0.106303 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.360096 |
|  1 | test       | CLS_RET        | accuracy    | 0.820755 |
|  2 | test       | CLS_RET        | cohen_kappa | 0.036364 |
|  3 | test       | CLS_RET        | roc_auc     | 0.662591 |
|  4 | test       | CLS_RET        | mcc         | 0.048365 |
|  5 | test       | CLS_RET        | f1          | 0.095238 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1454.260020 |
|  1 | test       | RET            | spearmanr           |    0.254041 |
|  2 | test       | RET            | explained_var       |    0.095414 |
|  3 | test       | RET            | pearsonr            |    0.403473 |
|  4 | test       | RET            | mean_absolute_error |   26.416161 |
|  5 | test       | RET            | r2                  |   -0.224738 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.586899 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.783771 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.521117 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.562776 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.096231 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.285038 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.338766 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.508721 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.561596 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.800000 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.023579 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.610015 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.725096 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.941788 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.709144 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.480191 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |   Score |
|---:|:-----------|:---------------|:----------|--------:|
|  0 | test       | Y              | spearmanr |     nan |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.21998483042091038,
    "polaris/adme-fang-hppb-1": 0.3833814598954868,
    "polaris/adme-fang-perm-1": 0.4258931861616034,
    "polaris/adme-fang-rclint-1": 0.17287112769306046,
    "polaris/adme-fang-rppb-1": -0.19504195252021467,
    "polaris/adme-fang-solu-1": 0.32793316096973046,
    "polaris/pkis2-egfr-wt-reg-v2": 814.8501676690181,
    "polaris/pkis2-kit-wt-cls-v2": 0.2806363000585814,
    "polaris/pkis2-kit-wt-reg-v2": 1334.9582629080608,
    "polaris/pkis2-ret-wt-cls-v2": 0.3600956283964636,
    "polaris/pkis2-ret-wt-reg-v2": 1454.2600196700885,
    "tdcommons/ames": 0.5868990972997317,
    "tdcommons/bbb-martins": 0.7837711069418386,
    "tdcommons/bioavailability-ma": 0.5211173927502494,
    "tdcommons/caco2-wang": 0.5627764180868593,
    "tdcommons/clearance-hepatocyte-az": 0.0962310217760234,
    "tdcommons/clearance-microsome-az": 0.28503792579505677,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.33876589702290405,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.5087209177191725,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.5615958408679929,
    "tdcommons/dili": 0.8,
    "tdcommons/half-life-obach": 0.023579172059849208,
    "tdcommons/herg": 0.6100147275405008,
    "tdcommons/ld50-zhu": 0.7250956615038676,
    "tdcommons/lipophilicity-astrazeneca": 0.9417878423170677,
    "tdcommons/pgp-broccatelli": 0.7091442282058118,
    "tdcommons/ppbr-az": 9.480190644586283,
}
```

## Random Seed 9001

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            |  0.209398 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           |  0.183666 |
|  2 | test       | LOG_HLM_CLint  | explained_var       |  0.041832 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.393094 |
|  4 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.519915 |
|  5 | test       | LOG_HLM_CLint  | r2                  | -0.012059 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.313151 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.351907 |
|  2 | test       | LOG_HPPB       | explained_var       | 0.097944 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.570153 |
|  4 | test       | LOG_HPPB       | mean_absolute_error | 0.659237 |
|  5 | test       | LOG_HPPB       | r2                  | 0.058592 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.378998 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.425211 |
|  2 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.137391 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.444845 |
|  4 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.512844 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.102036 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.162650 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.158357 |
|  2 | test       | LOG_RLM_CLint  | explained_var       | 0.020524 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.555460 |
|  4 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.620381 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.016090 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | nan        |
|  1 | test       | LOG_RPPB       | spearmanr           | nan        |
|  2 | test       | LOG_RPPB       | explained_var       |   0.000000 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |   0.917006 |
|  4 | test       | LOG_RPPB       | mean_absolute_error |   0.820159 |
|  5 | test       | LOG_RPPB       | r2                  |  -0.032104 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            |  0.334276 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           |  0.321869 |
|  2 | test       | LOG_SOLUBILITY | explained_var       |  0.105851 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  |  0.543294 |
|  4 | test       | LOG_SOLUBILITY | mean_absolute_error |  0.454583 |
|  5 | test       | LOG_SOLUBILITY | r2                  | -0.002057 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 833.471304 |
|  1 | test       | EGFR           | spearmanr           |  -0.065499 |
|  2 | test       | EGFR           | explained_var       |   0.011712 |
|  3 | test       | EGFR           | pearsonr            |   0.113920 |
|  4 | test       | EGFR           | mean_absolute_error |  20.878017 |
|  5 | test       | EGFR           | r2                  |  -0.034381 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |     Score |
|---:|:-----------|:---------------|:------------|----------:|
|  0 | test       | CLS_KIT        | pr_auc      |  0.238531 |
|  1 | test       | CLS_KIT        | accuracy    |  0.775862 |
|  2 | test       | CLS_KIT        | cohen_kappa | -0.010724 |
|  3 | test       | CLS_KIT        | roc_auc     |  0.578820 |
|  4 | test       | CLS_KIT        | mcc         | -0.013695 |
|  5 | test       | CLS_KIT        | f1          |  0.071429 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | KIT            | mean_squared_error  | 1343.421799 |
|  1 | test       | KIT            | spearmanr           |    0.248236 |
|  2 | test       | KIT            | explained_var       |    0.026828 |
|  3 | test       | KIT            | pearsonr            |    0.216802 |
|  4 | test       | KIT            | mean_absolute_error |   28.201404 |
|  5 | test       | KIT            | r2                  |   -0.113317 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.318627 |
|  1 | test       | CLS_RET        | accuracy    | 0.839623 |
|  2 | test       | CLS_RET        | cohen_kappa | 0.000000 |
|  3 | test       | CLS_RET        | roc_auc     | 0.661599 |
|  4 | test       | CLS_RET        | mcc         | 0.000000 |
|  5 | test       | CLS_RET        | f1          | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1445.137007 |
|  1 | test       | RET            | spearmanr           |    0.282586 |
|  2 | test       | RET            | explained_var       |    0.099521 |
|  3 | test       | RET            | pearsonr            |    0.418170 |
|  4 | test       | RET            | mean_absolute_error |   26.358816 |
|  5 | test       | RET            | r2                  |   -0.217055 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.679207 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.608974 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.516129 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.580171 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.095046 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.322113 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.271104 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.495300 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.623079 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.828043 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | -0.061875 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.537850 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.719685 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.946830 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.720641 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 9.414609 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |   Score |
|---:|:-----------|:---------------|:----------|--------:|
|  0 | test       | Y              | spearmanr |     nan |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.20939845473486193,
    "polaris/adme-fang-hppb-1": 0.31315102040222,
    "polaris/adme-fang-perm-1": 0.3789980425265006,
    "polaris/adme-fang-rclint-1": 0.16265022461692497,
    "polaris/adme-fang-solu-1": 0.33427630601546227,
    "polaris/pkis2-egfr-wt-reg-v2": 833.4713036487946,
    "polaris/pkis2-kit-wt-cls-v2": 0.23853137667216495,
    "polaris/pkis2-kit-wt-reg-v2": 1343.4217993803695,
    "polaris/pkis2-ret-wt-cls-v2": 0.31862724469020093,
    "polaris/pkis2-ret-wt-reg-v2": 1445.1370067454684,
    "tdcommons/ames": 0.6792065636687619,
    "tdcommons/bbb-martins": 0.6089743589743589,
    "tdcommons/bioavailability-ma": 0.5161290322580645,
    "tdcommons/caco2-wang": 0.5801710712722,
    "tdcommons/clearance-hepatocyte-az": 0.09504550935976698,
    "tdcommons/clearance-microsome-az": 0.32211296460860694,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.2711042575453209,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.49530002314887156,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6230786618444846,
    "tdcommons/dili": 0.8280434782608695,
    "tdcommons/half-life-obach": -0.06187481066197838,
    "tdcommons/herg": 0.5378497790868926,
    "tdcommons/ld50-zhu": 0.7196850445277271,
    "tdcommons/lipophilicity-astrazeneca": 0.9468296502514039,
    "tdcommons/pgp-broccatelli": 0.720641162356705,
    "tdcommons/ppbr-az": 9.414608631354904,
}
```
