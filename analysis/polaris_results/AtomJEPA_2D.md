# Atom-JEPA 2D Results (pretrained impl)
timestamp: 2026-11-26T04:12:12.560820
provenance: Atom-JEPA 2D JOINT sweep (frozen per-family configs, models/atomjepa_2d/atomjepa2d_sweep_config.yaml), ckpt models/atomjepa_2d/output/pretrain_joint/encoder_step684000.pt (RIGR D-MPNN d_h 2048 depth 6, 684k steps x bs256 = 175.1M samples on the 18.9M Uni-Mol corpus), sweep dir models/atomjepa_2d/output/sweep_joint_full (commit f1e8121, 290/290 cells, seeds 42/117/709/1701/9001), date 2026-11-26. Fine-tune recipe: paper H.1.4 (AdamW enc 5e-5 head x10, 10-ep encoder freeze, Huber/BCE, EMA 0.99, early-stop patience 10). Shuffle-control: models/atomjepa_2d/output/sweep_shuffle_full/shuffle_vs_joint.md
## Random Seed 42

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.709511 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           | 0.714967 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.348841 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.198596 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.493607 |
|  5 | test       | LOG_HLM_CLint  | r2                  | 0.488695 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.726911 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.728551 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.595085 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.447877 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.275756 |
|  5 | test       | LOG_HPPB       | r2                  | 0.260488 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.809369 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.803273 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.312452 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.188524 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.643680 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.619445 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.729993 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.730183 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.412236 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.267614 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.527179 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.525964 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.770864 |
|  1 | test       | LOG_RPPB       | spearmanr           | 0.785217 |
|  2 | test       | LOG_RPPB       | mean_absolute_error | 0.690371 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.702589 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.214816 |
|  5 | test       | LOG_RPPB       | r2                  | 0.209225 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.665621 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           | 0.590147 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.367884 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.313926 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.440354 |
|  5 | test       | LOG_SOLUBILITY | r2                  | 0.420992 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 428.322643 |
|  1 | test       | EGFR           | spearmanr           |   0.424757 |
|  2 | test       | EGFR           | mean_absolute_error |  15.970615 |
|  3 | test       | EGFR           | pearsonr            |   0.689681 |
|  4 | test       | EGFR           | explained_var       |   0.475520 |
|  5 | test       | EGFR           | r2                  |   0.468430 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.696206 |
|  1 | test       | CLS_KIT        | f1          | 0.594595 |
|  2 | test       | CLS_KIT        | accuracy    | 0.870690 |
|  3 | test       | CLS_KIT        | mcc         | 0.534453 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.841876 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.520925 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 834.508338 |
|  1 | test       | KIT            | spearmanr           |   0.522774 |
|  2 | test       | KIT            | mean_absolute_error |  22.444909 |
|  3 | test       | KIT            | pearsonr            |   0.595017 |
|  4 | test       | KIT            | explained_var       |   0.347634 |
|  5 | test       | KIT            | r2                  |   0.308428 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.792116 |
|  1 | test       | CLS_RET        | f1          | 0.000000 |
|  2 | test       | CLS_RET        | accuracy    | 0.839623 |
|  3 | test       | CLS_RET        | mcc         | 0.000000 |
|  4 | test       | CLS_RET        | roc_auc     | 0.901520 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 675.534294 |
|  1 | test       | RET            | spearmanr           |   0.661430 |
|  2 | test       | RET            | mean_absolute_error |  19.522591 |
|  3 | test       | RET            | pearsonr            |   0.736059 |
|  4 | test       | RET            | explained_var       |   0.533792 |
|  5 | test       | RET            | r2                  |   0.431084 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.854662 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.903651 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.659129 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.431447 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.398157 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.595498 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.534978 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.712347 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.610646 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.938261 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.337359 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.818557 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.600548 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.470015 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.931951 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.614065 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.544352 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.7095113098919151,
    "polaris/adme-fang-hppb-1": 0.7269114045367829,
    "polaris/adme-fang-perm-1": 0.809369052523266,
    "polaris/adme-fang-rclint-1": 0.7299926898806101,
    "polaris/adme-fang-rppb-1": 0.7708642831888537,
    "polaris/adme-fang-solu-1": 0.6656207079155612,
    "polaris/pkis2-egfr-wt-reg-v2": 428.3226434243087,
    "polaris/pkis2-kit-wt-cls-v2": 0.696206312057873,
    "polaris/pkis2-kit-wt-reg-v2": 834.5083383968441,
    "polaris/pkis2-ret-wt-cls-v2": 0.7921162810612434,
    "polaris/pkis2-ret-wt-reg-v2": 675.534294261587,
    "tdcommons/ames": 0.8546623196068066,
    "tdcommons/bbb-martins": 0.9036507191994998,
    "tdcommons/bioavailability-ma": 0.6591286997006984,
    "tdcommons/caco2-wang": 0.4314474908336262,
    "tdcommons/clearance-hepatocyte-az": 0.39815693647357947,
    "tdcommons/clearance-microsome-az": 0.5954979817810202,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.5349776180655845,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7123470358909432,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6106464737793853,
    "tdcommons/dili": 0.9382608695652175,
    "tdcommons/half-life-obach": 0.337359008988538,
    "tdcommons/herg": 0.8185567010309278,
    "tdcommons/ld50-zhu": 0.6005481859569782,
    "tdcommons/lipophilicity-astrazeneca": 0.4700145710479645,
    "tdcommons/pgp-broccatelli": 0.9319514796054386,
    "tdcommons/ppbr-az": 7.614064994907549,
    "tdcommons/vdss-lombardo": 0.5443517006689753,
}
```

## Random Seed 117

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.696313 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           | 0.704729 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.349523 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.207069 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.472779 |
|  5 | test       | LOG_HLM_CLint  | r2                  | 0.466881 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.686906 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.656123 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.587048 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.456681 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.246261 |
|  5 | test       | LOG_HPPB       | r2                  | 0.245952 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.807211 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.802423 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.312764 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.191348 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.644857 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.613746 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.735507 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.741468 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.406932 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.264296 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.533447 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.531840 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_RPPB       | pearsonr            | -0.065793 |
|  1 | test       | LOG_RPPB       | spearmanr           | -0.129565 |
|  2 | test       | LOG_RPPB       | mean_absolute_error |  0.811917 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |  0.907185 |
|  4 | test       | LOG_RPPB       | explained_var       | -0.000455 |
|  5 | test       | LOG_RPPB       | r2                  | -0.021051 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.675030 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           | 0.582509 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.365701 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.310684 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.450189 |
|  5 | test       | LOG_SOLUBILITY | r2                  | 0.426972 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 422.860992 |
|  1 | test       | EGFR           | spearmanr           |   0.406242 |
|  2 | test       | EGFR           | mean_absolute_error |  15.931027 |
|  3 | test       | EGFR           | pearsonr            |   0.693098 |
|  4 | test       | EGFR           | explained_var       |   0.478750 |
|  5 | test       | EGFR           | r2                  |   0.475208 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.741411 |
|  1 | test       | CLS_KIT        | f1          | 0.666667 |
|  2 | test       | CLS_KIT        | accuracy    | 0.896552 |
|  3 | test       | CLS_KIT        | mcc         | 0.630797 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.845261 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.608989 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 852.914753 |
|  1 | test       | KIT            | spearmanr           |   0.492816 |
|  2 | test       | KIT            | mean_absolute_error |  22.460834 |
|  3 | test       | KIT            | pearsonr            |   0.591810 |
|  4 | test       | KIT            | explained_var       |   0.344508 |
|  5 | test       | KIT            | r2                  |   0.293175 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.794934 |
|  1 | test       | CLS_RET        | f1          | 0.592593 |
|  2 | test       | CLS_RET        | accuracy    | 0.896226 |
|  3 | test       | CLS_RET        | mcc         | 0.562567 |
|  4 | test       | CLS_RET        | roc_auc     | 0.909451 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.537669 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 670.298813 |
|  1 | test       | RET            | spearmanr           |   0.658276 |
|  2 | test       | RET            | mean_absolute_error |  19.379194 |
|  3 | test       | RET            | pearsonr            |   0.719380 |
|  4 | test       | RET            | explained_var       |   0.512714 |
|  5 | test       | RET            | r2                  |   0.435493 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.853725 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.895325 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.715663 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.357352 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.393916 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.609628 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.551996 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.728558 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.640710 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.936087 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.217044 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.791605 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.531771 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.469207 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.935284 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.964997 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.548972 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.6963134660870713,
    "polaris/adme-fang-hppb-1": 0.6869059659323481,
    "polaris/adme-fang-perm-1": 0.8072109354899042,
    "polaris/adme-fang-rclint-1": 0.7355073779897137,
    "polaris/adme-fang-rppb-1": -0.06579334742067024,
    "polaris/adme-fang-solu-1": 0.6750297752383472,
    "polaris/pkis2-egfr-wt-reg-v2": 422.86099226285864,
    "polaris/pkis2-kit-wt-cls-v2": 0.7414112170864187,
    "polaris/pkis2-kit-wt-reg-v2": 852.9147526167649,
    "polaris/pkis2-ret-wt-cls-v2": 0.7949336483073507,
    "polaris/pkis2-ret-wt-reg-v2": 670.2988132527113,
    "tdcommons/ames": 0.8537253519747793,
    "tdcommons/bbb-martins": 0.8953252032520325,
    "tdcommons/bioavailability-ma": 0.7156634519454605,
    "tdcommons/caco2-wang": 0.35735187825981396,
    "tdcommons/clearance-hepatocyte-az": 0.39391593847545103,
    "tdcommons/clearance-microsome-az": 0.6096278165118416,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.5519964373949917,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7285582009189346,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6407097649186257,
    "tdcommons/dili": 0.9360869565217391,
    "tdcommons/half-life-obach": 0.21704368617545847,
    "tdcommons/herg": 0.7916053019145803,
    "tdcommons/ld50-zhu": 0.5317711961595227,
    "tdcommons/lipophilicity-astrazeneca": 0.4692071360406422,
    "tdcommons/pgp-broccatelli": 0.9352839242868568,
    "tdcommons/ppbr-az": 7.964997111475745,
    "tdcommons/vdss-lombardo": 0.548971921919205,
}
```

