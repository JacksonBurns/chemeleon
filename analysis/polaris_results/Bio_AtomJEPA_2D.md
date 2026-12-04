# Atom-JEPA 2D Results (pretrained impl)
timestamp: 2026-12-04T10:43:18.937839
provenance: Chemprop-JEPA-BIO (Bio Atom-JEPA 2D) stage-2 sweep — ckpt models/atomjepa_2d/output/pretrain_bio_full/encoder_step52238.pt (10-epoch PCBA-bio2d stage-2, 1,337,298 train mols x bs256, 52,238 steps, seed 42, init from joint encoder_step684000.pt), frozen per-family configs models/atomjepa_2d/atomjepa2d_sweep_config.yaml, sweep dir (Estes) ~/model-development/chemeleon/models/atomjepa_2d/output/finetune/leaderboard_pretrained (local mirror models/atomjepa_2d/output/finetune_bio/leaderboard_pretrained), verify_sweep PASS 348/348 cells 0 failures, commit b84b916 (code) + 5e46640 (provenance), seeds 42/117/709/1701/9001, date 2026-12-04. Fine-tune recipe: paper H.1.4 (AdamW enc 5e-5 head x10, 10-ep encoder freeze, Huber/BCE, EMA 0.99, patience 10). Shuffle-control: shuffled-42 controls (58 cells) in the same sweep dir, results_*_pretrained_shuffled.json.
## Random Seed 42

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.746358 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.547935 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.321087 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.175586 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.548266 |
|  5 | test       | LOG_HLM_CLint  | spearmanr           | 0.749429 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.727614 |
|  1 | test       | LOG_HPPB       | r2                  | 0.322941 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.567771 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.410053 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.391311 |
|  5 | test       | LOG_HPPB       | spearmanr           | 0.732371 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.815898 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.639932 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.315150 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.178375 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.653002 |
|  5 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.814980 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.760883 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.573060 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.389460 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.241026 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.573194 |
|  5 | test       | LOG_RLM_CLint  | spearmanr           | 0.761318 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.772607 |
|  1 | test       | LOG_RPPB       | r2                  | 0.308739 |
|  2 | test       | LOG_RPPB       | mean_absolute_error | 0.637433 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.614173 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.318032 |
|  5 | test       | LOG_RPPB       | spearmanr           | 0.857391 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.740369 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.541767 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.329342 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.248444 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.546538 |
|  5 | test       | LOG_SOLUBILITY | spearmanr           | 0.648486 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 399.389789 |
|  1 | test       | EGFR           | pearsonr            |   0.711039 |
|  2 | test       | EGFR           | r2                  |   0.504337 |
|  3 | test       | EGFR           | mean_absolute_error |  16.101842 |
|  4 | test       | EGFR           | explained_var       |   0.504419 |
|  5 | test       | EGFR           | spearmanr           |   0.466981 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.703826 |
|  1 | test       | CLS_KIT        | f1          | 0.666667 |
|  2 | test       | CLS_KIT        | accuracy    | 0.887931 |
|  3 | test       | CLS_KIT        | cohen_kappa | 0.600636 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.831238 |
|  5 | test       | CLS_KIT        | mcc         | 0.607849 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 788.702593 |
|  1 | test       | KIT            | pearsonr            |   0.605539 |
|  2 | test       | KIT            | r2                  |   0.346388 |
|  3 | test       | KIT            | mean_absolute_error |  21.455634 |
|  4 | test       | KIT            | explained_var       |   0.364127 |
|  5 | test       | KIT            | spearmanr           |   0.537549 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.833313 |
|  1 | test       | CLS_RET        | f1          | 0.111111 |
|  2 | test       | CLS_RET        | accuracy    | 0.849057 |
|  3 | test       | CLS_RET        | cohen_kappa | 0.094984 |
|  4 | test       | CLS_RET        | roc_auc     | 0.917383 |
|  5 | test       | CLS_RET        | mcc         | 0.223293 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 617.913283 |
|  1 | test       | RET            | pearsonr            |   0.728724 |
|  2 | test       | RET            | r2                  |   0.479610 |
|  3 | test       | RET            | mean_absolute_error |  19.003019 |
|  4 | test       | RET            | explained_var       |   0.528656 |
|  5 | test       | RET            | spearmanr           |   0.657304 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.856228 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.912836 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.704357 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.347325 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.517829 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.641813 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.472727 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.701828 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.661053 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.914348 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.400196 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.781738 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.568200 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.406913 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.941149 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.266718 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.537920 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.7463583085105905,
    "polaris/adme-fang-hppb-1": 0.7276139325935083,
    "polaris/adme-fang-perm-1": 0.815897620664073,
    "polaris/adme-fang-rclint-1": 0.7608827036550246,
    "polaris/adme-fang-rppb-1": 0.7726067265982434,
    "polaris/adme-fang-solu-1": 0.7403689048946973,
    "polaris/pkis2-egfr-wt-reg-v2": 399.38978925958276,
    "polaris/pkis2-kit-wt-cls-v2": 0.7038264320870569,
    "polaris/pkis2-kit-wt-reg-v2": 788.7025925626341,
    "polaris/pkis2-ret-wt-cls-v2": 0.8333126443805791,
    "polaris/pkis2-ret-wt-reg-v2": 617.9132830068872,
    "tdcommons/ames": 0.8562278485969963,
    "tdcommons/bbb-martins": 0.9128361475922452,
    "tdcommons/bioavailability-ma": 0.7043565014965082,
    "tdcommons/caco2-wang": 0.3473251607564067,
    "tdcommons/clearance-hepatocyte-az": 0.5178285091232832,
    "tdcommons/clearance-microsome-az": 0.6418133096838994,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.4727271422970003,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7018279575098839,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6610533453887885,
    "tdcommons/dili": 0.9143478260869565,
    "tdcommons/half-life-obach": 0.40019634741237325,
    "tdcommons/herg": 0.7817378497790869,
    "tdcommons/ld50-zhu": 0.5681996927009706,
    "tdcommons/lipophilicity-astrazeneca": 0.4069130342404048,
    "tdcommons/pgp-broccatelli": 0.941149026926153,
    "tdcommons/ppbr-az": 7.266717551407106,
    "tdcommons/vdss-lombardo": 0.5379198239487131,
}
```

## Random Seed 117

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.738267 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.539056 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.325201 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.179035 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.539756 |
|  5 | test       | LOG_HLM_CLint  | spearmanr           | 0.741792 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.738297 |
|  1 | test       | LOG_HPPB       | r2                  | 0.368433 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.547581 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.382502 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.382450 |
|  5 | test       | LOG_HPPB       | spearmanr           | 0.722744 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.823802 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.669428 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.299126 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.163763 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.675725 |
|  5 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.816888 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.757536 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.573601 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.388103 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.240721 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.573622 |
|  5 | test       | LOG_RLM_CLint  | spearmanr           | 0.762718 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.764856 |
|  1 | test       | LOG_RPPB       | r2                  | 0.288079 |
|  2 | test       | LOG_RPPB       | mean_absolute_error | 0.649174 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.632529 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.301297 |
|  5 | test       | LOG_RPPB       | spearmanr           | 0.866087 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.741686 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.541564 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.324333 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.248554 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.547926 |
|  5 | test       | LOG_SOLUBILITY | spearmanr           | 0.656743 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 415.414850 |
|  1 | test       | EGFR           | pearsonr            |   0.699768 |
|  2 | test       | EGFR           | r2                  |   0.484449 |
|  3 | test       | EGFR           | mean_absolute_error |  16.349889 |
|  4 | test       | EGFR           | explained_var       |   0.484601 |
|  5 | test       | EGFR           | spearmanr           |   0.461334 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.712749 |
|  1 | test       | CLS_KIT        | f1          | 0.588235 |
|  2 | test       | CLS_KIT        | accuracy    | 0.879310 |
|  3 | test       | CLS_KIT        | cohen_kappa | 0.524590 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.827853 |
|  5 | test       | CLS_KIT        | mcc         | 0.557732 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 824.794043 |
|  1 | test       | KIT            | pearsonr            |   0.587143 |
|  2 | test       | KIT            | r2                  |   0.316479 |
|  3 | test       | KIT            | mean_absolute_error |  21.564204 |
|  4 | test       | KIT            | explained_var       |   0.337489 |
|  5 | test       | KIT            | spearmanr           |   0.500126 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.812843 |
|  1 | test       | CLS_RET        | f1          | 0.714286 |
|  2 | test       | CLS_RET        | accuracy    | 0.924528 |
|  3 | test       | CLS_RET        | cohen_kappa | 0.673092 |
|  4 | test       | CLS_RET        | roc_auc     | 0.915400 |
|  5 | test       | CLS_RET        | mcc         | 0.694283 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 636.337823 |
|  1 | test       | RET            | pearsonr            |   0.710780 |
|  2 | test       | RET            | r2                  |   0.464094 |
|  3 | test       | RET            | mean_absolute_error |  19.340708 |
|  4 | test       | RET            | explained_var       |   0.502769 |
|  5 | test       | RET            | spearmanr           |   0.640112 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.854814 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.915103 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.733289 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.313568 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.511845 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.658621 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.467628 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.707306 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.656646 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.917391 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.234891 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.750368 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.548583 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.418926 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.945615 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.499588 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.563297 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.7382669740080654,
    "polaris/adme-fang-hppb-1": 0.7382970748048586,
    "polaris/adme-fang-perm-1": 0.8238022469996796,
    "polaris/adme-fang-rclint-1": 0.757536354702695,
    "polaris/adme-fang-rppb-1": 0.7648555937459269,
    "polaris/adme-fang-solu-1": 0.7416857438320559,
    "polaris/pkis2-egfr-wt-reg-v2": 415.4148504528439,
    "polaris/pkis2-kit-wt-cls-v2": 0.7127490116271107,
    "polaris/pkis2-kit-wt-reg-v2": 824.7940425280526,
    "polaris/pkis2-ret-wt-cls-v2": 0.8128431949567381,
    "polaris/pkis2-ret-wt-reg-v2": 636.3378229361373,
    "tdcommons/ames": 0.8548140750748987,
    "tdcommons/bbb-martins": 0.9151031894934334,
    "tdcommons/bioavailability-ma": 0.7332889923511806,
    "tdcommons/caco2-wang": 0.31356814425115903,
    "tdcommons/clearance-hepatocyte-az": 0.5118452870029772,
    "tdcommons/clearance-microsome-az": 0.6586205599219567,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.46762836862888346,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.7073055297181544,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6566455696202531,
    "tdcommons/dili": 0.917391304347826,
    "tdcommons/half-life-obach": 0.23489124378928197,
    "tdcommons/herg": 0.7503681885125184,
    "tdcommons/ld50-zhu": 0.5485833812205169,
    "tdcommons/lipophilicity-astrazeneca": 0.418925696974709,
    "tdcommons/pgp-broccatelli": 0.9456145027992535,
    "tdcommons/ppbr-az": 7.499588044086381,
    "tdcommons/vdss-lombardo": 0.5632970026701476,
}
```

