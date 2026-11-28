# Atom-JEPA 2D Results (pretrained impl)
timestamp: 2026-11-28T09:23:49.921219
provenance: Atom-JEPA 2D PATCH-B (recipe-B patch views) sweep (frozen per-family configs, models/atomjepa_2d/atomjepa2d_sweep_config.yaml), ckpt models/atomjepa_2d/output/pretrain_patchb/encoder_step684000.pt (RIGR D-MPNN d_h 2048 depth 6, recipe-B p-recipe-b 1.0 joint, 684k steps x bs256 = 175.1M samples on the 18.9M Uni-Mol corpus), sweep dir models/atomjepa_2d/output/sweep_patchb_full (commits 485fed8 sweep / d793906 phase-G2 status, 290/290 cells, 0 failures, verify PASS, seeds 42/117/709/1701/9001), date 2026-11-28. Fine-tune recipe: paper H.1.4 (AdamW enc 5e-5 head x10, 10-ep encoder freeze, Huber/BCE, EMA 0.99, early-stop patience 10). Arm comparison: models/atomjepa_2d/output/sweep_patchb_full/patchb_vs_ego.md
## Random Seed 42

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.678531 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.418032 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.678523 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.226042 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.432021 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.369032 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.682322 |
|  1 | test       | LOG_HPPB       | r2                  | 0.282907 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.672779 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.434299 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.326993 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.595284 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.790218 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.603428 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.781871 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.196459 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.623985 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.319318 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.719871 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.504855 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.722436 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.279531 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.506399 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.425164 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.718979 |
|  1 | test       | LOG_RPPB       | r2                  | 0.275829 |
|  2 | test       | LOG_RPPB       | spearmanr           | 0.764348 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.643413 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.275910 |
|  5 | test       | LOG_RPPB       | mean_absolute_error | 0.633617 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.654180 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.405976 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.576078 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.322067 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.426623 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.380976 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 424.326600 |
|  1 | test       | EGFR           | r2                  |   0.473389 |
|  2 | test       | EGFR           | spearmanr           |   0.429258 |
|  3 | test       | EGFR           | explained_var       |   0.483634 |
|  4 | test       | EGFR           | mean_absolute_error |  16.064666 |
|  5 | test       | EGFR           | pearsonr            |   0.695708 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.698468 |
|  1 | test       | CLS_KIT        | mcc         | 0.593986 |
|  2 | test       | CLS_KIT        | roc_auc     | 0.808994 |
|  3 | test       | CLS_KIT        | accuracy    | 0.887931 |
|  4 | test       | CLS_KIT        | cohen_kappa | 0.549043 |
|  5 | test       | CLS_KIT        | f1          | 0.606061 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 973.195222 |
|  1 | test       | KIT            | r2                  |   0.193496 |
|  2 | test       | KIT            | spearmanr           |   0.482719 |
|  3 | test       | KIT            | explained_var       |   0.322123 |
|  4 | test       | KIT            | mean_absolute_error |  23.275235 |
|  5 | test       | KIT            | pearsonr            |   0.577949 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.667457 |
|  1 | test       | CLS_RET        | mcc         | 0.000000 |
|  2 | test       | CLS_RET        | roc_auc     | 0.879709 |
|  3 | test       | CLS_RET        | accuracy    | 0.839623 |
|  4 | test       | CLS_RET        | cohen_kappa | 0.000000 |
|  5 | test       | CLS_RET        | f1          | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 781.800751 |
|  1 | test       | RET            | r2                  |   0.341589 |
|  2 | test       | RET            | spearmanr           |   0.627157 |
|  3 | test       | RET            | explained_var       |   0.476687 |
|  4 | test       | RET            | mean_absolute_error |  21.391431 |
|  5 | test       | RET            | pearsonr            |   0.691625 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.857121 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.918543 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.706684 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.465047 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.403570 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.605957 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.516514 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.725177 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.621496 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.926522 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.352721 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.824006 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.629034 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.472178 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.939816 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.758539 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.522360 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.6785308432231776,
    "polaris/adme-fang-hppb-1": 0.682322400346212,
    "polaris/adme-fang-perm-1": 0.790217710483008,
    "polaris/adme-fang-rclint-1": 0.7198711498226087,
    "polaris/adme-fang-rppb-1": 0.7189793624478436,
    "polaris/adme-fang-solu-1": 0.6541800299383322,
    "polaris/pkis2-egfr-wt-reg-v2": 424.32660043750445,
    "polaris/pkis2-kit-wt-cls-v2": 0.698467701228322,
    "polaris/pkis2-kit-wt-reg-v2": 973.1952220398779,
    "polaris/pkis2-ret-wt-cls-v2": 0.6674571420611453,
    "polaris/pkis2-ret-wt-reg-v2": 781.8007510130159,
    "tdcommons/ames": 0.8571207581899,
    "tdcommons/bbb-martins": 0.9185428392745466,
    "tdcommons/bioavailability-ma": 0.7066844030595278,
    "tdcommons/caco2-wang": 0.46504746476715425,
    "tdcommons/clearance-hepatocyte-az": 0.4035704175559576,
    "tdcommons/clearance-microsome-az": 0.6059569191289711,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.5165137520124711,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7251766296623758,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6214963833634719,
    "tdcommons/dili": 0.9265217391304348,
    "tdcommons/half-life-obach": 0.35272065833090527,
    "tdcommons/herg": 0.8240058910162003,
    "tdcommons/ld50-zhu": 0.6290340204290512,
    "tdcommons/lipophilicity-astrazeneca": 0.4721775557427179,
    "tdcommons/pgp-broccatelli": 0.9398160490535857,
    "tdcommons/ppbr-az": 7.758539234905208,
    "tdcommons/vdss-lombardo": 0.522360389681454,
}
```

## Random Seed 117

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.659525 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.406940 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.670308 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.230350 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.424047 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.383575 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.661811 |
|  1 | test       | LOG_HPPB       | r2                  | 0.273581 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.625411 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.439948 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.284715 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.591192 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.791997 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.599011 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.787039 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.198647 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.625654 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.322232 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.706260 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.493840 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.708830 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.285749 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.495159 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.427007 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.708462 |
|  1 | test       | LOG_RPPB       | r2                  | 0.235473 |
|  2 | test       | LOG_RPPB       | spearmanr           | 0.775652 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.679269 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.238895 |
|  5 | test       | LOG_RPPB       | mean_absolute_error | 0.666549 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.663428 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.427833 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.569446 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.310217 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.439900 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.370528 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 426.279181 |
|  1 | test       | EGFR           | r2                  |   0.470966 |
|  2 | test       | EGFR           | spearmanr           |   0.414128 |
|  3 | test       | EGFR           | explained_var       |   0.479238 |
|  4 | test       | EGFR           | mean_absolute_error |  16.157432 |
|  5 | test       | EGFR           | pearsonr            |   0.693311 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.732847 |
|  1 | test       | CLS_KIT        | mcc         | 0.517290 |
|  2 | test       | CLS_KIT        | roc_auc     | 0.818182 |
|  3 | test       | CLS_KIT        | accuracy    | 0.870690 |
|  4 | test       | CLS_KIT        | cohen_kappa | 0.456250 |
|  5 | test       | CLS_KIT        | f1          | 0.516129 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 957.315285 |
|  1 | test       | KIT            | r2                  |   0.206656 |
|  2 | test       | KIT            | spearmanr           |   0.472723 |
|  3 | test       | KIT            | explained_var       |   0.300474 |
|  4 | test       | KIT            | mean_absolute_error |  23.245132 |
|  5 | test       | KIT            | pearsonr            |   0.565043 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.735114 |
|  1 | test       | CLS_RET        | mcc         | 0.562567 |
|  2 | test       | CLS_RET        | roc_auc     | 0.897555 |
|  3 | test       | CLS_RET        | accuracy    | 0.896226 |
|  4 | test       | CLS_RET        | cohen_kappa | 0.537669 |
|  5 | test       | CLS_RET        | f1          | 0.592593 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 738.024229 |
|  1 | test       | RET            | r2                  |   0.378456 |
|  2 | test       | RET            | spearmanr           |   0.619928 |
|  3 | test       | RET            | explained_var       |   0.457864 |
|  4 | test       | RET            | mean_absolute_error |  20.879432 |
|  5 | test       | RET            | pearsonr            |   0.678020 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.857681 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.908576 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.748919 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.370417 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.410864 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.603068 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.496289 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.750950 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.648508 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.916522 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.235547 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.781296 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.550644 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.474620 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.943148 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.877720 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.459002 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.6595247590335042,
    "polaris/adme-fang-hppb-1": 0.6618105835810598,
    "polaris/adme-fang-perm-1": 0.7919968808152352,
    "polaris/adme-fang-rclint-1": 0.7062595460101259,
    "polaris/adme-fang-rppb-1": 0.7084623878561688,
    "polaris/adme-fang-solu-1": 0.6634281524805641,
    "polaris/pkis2-egfr-wt-reg-v2": 426.2791810583267,
    "polaris/pkis2-kit-wt-cls-v2": 0.7328468303381666,
    "polaris/pkis2-kit-wt-reg-v2": 957.3152852714801,
    "polaris/pkis2-ret-wt-cls-v2": 0.7351140306127518,
    "polaris/pkis2-ret-wt-reg-v2": 738.0242291329874,
    "tdcommons/ames": 0.857680784820537,
    "tdcommons/bbb-martins": 0.9085756722951844,
    "tdcommons/bioavailability-ma": 0.7489191885600267,
    "tdcommons/caco2-wang": 0.37041676925364075,
    "tdcommons/clearance-hepatocyte-az": 0.4108642485376734,
    "tdcommons/clearance-microsome-az": 0.603068316719523,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.496288915501056,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7509502526282134,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.648508137432188,
    "tdcommons/dili": 0.9165217391304348,
    "tdcommons/half-life-obach": 0.2355473509559554,
    "tdcommons/herg": 0.7812960235640648,
    "tdcommons/ld50-zhu": 0.5506436114820963,
    "tdcommons/lipophilicity-astrazeneca": 0.4746201827242261,
    "tdcommons/pgp-broccatelli": 0.9431484937350041,
    "tdcommons/ppbr-az": 7.877720220084694,
    "tdcommons/vdss-lombardo": 0.45900195030895957,
}
```