## Random Seed 709

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.698511 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           | 0.703987 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.350476 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.206152 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.477768 |
|  5 | test       | LOG_HLM_CLint  | r2                  | 0.469242 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.722908 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.701811 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.585564 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.446129 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.265986 |
|  5 | test       | LOG_HPPB       | r2                  | 0.263374 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.810036 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.806288 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.308106 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.189390 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.648555 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.617696 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.725905 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.730160 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.410493 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.271690 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.521745 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.518744 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.728050 |
|  1 | test       | LOG_RPPB       | spearmanr           | 0.750435 |
|  2 | test       | LOG_RPPB       | mean_absolute_error | 0.700943 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.720755 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.196930 |
|  5 | test       | LOG_RPPB       | r2                  | 0.188780 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.687078 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           | 0.560023 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.376316 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.313247 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.442837 |
|  5 | test       | LOG_SOLUBILITY | r2                  | 0.422243 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 425.948482 |
|  1 | test       | EGFR           | spearmanr           |   0.426968 |
|  2 | test       | EGFR           | mean_absolute_error |  15.914565 |
|  3 | test       | EGFR           | pearsonr            |   0.689749 |
|  4 | test       | EGFR           | explained_var       |   0.475010 |
|  5 | test       | EGFR           | r2                  |   0.471376 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.689755 |
|  1 | test       | CLS_KIT        | f1          | 0.650000 |
|  2 | test       | CLS_KIT        | accuracy    | 0.879310 |
|  3 | test       | CLS_KIT        | mcc         | 0.582211 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.842843 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.577963 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 806.962670 |
|  1 | test       | KIT            | spearmanr           |   0.526322 |
|  2 | test       | KIT            | mean_absolute_error |  22.049973 |
|  3 | test       | KIT            | pearsonr            |   0.606645 |
|  4 | test       | KIT            | explained_var       |   0.365317 |
|  5 | test       | KIT            | r2                  |   0.331256 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.736693 |
|  1 | test       | CLS_RET        | f1          | 0.000000 |
|  2 | test       | CLS_RET        | accuracy    | 0.839623 |
|  3 | test       | CLS_RET        | mcc         | 0.000000 |
|  4 | test       | CLS_RET        | roc_auc     | 0.879709 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 717.116436 |
|  1 | test       | RET            | spearmanr           |   0.665019 |
|  2 | test       | RET            | mean_absolute_error |  19.596693 |
|  3 | test       | RET            | pearsonr            |   0.705620 |
|  4 | test       | RET            | explained_var       |   0.496036 |
|  5 | test       | RET            | r2                  |   0.396064 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.850745 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.903143 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.663785 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.407648 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.387857 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.607734 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.541363 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.705154 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.635963 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.940000 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.301172 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.809720 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.548038 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.459856 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.932418 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.860068 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.528452 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.6985113467322661,
    "polaris/adme-fang-hppb-1": 0.7229081772876722,
    "polaris/adme-fang-perm-1": 0.8100356220843603,
    "polaris/adme-fang-rclint-1": 0.7259053723397617,
    "polaris/adme-fang-rppb-1": 0.7280497013810255,
    "polaris/adme-fang-solu-1": 0.6870780071928844,
    "polaris/pkis2-egfr-wt-reg-v2": 425.9484824698469,
    "polaris/pkis2-kit-wt-cls-v2": 0.6897548561166393,
    "polaris/pkis2-kit-wt-reg-v2": 806.9626700588625,
    "polaris/pkis2-ret-wt-cls-v2": 0.7366925321146133,
    "polaris/pkis2-ret-wt-reg-v2": 717.1164355904665,
    "tdcommons/ames": 0.8507450703949558,
    "tdcommons/bbb-martins": 0.9031425891181988,
    "tdcommons/bioavailability-ma": 0.6637845028267376,
    "tdcommons/caco2-wang": 0.4076482968072913,
    "tdcommons/clearance-hepatocyte-az": 0.38785692855216347,
    "tdcommons/clearance-microsome-az": 0.6077344790411915,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.5413631925066262,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7051535334792296,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6359629294755876,
    "tdcommons/dili": 0.9400000000000001,
    "tdcommons/half-life-obach": 0.301171849700981,
    "tdcommons/herg": 0.809720176730486,
    "tdcommons/ld50-zhu": 0.5480384001822207,
    "tdcommons/lipophilicity-astrazeneca": 0.4598560811678568,
    "tdcommons/pgp-broccatelli": 0.9324180218608371,
    "tdcommons/ppbr-az": 7.860067609537906,
    "tdcommons/vdss-lombardo": 0.5284524273497039,
}
```

## Random Seed 1701

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.692106 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           | 0.692229 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.357167 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.210816 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.459538 |
|  5 | test       | LOG_HLM_CLint  | r2                  | 0.457232 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.695312 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.634731 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.602009 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.463391 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.242431 |
|  5 | test       | LOG_HPPB       | r2                  | 0.234873 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.811925 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.806397 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.312782 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.187470 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.652290 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.621572 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.726265 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.731588 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.415316 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.269544 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.522981 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.522544 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.759218 |
|  1 | test       | LOG_RPPB       | spearmanr           | 0.779130 |
|  2 | test       | LOG_RPPB       | mean_absolute_error | 0.687280 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.723058 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.186396 |
|  5 | test       | LOG_RPPB       | r2                  | 0.186187 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.675321 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           | 0.584275 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.361940 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.306238 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.455005 |
|  5 | test       | LOG_SOLUBILITY | r2                  | 0.435172 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 457.536847 |
|  1 | test       | EGFR           | spearmanr           |   0.427928 |
|  2 | test       | EGFR           | mean_absolute_error |  16.666451 |
|  3 | test       | EGFR           | pearsonr            |   0.689610 |
|  4 | test       | EGFR           | explained_var       |   0.435179 |
|  5 | test       | EGFR           | r2                  |   0.432173 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.628046 |
|  1 | test       | CLS_KIT        | f1          | 0.558140 |
|  2 | test       | CLS_KIT        | accuracy    | 0.836207 |
|  3 | test       | CLS_KIT        | mcc         | 0.457864 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.815764 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.457677 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 888.249868 |
|  1 | test       | KIT            | spearmanr           |   0.475408 |
|  2 | test       | KIT            | mean_absolute_error |  22.498627 |
|  3 | test       | KIT            | pearsonr            |   0.577049 |
|  4 | test       | KIT            | explained_var       |   0.317804 |
|  5 | test       | KIT            | r2                  |   0.263892 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.852899 |
|  1 | test       | CLS_RET        | f1          | 0.521739 |
|  2 | test       | CLS_RET        | accuracy    | 0.896226 |
|  3 | test       | CLS_RET        | mcc         | 0.560462 |
|  4 | test       | CLS_RET        | roc_auc     | 0.920687 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.478066 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 675.628962 |
|  1 | test       | RET            | spearmanr           |   0.678662 |
|  2 | test       | RET            | mean_absolute_error |  19.472383 |
|  3 | test       | RET            | pearsonr            |   0.730014 |
|  4 | test       | RET            | explained_var       |   0.524942 |
|  5 | test       | RET            | r2                  |   0.431004 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.850309 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.905195 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.706019 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.375696 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.396772 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.600734 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.549180 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.424530 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.631668 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.946522 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.353344 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.831959 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.535691 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.475068 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.935151 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.477086 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.544983 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.6921056458640509,
    "polaris/adme-fang-hppb-1": 0.695311885232274,
    "polaris/adme-fang-perm-1": 0.8119253207023566,
    "polaris/adme-fang-rclint-1": 0.7262650011083602,
    "polaris/adme-fang-rppb-1": 0.7592182343868922,
    "polaris/adme-fang-solu-1": 0.675320569260524,
    "polaris/pkis2-egfr-wt-reg-v2": 457.53684698104075,
    "polaris/pkis2-kit-wt-cls-v2": 0.6280458863982097,
    "polaris/pkis2-kit-wt-reg-v2": 888.2498683737037,
    "polaris/pkis2-ret-wt-cls-v2": 0.8528992949161016,
    "polaris/pkis2-ret-wt-reg-v2": 675.6289619460299,
    "tdcommons/ames": 0.850309385341401,
    "tdcommons/bbb-martins": 0.9051946529080676,
    "tdcommons/bioavailability-ma": 0.7060192883272364,
    "tdcommons/caco2-wang": 0.3756959977165474,
    "tdcommons/clearance-hepatocyte-az": 0.3967721436769553,
    "tdcommons/clearance-microsome-az": 0.6007337231427026,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.5491796324564935,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.4245296169392793,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6316681735985534,
    "tdcommons/dili": 0.9465217391304348,
    "tdcommons/half-life-obach": 0.35334383970604827,
    "tdcommons/herg": 0.8319587628865979,
    "tdcommons/ld50-zhu": 0.5356909117137305,
    "tdcommons/lipophilicity-astrazeneca": 0.4750676934605553,
    "tdcommons/pgp-broccatelli": 0.9351506264996001,
    "tdcommons/ppbr-az": 7.477085904580323,
    "tdcommons/vdss-lombardo": 0.5449832864642312,
}
```