## Random Seed 709

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.740114 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.536479 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.323717 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.180036 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.537081 |
|  5 | test       | LOG_HLM_CLint  | spearmanr           | 0.741579 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.744020 |
|  1 | test       | LOG_HPPB       | r2                  | 0.351737 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.559939 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.392613 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.388883 |
|  5 | test       | LOG_HPPB       | spearmanr           | 0.773780 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.825456 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.666167 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.294467 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.165378 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.677312 |
|  5 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.819845 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.751998 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.558298 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.391682 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.249360 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.558498 |
|  5 | test       | LOG_RLM_CLint  | spearmanr           | 0.752363 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.755817 |
|  1 | test       | LOG_RPPB       | r2                  | 0.296437 |
|  2 | test       | LOG_RPPB       | mean_absolute_error | 0.646306 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.625103 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.310286 |
|  5 | test       | LOG_RPPB       | spearmanr           | 0.840870 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.746349 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.527486 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.338666 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.256187 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.536673 |
|  5 | test       | LOG_SOLUBILITY | spearmanr           | 0.639430 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 430.384794 |
|  1 | test       | EGFR           | pearsonr            |   0.691438 |
|  2 | test       | EGFR           | r2                  |   0.465870 |
|  3 | test       | EGFR           | mean_absolute_error |  16.381807 |
|  4 | test       | EGFR           | explained_var       |   0.467849 |
|  5 | test       | EGFR           | spearmanr           |   0.457108 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.698004 |
|  1 | test       | CLS_KIT        | f1          | 0.684211 |
|  2 | test       | CLS_KIT        | accuracy    | 0.896552 |
|  3 | test       | CLS_KIT        | cohen_kappa | 0.624190 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.832689 |
|  5 | test       | CLS_KIT        | mcc         | 0.635510 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 754.623573 |
|  1 | test       | KIT            | pearsonr            |   0.626365 |
|  2 | test       | KIT            | r2                  |   0.374630 |
|  3 | test       | KIT            | mean_absolute_error |  20.667134 |
|  4 | test       | KIT            | explained_var       |   0.390387 |
|  5 | test       | KIT            | spearmanr           |   0.538896 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.743977 |
|  1 | test       | CLS_RET        | f1          | 0.000000 |
|  2 | test       | CLS_RET        | accuracy    | 0.839623 |
|  3 | test       | CLS_RET        | cohen_kappa | 0.000000 |
|  4 | test       | CLS_RET        | roc_auc     | 0.855254 |
|  5 | test       | CLS_RET        | mcc         | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 678.271230 |
|  1 | test       | RET            | pearsonr            |   0.697678 |
|  2 | test       | RET            | r2                  |   0.428779 |
|  3 | test       | RET            | mean_absolute_error |  19.503362 |
|  4 | test       | RET            | explained_var       |   0.480183 |
|  5 | test       | RET            | spearmanr           |   0.663531 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.853622 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.915885 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.694047 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.340166 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.497246 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.643101 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.488118 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.670519 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.654498 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.917826 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.274434 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.791311 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.614502 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.411497 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.937217 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.481637 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.525715 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.7401140537591736,
    "polaris/adme-fang-hppb-1": 0.7440200731403667,
    "polaris/adme-fang-perm-1": 0.8254557158941441,
    "polaris/adme-fang-rclint-1": 0.751998008689199,
    "polaris/adme-fang-rppb-1": 0.755816935068085,
    "polaris/adme-fang-solu-1": 0.7463494041238056,
    "polaris/pkis2-egfr-wt-reg-v2": 430.3847936472655,
    "polaris/pkis2-kit-wt-cls-v2": 0.6980037273202335,
    "polaris/pkis2-kit-wt-reg-v2": 754.6235728508155,
    "polaris/pkis2-ret-wt-cls-v2": 0.7439768507750618,
    "polaris/pkis2-ret-wt-reg-v2": 678.2712299119707,
    "tdcommons/ames": 0.8536215708159549,
    "tdcommons/bbb-martins": 0.91588492808005,
    "tdcommons/bioavailability-ma": 0.6940472231459927,
    "tdcommons/caco2-wang": 0.3401660621589074,
    "tdcommons/clearance-hepatocyte-az": 0.4972458521136026,
    "tdcommons/clearance-microsome-az": 0.6431013189084146,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.48811799478467505,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.6705194571838804,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.654498191681736,
    "tdcommons/dili": 0.9178260869565218,
    "tdcommons/half-life-obach": 0.2744336207595296,
    "tdcommons/herg": 0.7913107511045655,
    "tdcommons/ld50-zhu": 0.6145022882537687,
    "tdcommons/lipophilicity-astrazeneca": 0.4114974850245885,
    "tdcommons/pgp-broccatelli": 0.9372167422020794,
    "tdcommons/ppbr-az": 7.481637413011253,
    "tdcommons/vdss-lombardo": 0.5257153184218979,
}
```

## Random Seed 1701

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.733132 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.518793 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.328962 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.186905 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.519044 |
|  5 | test       | LOG_HLM_CLint  | spearmanr           | 0.733393 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.698564 |
|  1 | test       | LOG_HPPB       | r2                  | 0.328314 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.561778 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.406799 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.369959 |
|  5 | test       | LOG_HPPB       | spearmanr           | 0.686683 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.821859 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.658304 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.306975 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.169274 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.669146 |
|  5 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.815327 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.763347 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.581749 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.384751 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.236121 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.581837 |
|  5 | test       | LOG_RLM_CLint  | spearmanr           | 0.764882 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.754956 |
|  1 | test       | LOG_RPPB       | r2                  | 0.292972 |
|  2 | test       | LOG_RPPB       | mean_absolute_error | 0.632137 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.628181 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.296129 |
|  5 | test       | LOG_RPPB       | spearmanr           | 0.823478 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.741654 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.546026 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.323278 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.246135 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.550044 |
|  5 | test       | LOG_SOLUBILITY | spearmanr           | 0.654289 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 453.891576 |
|  1 | test       | EGFR           | pearsonr            |   0.696029 |
|  2 | test       | EGFR           | r2                  |   0.436697 |
|  3 | test       | EGFR           | mean_absolute_error |  17.107912 |
|  4 | test       | EGFR           | explained_var       |   0.436817 |
|  5 | test       | EGFR           | spearmanr           |   0.435731 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.644182 |
|  1 | test       | CLS_KIT        | f1          | 0.600000 |
|  2 | test       | CLS_KIT        | accuracy    | 0.862069 |
|  3 | test       | CLS_KIT        | cohen_kappa | 0.517672 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.809478 |
|  5 | test       | CLS_KIT        | mcc         | 0.521477 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 833.117872 |
|  1 | test       | KIT            | pearsonr            |   0.598013 |
|  2 | test       | KIT            | r2                  |   0.309581 |
|  3 | test       | KIT            | mean_absolute_error |  21.641087 |
|  4 | test       | KIT            | explained_var       |   0.339709 |
|  5 | test       | KIT            | spearmanr           |   0.523890 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.870266 |
|  1 | test       | CLS_RET        | f1          | 0.640000 |
|  2 | test       | CLS_RET        | accuracy    | 0.915094 |
|  3 | test       | CLS_RET        | cohen_kappa | 0.598823 |
|  4 | test       | CLS_RET        | roc_auc     | 0.931923 |
|  5 | test       | CLS_RET        | mcc         | 0.653736 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 628.367752 |
|  1 | test       | RET            | pearsonr            |   0.729185 |
|  2 | test       | RET            | r2                  |   0.470806 |
|  3 | test       | RET            | mean_absolute_error |  19.005179 |
|  4 | test       | RET            | explained_var       |   0.520891 |
|  5 | test       | RET            | spearmanr           |   0.654697 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.857844 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.919755 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.714998 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.309390 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.509673 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.643638 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.486623 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.311927 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.653142 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.920000 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.392952 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.786303 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.558914 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.412665 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.939616 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.370476 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.527342 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.7331321194300717,
    "polaris/adme-fang-hppb-1": 0.6985636280804322,
    "polaris/adme-fang-perm-1": 0.8218588461790303,
    "polaris/adme-fang-rclint-1": 0.7633467349869206,
    "polaris/adme-fang-rppb-1": 0.7549557477690225,
    "polaris/adme-fang-solu-1": 0.7416539993262259,
    "polaris/pkis2-egfr-wt-reg-v2": 453.89157569007983,
    "polaris/pkis2-kit-wt-cls-v2": 0.6441816894300585,
    "polaris/pkis2-kit-wt-reg-v2": 833.1178722857145,
    "polaris/pkis2-ret-wt-cls-v2": 0.870266134182323,
    "polaris/pkis2-ret-wt-reg-v2": 628.367752238512,
    "tdcommons/ames": 0.8578442890990623,
    "tdcommons/bbb-martins": 0.9197545340838025,
    "tdcommons/bioavailability-ma": 0.7149983372131693,
    "tdcommons/caco2-wang": 0.30938987715621785,
    "tdcommons/clearance-hepatocyte-az": 0.5096734293935579,
    "tdcommons/clearance-microsome-az": 0.6436380769419918,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.4866226233517512,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.3119265782130668,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6531419529837251,
    "tdcommons/dili": 0.92,
    "tdcommons/half-life-obach": 0.3929518332518261,
    "tdcommons/herg": 0.7863033873343152,
    "tdcommons/ld50-zhu": 0.5589138003376405,
    "tdcommons/lipophilicity-astrazeneca": 0.41266497206687924,
    "tdcommons/pgp-broccatelli": 0.9396161023727005,
    "tdcommons/ppbr-az": 7.370475599258231,
    "tdcommons/vdss-lombardo": 0.5273423172597649,
}
```