## Random Seed 709

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.668371 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.407950 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.670864 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.229958 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.421854 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.369447 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.663617 |
|  1 | test       | LOG_HPPB       | r2                  | 0.304174 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.654290 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.421419 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.322696 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.581448 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.784650 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.588588 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.785737 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.203811 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.614865 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.318658 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.722247 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.511962 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.720480 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.275519 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.513465 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.416899 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.682722 |
|  1 | test       | LOG_RPPB       | r2                  | 0.250730 |
|  2 | test       | LOG_RPPB       | spearmanr           | 0.724348 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.665713 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.252542 |
|  5 | test       | LOG_RPPB       | mean_absolute_error | 0.649858 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.650843 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.377315 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.530110 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.337607 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.397435 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.395408 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 421.298712 |
|  1 | test       | EGFR           | r2                  |   0.477147 |
|  2 | test       | EGFR           | spearmanr           |   0.438508 |
|  3 | test       | EGFR           | explained_var       |   0.488207 |
|  4 | test       | EGFR           | mean_absolute_error |  15.903312 |
|  5 | test       | EGFR           | pearsonr            |   0.698894 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.726458 |
|  1 | test       | CLS_KIT        | mcc         | 0.629938 |
|  2 | test       | CLS_KIT        | roc_auc     | 0.821567 |
|  3 | test       | CLS_KIT        | accuracy    | 0.896552 |
|  4 | test       | CLS_KIT        | cohen_kappa | 0.592506 |
|  5 | test       | CLS_KIT        | f1          | 0.647059 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 905.131544 |
|  1 | test       | KIT            | r2                  |   0.249902 |
|  2 | test       | KIT            | spearmanr           |   0.485624 |
|  3 | test       | KIT            | explained_var       |   0.347889 |
|  4 | test       | KIT            | mean_absolute_error |  22.475486 |
|  5 | test       | KIT            | pearsonr            |   0.600822 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.541266 |
|  1 | test       | CLS_RET        | mcc         | 0.000000 |
|  2 | test       | CLS_RET        | roc_auc     | 0.751487 |
|  3 | test       | CLS_RET        | accuracy    | 0.839623 |
|  4 | test       | CLS_RET        | cohen_kappa | 0.000000 |
|  5 | test       | CLS_RET        | f1          | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 779.777414 |
|  1 | test       | RET            | r2                  |   0.343293 |
|  2 | test       | RET            | spearmanr           |   0.633201 |
|  3 | test       | RET            | explained_var       |   0.443288 |
|  4 | test       | RET            | mean_absolute_error |  20.685030 |
|  5 | test       | RET            | pearsonr            |   0.666018 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.851532 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.912093 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.701363 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.412296 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.396878 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.605977 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.486426 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.717714 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.657211 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.934348 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.245138 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.786598 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.586488 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.469294 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.939549 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.646424 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.518844 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.6683709413108135,
    "polaris/adme-fang-hppb-1": 0.6636167446703838,
    "polaris/adme-fang-perm-1": 0.7846499347064948,
    "polaris/adme-fang-rclint-1": 0.7222468267052535,
    "polaris/adme-fang-rppb-1": 0.6827219858122051,
    "polaris/adme-fang-solu-1": 0.6508430023589057,
    "polaris/pkis2-egfr-wt-reg-v2": 421.298712233861,
    "polaris/pkis2-kit-wt-cls-v2": 0.7264584805350187,
    "polaris/pkis2-kit-wt-reg-v2": 905.1315436200756,
    "polaris/pkis2-ret-wt-cls-v2": 0.5412658407329782,
    "polaris/pkis2-ret-wt-reg-v2": 779.7774135642178,
    "tdcommons/ames": 0.851532240693963,
    "tdcommons/bbb-martins": 0.9120934959349593,
    "tdcommons/bioavailability-ma": 0.7013634852011973,
    "tdcommons/caco2-wang": 0.41229608627681524,
    "tdcommons/clearance-hepatocyte-az": 0.3968780885869844,
    "tdcommons/clearance-microsome-az": 0.6059768029509766,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.4864259751929391,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7177138228518767,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6572106690777577,
    "tdcommons/dili": 0.9343478260869564,
    "tdcommons/half-life-obach": 0.24513833310662,
    "tdcommons/herg": 0.78659793814433,
    "tdcommons/ld50-zhu": 0.5864882520358198,
    "tdcommons/lipophilicity-astrazeneca": 0.46929382839089345,
    "tdcommons/pgp-broccatelli": 0.9395494534790723,
    "tdcommons/ppbr-az": 7.646424057197911,
    "tdcommons/vdss-lombardo": 0.5188443078900519,
}
```

## Random Seed 1701

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.681866 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.424585 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.680152 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.223497 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.447390 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.367781 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.685459 |
|  1 | test       | LOG_HPPB       | r2                  | 0.273851 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.695087 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.439784 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.317258 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.597860 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.789726 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.583237 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.790938 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.206461 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.618658 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.326150 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.719564 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.509199 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.722700 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.277079 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.511147 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.421593 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |     Score |
|---:|:-----------|:---------------|:--------------------|----------:|
|  0 | test       | LOG_RPPB       | pearsonr            |  0.051111 |
|  1 | test       | LOG_RPPB       | r2                  | -0.022516 |
|  2 | test       | LOG_RPPB       | spearmanr           |  0.013043 |
|  3 | test       | LOG_RPPB       | mean_squared_error  |  0.908487 |
|  4 | test       | LOG_RPPB       | explained_var       |  0.000952 |
|  5 | test       | LOG_RPPB       | mean_absolute_error |  0.813078 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.670654 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.437307 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.582325 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.305080 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.449111 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.367560 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 451.934107 |
|  1 | test       | EGFR           | r2                  |   0.439127 |
|  2 | test       | EGFR           | spearmanr           |   0.389225 |
|  3 | test       | EGFR           | explained_var       |   0.445398 |
|  4 | test       | EGFR           | mean_absolute_error |  16.724857 |
|  5 | test       | EGFR           | pearsonr            |   0.685299 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.656610 |
|  1 | test       | CLS_KIT        | mcc         | 0.545670 |
|  2 | test       | CLS_KIT        | roc_auc     | 0.793037 |
|  3 | test       | CLS_KIT        | accuracy    | 0.870690 |
|  4 | test       | CLS_KIT        | cohen_kappa | 0.539195 |
|  5 | test       | CLS_KIT        | f1          | 0.615385 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 972.525280 |
|  1 | test       | KIT            | r2                  |   0.194051 |
|  2 | test       | KIT            | spearmanr           |   0.464192 |
|  3 | test       | KIT            | explained_var       |   0.295368 |
|  4 | test       | KIT            | mean_absolute_error |  23.123576 |
|  5 | test       | KIT            | pearsonr            |   0.560195 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.706112 |
|  1 | test       | CLS_RET        | mcc         | 0.000000 |
|  2 | test       | CLS_RET        | roc_auc     | 0.894911 |
|  3 | test       | CLS_RET        | accuracy    | 0.839623 |
|  4 | test       | CLS_RET        | cohen_kappa | 0.000000 |
|  5 | test       | CLS_RET        | f1          | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 782.185811 |
|  1 | test       | RET            | r2                  |   0.341265 |
|  2 | test       | RET            | spearmanr           |   0.620272 |
|  3 | test       | RET            | explained_var       |   0.459736 |
|  4 | test       | RET            | mean_absolute_error |  21.098909 |
|  5 | test       | RET            | pearsonr            |   0.679878 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.854193 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.918504 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.735949 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.341794 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.423892 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.584301 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.460867 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.401824 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.638449 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.936957 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.319614 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.810015 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.562871 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.471698 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.942549 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.702996 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.495047 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.681866387423665,
    "polaris/adme-fang-hppb-1": 0.6854586883980817,
    "polaris/adme-fang-perm-1": 0.7897259789607571,
    "polaris/adme-fang-rclint-1": 0.7195641756475178,
    "polaris/adme-fang-rppb-1": 0.05111056726876856,
    "polaris/adme-fang-solu-1": 0.6706536229205663,
    "polaris/pkis2-egfr-wt-reg-v2": 451.9341071555145,
    "polaris/pkis2-kit-wt-cls-v2": 0.656610406597476,
    "polaris/pkis2-kit-wt-reg-v2": 972.5252799460751,
    "polaris/pkis2-ret-wt-cls-v2": 0.7061123304749238,
    "polaris/pkis2-ret-wt-reg-v2": 782.1858111168809,
    "tdcommons/ames": 0.8541933462570248,
    "tdcommons/bbb-martins": 0.9185037523452158,
    "tdcommons/bioavailability-ma": 0.7359494512803458,
    "tdcommons/caco2-wang": 0.3417944507679028,
    "tdcommons/clearance-hepatocyte-az": 0.42389191328397935,
    "tdcommons/clearance-microsome-az": 0.5843011645280822,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.46086738299233054,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.40182395021232475,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6384493670886077,
    "tdcommons/dili": 0.9369565217391305,
    "tdcommons/half-life-obach": 0.31961360559847823,
    "tdcommons/herg": 0.8100147275405007,
    "tdcommons/ld50-zhu": 0.56287088841708,
    "tdcommons/lipophilicity-astrazeneca": 0.47169761970497315,
    "tdcommons/pgp-broccatelli": 0.9425486536923487,
    "tdcommons/ppbr-az": 7.702996163683841,
    "tdcommons/vdss-lombardo": 0.49504745825962887,
}
```