## Random Seed 9001

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.695205 |
|  1 | test       | LOG_HLM_CLint  | spearmanr           | 0.696662 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.352446 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.210479 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.462423 |
|  5 | test       | LOG_HLM_CLint  | r2                  | 0.458101 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.708138 |
|  1 | test       | LOG_HPPB       | spearmanr           | 0.679502 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.583610 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.439274 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.276403 |
|  5 | test       | LOG_HPPB       | r2                  | 0.274694 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.806229 |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.802121 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.310074 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.191347 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.643211 |
|  5 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.613747 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.735288 |
|  1 | test       | LOG_RLM_CLint  | spearmanr           | 0.743895 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.401679 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.261625 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.538894 |
|  5 | test       | LOG_RLM_CLint  | r2                  | 0.536573 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.759899 |
|  1 | test       | LOG_RPPB       | spearmanr           | 0.760870 |
|  2 | test       | LOG_RPPB       | mean_absolute_error | 0.680288 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.703393 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.209308 |
|  5 | test       | LOG_RPPB       | r2                  | 0.208321 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.675681 |
|  1 | test       | LOG_SOLUBILITY | spearmanr           | 0.573575 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.371572 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.313277 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.445326 |
|  5 | test       | LOG_SOLUBILITY | r2                  | 0.422189 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 428.101175 |
|  1 | test       | EGFR           | spearmanr           |   0.417075 |
|  2 | test       | EGFR           | mean_absolute_error |  16.112061 |
|  3 | test       | EGFR           | pearsonr            |   0.691715 |
|  4 | test       | EGFR           | explained_var       |   0.477999 |
|  5 | test       | EGFR           | r2                  |   0.468704 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.706377 |
|  1 | test       | CLS_KIT        | f1          | 0.666667 |
|  2 | test       | CLS_KIT        | accuracy    | 0.896552 |
|  3 | test       | CLS_KIT        | mcc         | 0.630797 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.837041 |
|  5 | test       | CLS_KIT        | cohen_kappa | 0.608989 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 842.759319 |
|  1 | test       | KIT            | spearmanr           |   0.511612 |
|  2 | test       | KIT            | mean_absolute_error |  22.535421 |
|  3 | test       | KIT            | pearsonr            |   0.600132 |
|  4 | test       | KIT            | explained_var       |   0.357654 |
|  5 | test       | KIT            | r2                  |   0.301591 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.789453 |
|  1 | test       | CLS_RET        | f1          | 0.111111 |
|  2 | test       | CLS_RET        | accuracy    | 0.849057 |
|  3 | test       | CLS_RET        | mcc         | 0.223293 |
|  4 | test       | CLS_RET        | roc_auc     | 0.899537 |
|  5 | test       | CLS_RET        | cohen_kappa | 0.094984 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 818.166693 |
|  1 | test       | RET            | spearmanr           |   0.670795 |
|  2 | test       | RET            | mean_absolute_error |  20.881644 |
|  3 | test       | RET            | pearsonr            |   0.725691 |
|  4 | test       | RET            | explained_var       |   0.431703 |
|  5 | test       | RET            | r2                  |   0.310962 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.852035 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.902322 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.718989 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.436327 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.418434 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.602326 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.510368 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.723539 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.626921 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.943478 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.296514 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.802062 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.537183 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.459513 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.935351 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.554365 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.535113 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.69520520391893,
    "polaris/adme-fang-hppb-1": 0.7081376063035631,
    "polaris/adme-fang-perm-1": 0.8062293521210256,
    "polaris/adme-fang-rclint-1": 0.7352881349334973,
    "polaris/adme-fang-rppb-1": 0.7598992905738319,
    "polaris/adme-fang-solu-1": 0.6756806017070445,
    "polaris/pkis2-egfr-wt-reg-v2": 428.10117454474187,
    "polaris/pkis2-kit-wt-cls-v2": 0.7063769111915843,
    "polaris/pkis2-kit-wt-reg-v2": 842.7593194501724,
    "polaris/pkis2-ret-wt-cls-v2": 0.7894533560865311,
    "polaris/pkis2-ret-wt-reg-v2": 818.1666934239435,
    "tdcommons/ames": 0.8520354814075074,
    "tdcommons/bbb-martins": 0.9023217636022514,
    "tdcommons/bioavailability-ma": 0.7189890256069171,
    "tdcommons/caco2-wang": 0.4363270676068987,
    "tdcommons/clearance-hepatocyte-az": 0.41843441372383783,
    "tdcommons/clearance-microsome-az": 0.6023255143532259,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.510367818218236,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7235391776964818,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6269213381555153,
    "tdcommons/dili": 0.9434782608695653,
    "tdcommons/half-life-obach": 0.296514458762445,
    "tdcommons/herg": 0.802061855670103,
    "tdcommons/ld50-zhu": 0.5371828515287665,
    "tdcommons/lipophilicity-astrazeneca": 0.45951334973743985,
    "tdcommons/pgp-broccatelli": 0.9353505731804852,
    "tdcommons/ppbr-az": 7.554364500369923,
    "tdcommons/vdss-lombardo": 0.5351129131099605,
}
```