## Random Seed 9001

### `polaris/adme-fang-hclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HLM_CLint  | pearsonr            | 0.744721 |
|  1 | test       | LOG_HLM_CLint  | r2                  | 0.542358 |
|  2 | test       | LOG_HLM_CLint  | mean_absolute_error | 0.322376 |
|  3 | test       | LOG_HLM_CLint  | mean_squared_error  | 0.177753 |
|  4 | test       | LOG_HLM_CLint  | explained_var       | 0.542711 |
|  5 | test       | LOG_HLM_CLint  | spearmanr           | 0.745903 |


### `polaris/adme-fang-hppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_HPPB       | pearsonr            | 0.731600 |
|  1 | test       | LOG_HPPB       | r2                  | 0.371216 |
|  2 | test       | LOG_HPPB       | mean_absolute_error | 0.547582 |
|  3 | test       | LOG_HPPB       | mean_squared_error  | 0.380816 |
|  4 | test       | LOG_HPPB       | explained_var       | 0.398738 |
|  5 | test       | LOG_HPPB       | spearmanr           | 0.738788 |


### `polaris/adme-fang-perm-1`

|    | Test set   | Target label     | Metric              |    Score |
|---:|:-----------|:-----------------|:--------------------|---------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            | 0.817911 |
|  1 | test       | LOG_MDR1-MDCK_ER | r2                  | 0.646516 |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error | 0.305259 |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  | 0.175113 |
|  4 | test       | LOG_MDR1-MDCK_ER | explained_var       | 0.659350 |
|  5 | test       | LOG_MDR1-MDCK_ER | spearmanr           | 0.820629 |