## Random Seed 9001

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.675516 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.413777 |
|  2 | test       | LOG_HLM_CLint  | spearmanr           | 0.676195 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.227695 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.430031 |
|  5 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.376076 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.663965 |
|  1 | test       | LOG_HPPB       | r2                  | 0.290564 |
|  2 | test       | LOG_HPPB       | spearmanr           | 0.655512 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.429662 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.312153 |
|  5 | test       | LOG_HPPB       | mean_absolute_error | 0.588194 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.786786 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.592223 |
|  2 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.784327 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.202010 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.617846 |
|  5 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.320222 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.721168 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.508265 |
|  2 | test       | LOG_RLM_CLint  | spearmanr           | 0.721646 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.277606 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.510961 |
|  5 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.417902 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.706608 |
|  1 | test       | LOG_RPPB       | r2                  | 0.249461 |
|  2 | test       | LOG_RPPB       | spearmanr           | 0.738261 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.666840 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.249578 |
|  5 | test       | LOG_RPPB       | mean_absolute_error | 0.641998 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.662939 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.419375 |
|  2 | test       | LOG_SOLUBILITY | spearmanr           | 0.578891 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.314802 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.436811 |
|  5 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.369061 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 438.802614 |
|  1 | test       | EGFR           | r2                  |   0.455423 |
|  2 | test       | EGFR           | spearmanr           |   0.402269 |
|  3 | test       | EGFR           | explained_var       |   0.469481 |
|  4 | test       | EGFR           | mean_absolute_error |  16.480616 |
|  5 | test       | EGFR           | pearsonr            |   0.685188 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.726375 |
|  1 | test       | CLS_KIT        | mcc         | 0.629938 |
|  2 | test       | CLS_KIT        | roc_auc     | 0.819149 |
|  3 | test       | CLS_KIT        | accuracy    | 0.896552 |
|  4 | test       | CLS_KIT        | cohen_kappa | 0.592506 |
|  5 | test       | CLS_KIT        | f1          | 0.647059 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 939.083053 |
|  1 | test       | KIT            | r2                  |   0.221766 |
|  2 | test       | KIT            | spearmanr           |   0.479487 |
|  3 | test       | KIT            | explained_var       |   0.334224 |
|  4 | test       | KIT            | mean_absolute_error |  23.008310 |
|  5 | test       | KIT            | pearsonr            |   0.583930 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.651985 |
|  1 | test       | CLS_RET        | mcc         | 0.223293 |
|  2 | test       | CLS_RET        | roc_auc     | 0.865829 |
|  3 | test       | CLS_RET        | accuracy    | 0.849057 |
|  4 | test       | CLS_RET        | cohen_kappa | 0.094984 |
|  5 | test       | CLS_RET        | f1          | 0.111111 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | mean_squared_error  | 1011.660558 |
|  1 | test       | RET            | r2                  |    0.148007 |
|  2 | test       | RET            | spearmanr           |    0.616592 |
|  3 | test       | RET            | explained_var       |    0.279640 |
|  4 | test       | RET            | mean_absolute_error |   22.802018 |
|  5 | test       | RET            | pearsonr            |    0.637364 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.855251 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.920263 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.748587 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.422357 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.427818 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.594873 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.436690 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.752369 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.631894 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.943043 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.300820 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.796318 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.565338 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.471165 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.944282 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.631649 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.480511 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.6755163635990719,
    "polaris/adme-fang-hppb-1": 0.6639650705188895,
    "polaris/adme-fang-perm-1": 0.7867859479964089,
    "polaris/adme-fang-rclint-1": 0.7211675336857433,
    "polaris/adme-fang-rppb-1": 0.7066075251489543,
    "polaris/adme-fang-solu-1": 0.6629388342414896,
    "polaris/pkis2-egfr-wt-reg-v2": 438.8026143918207,
    "polaris/pkis2-kit-wt-cls-v2": 0.7263748667469103,
    "polaris/pkis2-kit-wt-reg-v2": 939.0830525154448,
    "polaris/pkis2-ret-wt-cls-v2": 0.6519845160160893,
    "polaris/pkis2-ret-wt-reg-v2": 1011.6605576666947,
    "tdcommons/ames": 0.8552507391959897,
    "tdcommons/bbb-martins": 0.9202626641651033,
    "tdcommons/bioavailability-ma": 0.7485866311938809,
    "tdcommons/caco2-wang": 0.4223567840981956,
    "tdcommons/clearance-hepatocyte-az": 0.42781817827874785,
    "tdcommons/clearance-microsome-az": 0.5948728966683202,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.43669033073178254,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7523687235095714,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6318942133815552,
    "tdcommons/dili": 0.9430434782608696,
    "tdcommons/half-life-obach": 0.3008197719055954,
    "tdcommons/herg": 0.796318114874816,
    "tdcommons/ld50-zhu": 0.5653378137187158,
    "tdcommons/lipophilicity-astrazeneca": 0.4711653248809633,
    "tdcommons/pgp-broccatelli": 0.9442815249266862,
    "tdcommons/ppbr-az": 7.631648884945563,
    "tdcommons/vdss-lombardo": 0.4805113605895174,
}
```