### `polaris/adme-fang-rclint-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RLM_CLint  | pearsonr            | 0.764408 |
|  1 | test       | LOG_RLM_CLint  | r2                  | 0.582064 |
|  2 | test       | LOG_RLM_CLint  | mean_absolute_error | 0.383673 |
|  3 | test       | LOG_RLM_CLint  | mean_squared_error  | 0.235943 |
|  4 | test       | LOG_RLM_CLint  | explained_var       | 0.582067 |
|  5 | test       | LOG_RLM_CLint  | spearmanr           | 0.766613 |


### `polaris/adme-fang-rppb-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_RPPB       | pearsonr            | 0.757335 |
|  1 | test       | LOG_RPPB       | r2                  | 0.306886 |
|  2 | test       | LOG_RPPB       | mean_absolute_error | 0.629600 |
|  3 | test       | LOG_RPPB       | mean_squared_error  | 0.615819 |
|  4 | test       | LOG_RPPB       | explained_var       | 0.312615 |
|  5 | test       | LOG_RPPB       | spearmanr           | 0.874783 |


### `polaris/adme-fang-solu-1`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | LOG_SOLUBILITY | pearsonr            | 0.737425 |
|  1 | test       | LOG_SOLUBILITY | r2                  | 0.527269 |
|  2 | test       | LOG_SOLUBILITY | mean_absolute_error | 0.330977 |
|  3 | test       | LOG_SOLUBILITY | mean_squared_error  | 0.256304 |
|  4 | test       | LOG_SOLUBILITY | explained_var       | 0.536986 |
|  5 | test       | LOG_SOLUBILITY | spearmanr           | 0.657250 |


### `polaris/pkis2-egfr-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | EGFR           | mean_squared_error  | 421.698450 |
|  1 | test       | EGFR           | pearsonr            |   0.694618 |
|  2 | test       | EGFR           | r2                  |   0.476651 |
|  3 | test       | EGFR           | mean_absolute_error |  16.363977 |
|  4 | test       | EGFR           | explained_var       |   0.479986 |
|  5 | test       | EGFR           | spearmanr           |   0.421639 |


### `polaris/pkis2-kit-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_KIT        | pr_auc      | 0.688721 |
|  1 | test       | CLS_KIT        | f1          | 0.545455 |
|  2 | test       | CLS_KIT        | accuracy    | 0.870690 |
|  3 | test       | CLS_KIT        | cohen_kappa | 0.479665 |
|  4 | test       | CLS_KIT        | roc_auc     | 0.830271 |
|  5 | test       | CLS_KIT        | mcc         | 0.518929 |


### `polaris/pkis2-kit-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | KIT            | mean_squared_error  | 766.838209 |
|  1 | test       | KIT            | pearsonr            |   0.621419 |
|  2 | test       | KIT            | r2                  |   0.364508 |
|  3 | test       | KIT            | mean_absolute_error |  20.956353 |
|  4 | test       | KIT            | explained_var       |   0.383865 |
|  5 | test       | KIT            | spearmanr           |   0.538669 |


### `polaris/pkis2-ret-wt-cls-v2`

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | pr_auc      | 0.771707 |
|  1 | test       | CLS_RET        | f1          | 0.000000 |
|  2 | test       | CLS_RET        | accuracy    | 0.839623 |
|  3 | test       | CLS_RET        | cohen_kappa | 0.000000 |
|  4 | test       | CLS_RET        | roc_auc     | 0.900859 |
|  5 | test       | CLS_RET        | mcc         | 0.000000 |


### `polaris/pkis2-ret-wt-reg-v2`

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | RET            | mean_squared_error  | 774.546217 |
|  1 | test       | RET            | pearsonr            |   0.704656 |
|  2 | test       | RET            | r2                  |   0.347698 |
|  3 | test       | RET            | mean_absolute_error |  21.257736 |
|  4 | test       | RET            | explained_var       |   0.408233 |
|  5 | test       | RET            | spearmanr           |   0.640041 |


### `tdcommons/ames`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.860619 |


### `tdcommons/bbb-martins`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.915142 |


### `tdcommons/bioavailability-ma`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.722980 |


### `tdcommons/caco2-wang`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.360694 |


### `tdcommons/clearance-hepatocyte-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.510202 |


### `tdcommons/clearance-microsome-az`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.646615 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.434572 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.694417 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.662184 |


### `tdcommons/dili`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.919130 |


### `tdcommons/half-life-obach`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.390427 |


### `tdcommons/herg`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.779234 |


### `tdcommons/ld50-zhu`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.555790 |


### `tdcommons/lipophilicity-astrazeneca`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.416107 |


### `tdcommons/pgp-broccatelli`

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.946681 |


### `tdcommons/ppbr-az`

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 7.251037 |


### `tdcommons/vdss-lombardo`

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.544548 |


### Summary

```
results_dict = {
    "polaris/adme-fang-hclint-1": 0.7447205351145414,
    "polaris/adme-fang-hppb-1": 0.7315997209240312,
    "polaris/adme-fang-perm-1": 0.8179108173742203,
    "polaris/adme-fang-rclint-1": 0.7644082627133958,
    "polaris/adme-fang-rppb-1": 0.7573354733314496,
    "polaris/adme-fang-solu-1": 0.7374249036824281,
    "polaris/pkis2-egfr-wt-reg-v2": 421.69844978941546,
    "polaris/pkis2-kit-wt-cls-v2": 0.6887212885669014,
    "polaris/pkis2-kit-wt-reg-v2": 766.8382088362104,
    "polaris/pkis2-ret-wt-cls-v2": 0.7717066862395582,
    "polaris/pkis2-ret-wt-reg-v2": 774.5462171990969,
    "tdcommons/ames": 0.8606189664963089,
    "tdcommons/bbb-martins": 0.9151422764227642,
    "tdcommons/bioavailability-ma": 0.7229797140006651,
    "tdcommons/caco2-wang": 0.36069443480429186,
    "tdcommons/clearance-hepatocyte-az": 0.5102023872153211,
    "tdcommons/clearance-microsome-az": 0.6466148945900435,
    "tdcommons/cyp2c9-substrate-carbonmangels": 0.43457241271217184,
    "tdcommons/cyp2d6-substrate-carbonmangels": 0.6944165738476356,
    "tdcommons/cyp3a4-substrate-carbonmangels": 0.6621835443037976,
    "tdcommons/dili": 0.9191304347826087,
    "tdcommons/half-life-obach": 0.3904273998926365,
    "tdcommons/herg": 0.7792341678939618,
    "tdcommons/ld50-zhu": 0.5557902909370496,
    "tdcommons/lipophilicity-astrazeneca": 0.41610687099184307,
    "tdcommons/pgp-broccatelli": 0.9466808850973074,
    "tdcommons/ppbr-az": 7.25103721932563,
    "tdcommons/vdss-lombardo": 0.5445476814521343,
}
```
