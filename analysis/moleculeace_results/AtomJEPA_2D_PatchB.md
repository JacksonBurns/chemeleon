# Atom-JEPA 2D Results (pretrained impl)
timestamp: 2026-11-28T09:23:09.619086
provenance: Atom-JEPA 2D PATCH-B (recipe-B patch views) sweep (frozen per-family configs, models/atomjepa_2d/atomjepa2d_sweep_config.yaml), ckpt models/atomjepa_2d/output/pretrain_patchb/encoder_step684000.pt (RIGR D-MPNN d_h 2048 depth 6, recipe-B p-recipe-b 1.0 joint, 684k steps x bs256 = 175.1M samples on the 18.9M Uni-Mol corpus), sweep dir models/atomjepa_2d/output/sweep_patchb_full (commits 485fed8 sweep / d793906 phase-G2 status, 290/290 cells, 0 failures, verify PASS, seeds 42/117/709/1701/9001), date 2026-11-28. Fine-tune recipe: paper H.1.4 (AdamW enc 5e-5 head x10, 10-ep encoder freeze, Huber/BCE, EMA 0.99, early-stop patience 10). Arm comparison: models/atomjepa_2d/output/sweep_patchb_full/patchb_vs_ego.md
## Random Seed 42

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.746876 |
| noncliff test rmse | 0.728184 |
| cliff test rmse    | 0.772340 |
| spearman           | 0.838293 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.636872 |
| noncliff test rmse | 0.542220 |
| cliff test rmse    | 0.872549 |
| spearman           | 0.831435 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.728569 |
| noncliff test rmse | 0.681710 |
| cliff test rmse    | 0.811108 |
| spearman           | 0.706917 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.618140 |
| noncliff test rmse | 0.587735 |
| cliff test rmse    | 0.662792 |
| spearman           | 0.790335 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.759038 |
| noncliff test rmse | 0.669603 |
| cliff test rmse    | 0.877232 |
| spearman           | 0.868927 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.640387 |
| noncliff test rmse | 0.615389 |
| cliff test rmse    | 0.676952 |
| spearman           | 0.921519 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.646012 |
| noncliff test rmse | 0.579074 |
| cliff test rmse    | 0.747158 |
| spearman           | 0.828261 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.725400 |
| noncliff test rmse | 0.706924 |
| cliff test rmse    | 0.756417 |
| spearman           | 0.730627 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.681485 |
| noncliff test rmse | 0.661420 |
| cliff test rmse    | 0.711033 |
| spearman           | 0.801875 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.629330 |
| noncliff test rmse | 0.597880 |
| cliff test rmse    | 0.679260 |
| spearman           | 0.855439 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.723414 |
| noncliff test rmse | 0.658108 |
| cliff test rmse    | 0.896320 |
| spearman           | 0.837366 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.782062 |
| noncliff test rmse | 0.712837 |
| cliff test rmse    | 0.871697 |
| spearman           | 0.811478 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.671651 |
| noncliff test rmse | 0.664857 |
| cliff test rmse    | 0.680319 |
| spearman           | 0.815667 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.683687 |
| noncliff test rmse | 0.606283 |
| cliff test rmse    | 0.795201 |
| spearman           | 0.794023 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.732645 |
| noncliff test rmse | 0.689155 |
| cliff test rmse    | 0.795522 |
| spearman           | 0.843456 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.781285 |
| noncliff test rmse | 0.646258 |
| cliff test rmse    | 0.909100 |
| spearman           | 0.829160 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.716794 |
| noncliff test rmse | 0.657008 |
| cliff test rmse    | 0.789886 |
| spearman           | 0.853295 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.639669 |
| noncliff test rmse | 0.624865 |
| cliff test rmse    | 0.680408 |
| spearman           | 0.835586 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.723427 |
| noncliff test rmse | 0.616412 |
| cliff test rmse    | 0.856054 |
| spearman           | 0.762033 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.695507 |
| noncliff test rmse | 0.624192 |
| cliff test rmse    | 0.766201 |
| spearman           | 0.909682 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.707326 |
| noncliff test rmse | 0.677816 |
| cliff test rmse    | 0.824875 |
| spearman           | 0.760516 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.614644 |
| noncliff test rmse | 0.543051 |
| cliff test rmse    | 0.702824 |
| spearman           | 0.825583 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.435909 |
| noncliff test rmse | 0.352594 |
| cliff test rmse    | 0.872383 |
| spearman           | 0.841399 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.709111 |
| noncliff test rmse | 0.672894 |
| cliff test rmse    | 0.763239 |
| spearman           | 0.770973 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.616571 |
| noncliff test rmse | 0.580787 |
| cliff test rmse    | 0.765225 |
| spearman           | 0.893606 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.659742 |
| noncliff test rmse | 0.604241 |
| cliff test rmse    | 0.730596 |
| spearman           | 0.810311 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.669856 |
| noncliff test rmse | 0.580948 |
| cliff test rmse    | 0.776191 |
| spearman           | 0.821041 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.912660 |
| noncliff test rmse | 0.887085 |
| cliff test rmse    | 1.146505 |
| spearman           | 0.512196 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.694033 |
| noncliff test rmse | 0.640842 |
| cliff test rmse    | 0.738835 |
| spearman           | 0.628969 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.617750 |
| noncliff test rmse | 0.600127 |
| cliff test rmse    | 0.632449 |
| spearman           | 0.842792 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7723400277199619,
        "noncliff": 0.7281836438043484
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8725492687162111,
        "noncliff": 0.5422198125382068
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.8111081098144572,
        "noncliff": 0.6817098774293407
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6627915991772964,
        "noncliff": 0.5877350856031958
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8772318358229575,
        "noncliff": 0.6696026273413755
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.676951940287707,
        "noncliff": 0.6153892165090987
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7471581822849861,
        "noncliff": 0.5790738946167214
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7564172681637632,
        "noncliff": 0.7069239821343495
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7110326124572937,
        "noncliff": 0.6614203571810773
    },
    "CHEMBL228_Ki": {
        "cliff": 0.6792600061515718,
        "noncliff": 0.5978802499045726
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8963202573790597,
        "noncliff": 0.658108467936944
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8716973228192897,
        "noncliff": 0.7128369459103869
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6803188462706851,
        "noncliff": 0.6648569046267534
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7952010684903367,
        "noncliff": 0.6062833070198389
    },
    "CHEMBL236_Ki": {
        "cliff": 0.7955218941463286,
        "noncliff": 0.689155231251967
    },
    "CHEMBL237_EC50": {
        "cliff": 0.9090999751728494,
        "noncliff": 0.6462575443711134
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7898861466739028,
        "noncliff": 0.6570082071997312
    },
    "CHEMBL238_Ki": {
        "cliff": 0.680408138405713,
        "noncliff": 0.6248649751264503
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8560535308066287,
        "noncliff": 0.6164120014165606
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7662012546704372,
        "noncliff": 0.6241916042904431
    },
    "CHEMBL262_Ki": {
        "cliff": 0.8248748522128354,
        "noncliff": 0.6778158028231738
    },
    "CHEMBL264_Ki": {
        "cliff": 0.7028240216495634,
        "noncliff": 0.5430506591044386
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.8723832759592526,
        "noncliff": 0.3525938635440529
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7632386609151334,
        "noncliff": 0.672894352282925
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.7652251326295793,
        "noncliff": 0.5807872659698748
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.730595959329388,
        "noncliff": 0.6042412331662012
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7761910756995776,
        "noncliff": 0.5809482458005597
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1465046171727227,
        "noncliff": 0.8870851276778259
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7388352333521134,
        "noncliff": 0.6408422428441883
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6324491206147247,
        "noncliff": 0.6001274237793753
    },
}
```

## Random Seed 117

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.747261 |
| noncliff test rmse | 0.743530 |
| cliff test rmse    | 0.752463 |
| spearman           | 0.850261 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.659127 |
| noncliff test rmse | 0.568672 |
| cliff test rmse    | 0.887951 |
| spearman           | 0.815736 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.731048 |
| noncliff test rmse | 0.681507 |
| cliff test rmse    | 0.817928 |
| spearman           | 0.709137 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.614718 |
| noncliff test rmse | 0.594540 |
| cliff test rmse    | 0.644936 |
| spearman           | 0.795714 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.743355 |
| noncliff test rmse | 0.672239 |
| cliff test rmse    | 0.839618 |
| spearman           | 0.876123 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.645668 |
| noncliff test rmse | 0.653997 |
| cliff test rmse    | 0.632675 |
| spearman           | 0.931454 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.644912 |
| noncliff test rmse | 0.572079 |
| cliff test rmse    | 0.753804 |
| spearman           | 0.827061 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.716464 |
| noncliff test rmse | 0.693911 |
| cliff test rmse    | 0.754034 |
| spearman           | 0.742474 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.665452 |
| noncliff test rmse | 0.641026 |
| cliff test rmse    | 0.701112 |
| spearman           | 0.810644 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.643002 |
| noncliff test rmse | 0.631107 |
| cliff test rmse    | 0.662652 |
| spearman           | 0.848081 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.726167 |
| noncliff test rmse | 0.665708 |
| cliff test rmse    | 0.887995 |
| spearman           | 0.835861 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.786477 |
| noncliff test rmse | 0.710379 |
| cliff test rmse    | 0.884145 |
| spearman           | 0.807414 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.659598 |
| noncliff test rmse | 0.658066 |
| cliff test rmse    | 0.661569 |
| spearman           | 0.821321 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.694298 |
| noncliff test rmse | 0.607309 |
| cliff test rmse    | 0.817962 |
| spearman           | 0.782762 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.749791 |
| noncliff test rmse | 0.698771 |
| cliff test rmse    | 0.822818 |
| spearman           | 0.839358 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.762091 |
| noncliff test rmse | 0.629505 |
| cliff test rmse    | 0.887463 |
| spearman           | 0.832441 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.726814 |
| noncliff test rmse | 0.666631 |
| cliff test rmse    | 0.800438 |
| spearman           | 0.851678 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.623155 |
| noncliff test rmse | 0.612207 |
| cliff test rmse    | 0.653586 |
| spearman           | 0.841745 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.708086 |
| noncliff test rmse | 0.600364 |
| cliff test rmse    | 0.841017 |
| spearman           | 0.768979 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.704660 |
| noncliff test rmse | 0.608472 |
| cliff test rmse    | 0.797011 |
| spearman           | 0.905956 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.690958 |
| noncliff test rmse | 0.672959 |
| cliff test rmse    | 0.765241 |
| spearman           | 0.774074 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.621101 |
| noncliff test rmse | 0.560878 |
| cliff test rmse    | 0.696807 |
| spearman           | 0.816942 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.419489 |
| noncliff test rmse | 0.352699 |
| cliff test rmse    | 0.790112 |
| spearman           | 0.846321 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.699451 |
| noncliff test rmse | 0.649284 |
| cliff test rmse    | 0.772636 |
| spearman           | 0.779571 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.590137 |
| noncliff test rmse | 0.556985 |
| cliff test rmse    | 0.728407 |
| spearman           | 0.901139 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.661407 |
| noncliff test rmse | 0.597212 |
| cliff test rmse    | 0.742239 |
| spearman           | 0.818483 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.707593 |
| noncliff test rmse | 0.622683 |
| cliff test rmse    | 0.810476 |
| spearman           | 0.803937 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.904520 |
| noncliff test rmse | 0.879503 |
| cliff test rmse    | 1.133605 |
| spearman           | 0.541057 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.706998 |
| noncliff test rmse | 0.657404 |
| cliff test rmse    | 0.749014 |
| spearman           | 0.589655 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.638233 |
| noncliff test rmse | 0.605608 |
| cliff test rmse    | 0.664897 |
| spearman           | 0.831432 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7524634673431633,
        "noncliff": 0.7435298739242224
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8879510543580598,
        "noncliff": 0.5686717036554719
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.8179281188624546,
        "noncliff": 0.6815070927120904
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6449361620490193,
        "noncliff": 0.5945397083544992
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8396181374944861,
        "noncliff": 0.672238876586698
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6326754780641325,
        "noncliff": 0.6539968383458735
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7538040873110845,
        "noncliff": 0.5720793537985122
    },
    "CHEMBL218_EC50": {
        "cliff": 0.754033536794122,
        "noncliff": 0.6939105712853911
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7011124004029229,
        "noncliff": 0.6410258347842727
    },
    "CHEMBL228_Ki": {
        "cliff": 0.6626522199247277,
        "noncliff": 0.6311074949306396
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8879952983883325,
        "noncliff": 0.6657084536915705
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8841447593909394,
        "noncliff": 0.710379068788572
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6615689192207546,
        "noncliff": 0.6580662155690618
    },
    "CHEMBL235_EC50": {
        "cliff": 0.8179624965077935,
        "noncliff": 0.6073090782900077
    },
    "CHEMBL236_Ki": {
        "cliff": 0.8228181789711378,
        "noncliff": 0.6987705809533937
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8874633171744924,
        "noncliff": 0.6295049376743604
    },
    "CHEMBL237_Ki": {
        "cliff": 0.8004382399543273,
        "noncliff": 0.6666311301870663
    },
    "CHEMBL238_Ki": {
        "cliff": 0.6535857752394876,
        "noncliff": 0.6122066095335362
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8410174911730238,
        "noncliff": 0.6003644634234178
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7970113719326273,
        "noncliff": 0.608471810916046
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7652414268742883,
        "noncliff": 0.67295901978463
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6968065171959069,
        "noncliff": 0.5608780869550598
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.7901115298151139,
        "noncliff": 0.352698743962849
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7726359178665104,
        "noncliff": 0.6492838770444996
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.7284072718567649,
        "noncliff": 0.5569854568103889
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.7422388547488757,
        "noncliff": 0.5972117082176677
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.8104760713177447,
        "noncliff": 0.6226825523186639
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1336045568355655,
        "noncliff": 0.8795032999604715
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7490141103392415,
        "noncliff": 0.6574043826273738
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.664896912208994,
        "noncliff": 0.6056076073999556
    },
}
```

## Random Seed 709

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.733058 |
| noncliff test rmse | 0.735792 |
| cliff test rmse    | 0.729203 |
| spearman           | 0.845160 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.628893 |
| noncliff test rmse | 0.525039 |
| cliff test rmse    | 0.881759 |
| spearman           | 0.831757 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.753594 |
| noncliff test rmse | 0.733998 |
| cliff test rmse    | 0.789914 |
| spearman           | 0.702656 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.615273 |
| noncliff test rmse | 0.583558 |
| cliff test rmse    | 0.661720 |
| spearman           | 0.787222 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.743552 |
| noncliff test rmse | 0.655371 |
| cliff test rmse    | 0.859995 |
| spearman           | 0.875625 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.612151 |
| noncliff test rmse | 0.589817 |
| cliff test rmse    | 0.644920 |
| spearman           | 0.937593 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.644130 |
| noncliff test rmse | 0.567909 |
| cliff test rmse    | 0.757397 |
| spearman           | 0.827228 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.702535 |
| noncliff test rmse | 0.664907 |
| cliff test rmse    | 0.763494 |
| spearman           | 0.736207 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.669900 |
| noncliff test rmse | 0.641133 |
| cliff test rmse    | 0.711587 |
| spearman           | 0.811821 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.643039 |
| noncliff test rmse | 0.631183 |
| cliff test rmse    | 0.662628 |
| spearman           | 0.849959 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.712554 |
| noncliff test rmse | 0.638537 |
| cliff test rmse    | 0.904523 |
| spearman           | 0.849669 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.804533 |
| noncliff test rmse | 0.734685 |
| cliff test rmse    | 0.895141 |
| spearman           | 0.806643 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.653256 |
| noncliff test rmse | 0.650382 |
| cliff test rmse    | 0.656948 |
| spearman           | 0.833060 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.668710 |
| noncliff test rmse | 0.593341 |
| cliff test rmse    | 0.777354 |
| spearman           | 0.792241 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.733613 |
| noncliff test rmse | 0.662179 |
| cliff test rmse    | 0.832542 |
| spearman           | 0.839805 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.802831 |
| noncliff test rmse | 0.679704 |
| cliff test rmse    | 0.921489 |
| spearman           | 0.826038 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.717661 |
| noncliff test rmse | 0.652062 |
| cliff test rmse    | 0.797190 |
| spearman           | 0.854480 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.609863 |
| noncliff test rmse | 0.586089 |
| cliff test rmse    | 0.673508 |
| spearman           | 0.850279 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.702294 |
| noncliff test rmse | 0.594186 |
| cliff test rmse    | 0.835458 |
| spearman           | 0.765850 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.702966 |
| noncliff test rmse | 0.632846 |
| cliff test rmse    | 0.772661 |
| spearman           | 0.908028 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.721967 |
| noncliff test rmse | 0.686193 |
| cliff test rmse    | 0.862093 |
| spearman           | 0.749927 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.614240 |
| noncliff test rmse | 0.538993 |
| cliff test rmse    | 0.706345 |
| spearman           | 0.826406 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.407883 |
| noncliff test rmse | 0.336605 |
| cliff test rmse    | 0.792234 |
| spearman           | 0.856689 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.693834 |
| noncliff test rmse | 0.645617 |
| cliff test rmse    | 0.764355 |
| spearman           | 0.775416 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.600932 |
| noncliff test rmse | 0.576009 |
| cliff test rmse    | 0.708337 |
| spearman           | 0.889676 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.653639 |
| noncliff test rmse | 0.597188 |
| cliff test rmse    | 0.725534 |
| spearman           | 0.813438 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.650419 |
| noncliff test rmse | 0.539443 |
| cliff test rmse    | 0.778220 |
| spearman           | 0.812914 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.863642 |
| noncliff test rmse | 0.833547 |
| cliff test rmse    | 1.131469 |
| spearman           | 0.595299 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.671307 |
| noncliff test rmse | 0.616925 |
| cliff test rmse    | 0.716933 |
| spearman           | 0.666220 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.622059 |
| noncliff test rmse | 0.611710 |
| cliff test rmse    | 0.630785 |
| spearman           | 0.842209 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7292034781757942,
        "noncliff": 0.7357924744987817
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8817586316155477,
        "noncliff": 0.5250394898592509
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.7899135147754708,
        "noncliff": 0.7339981162982989
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6617202765381872,
        "noncliff": 0.5835581311402798
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8599945783991948,
        "noncliff": 0.65537128573439
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6449200154850749,
        "noncliff": 0.5898172414777947
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7573971260063408,
        "noncliff": 0.5679086139278426
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7634937574049868,
        "noncliff": 0.6649072172692123
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7115870876807939,
        "noncliff": 0.6411329002885594
    },
    "CHEMBL228_Ki": {
        "cliff": 0.6626277565101545,
        "noncliff": 0.631182919671049
    },
    "CHEMBL231_Ki": {
        "cliff": 0.9045229847481449,
        "noncliff": 0.6385367568365062
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8951410495279433,
        "noncliff": 0.7346851976090447
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6569478182204151,
        "noncliff": 0.6503817898841535
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7773543575437448,
        "noncliff": 0.5933407711903654
    },
    "CHEMBL236_Ki": {
        "cliff": 0.8325415000604129,
        "noncliff": 0.6621790750416519
    },
    "CHEMBL237_EC50": {
        "cliff": 0.9214885634125378,
        "noncliff": 0.6797043708196335
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7971900901328423,
        "noncliff": 0.6520616705515896
    },
    "CHEMBL238_Ki": {
        "cliff": 0.673507743870022,
        "noncliff": 0.5860893138605382
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8354584813774527,
        "noncliff": 0.5941858733617772
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7726606262561856,
        "noncliff": 0.6328459243998449
    },
    "CHEMBL262_Ki": {
        "cliff": 0.8620930058538739,
        "noncliff": 0.6861934360804519
    },
    "CHEMBL264_Ki": {
        "cliff": 0.7063446775740805,
        "noncliff": 0.5389934534936819
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.7922335182564738,
        "noncliff": 0.33660454365498604
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7643549433044805,
        "noncliff": 0.645617395407343
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.7083368197285007,
        "noncliff": 0.5760090506666375
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.7255342600797929,
        "noncliff": 0.5971882929692732
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7782198007888436,
        "noncliff": 0.539442931857898
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1314688243832793,
        "noncliff": 0.8335474379531098
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7169328812508081,
        "noncliff": 0.6169248046609436
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.630785361184303,
        "noncliff": 0.6117103013131682
    },
}
```

## Random Seed 1701

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.734867 |
| noncliff test rmse | 0.738179 |
| cliff test rmse    | 0.730195 |
| spearman           | 0.843917 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.681527 |
| noncliff test rmse | 0.581936 |
| cliff test rmse    | 0.930357 |
| spearman           | 0.804442 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.715946 |
| noncliff test rmse | 0.670577 |
| cliff test rmse    | 0.795960 |
| spearman           | 0.707329 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.596834 |
| noncliff test rmse | 0.571560 |
| cliff test rmse    | 0.634255 |
| spearman           | 0.810848 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.778246 |
| noncliff test rmse | 0.697901 |
| cliff test rmse    | 0.886107 |
| spearman           | 0.861760 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.616327 |
| noncliff test rmse | 0.611113 |
| cliff test rmse    | 0.624244 |
| spearman           | 0.932213 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.661228 |
| noncliff test rmse | 0.585670 |
| cliff test rmse    | 0.774025 |
| spearman           | 0.816825 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.723534 |
| noncliff test rmse | 0.696318 |
| cliff test rmse    | 0.768518 |
| spearman           | 0.730819 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.690935 |
| noncliff test rmse | 0.664072 |
| cliff test rmse    | 0.730050 |
| spearman           | 0.789095 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.693357 |
| noncliff test rmse | 0.671217 |
| cliff test rmse    | 0.729306 |
| spearman           | 0.808831 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.700414 |
| noncliff test rmse | 0.624162 |
| cliff test rmse    | 0.896718 |
| spearman           | 0.849110 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.794917 |
| noncliff test rmse | 0.718795 |
| cliff test rmse    | 0.892719 |
| spearman           | 0.799638 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.658770 |
| noncliff test rmse | 0.647871 |
| cliff test rmse    | 0.672576 |
| spearman           | 0.828271 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.681185 |
| noncliff test rmse | 0.593108 |
| cliff test rmse    | 0.805849 |
| spearman           | 0.792004 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.751761 |
| noncliff test rmse | 0.715432 |
| cliff test rmse    | 0.804966 |
| spearman           | 0.839367 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.773692 |
| noncliff test rmse | 0.643256 |
| cliff test rmse    | 0.897642 |
| spearman           | 0.829630 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.705372 |
| noncliff test rmse | 0.622771 |
| cliff test rmse    | 0.802898 |
| spearman           | 0.855461 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.636666 |
| noncliff test rmse | 0.614543 |
| cliff test rmse    | 0.696321 |
| spearman           | 0.833437 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.716759 |
| noncliff test rmse | 0.606595 |
| cliff test rmse    | 0.852487 |
| spearman           | 0.764721 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.711560 |
| noncliff test rmse | 0.635963 |
| cliff test rmse    | 0.786235 |
| spearman           | 0.904058 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.708974 |
| noncliff test rmse | 0.681668 |
| cliff test rmse    | 0.818512 |
| spearman           | 0.760049 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.609484 |
| noncliff test rmse | 0.562516 |
| cliff test rmse    | 0.669796 |
| spearman           | 0.828306 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.414070 |
| noncliff test rmse | 0.329526 |
| cliff test rmse    | 0.847297 |
| spearman           | 0.851496 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.701010 |
| noncliff test rmse | 0.650873 |
| cliff test rmse    | 0.774167 |
| spearman           | 0.768269 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.597685 |
| noncliff test rmse | 0.576809 |
| cliff test rmse    | 0.689036 |
| spearman           | 0.891459 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.656382 |
| noncliff test rmse | 0.588603 |
| cliff test rmse    | 0.741170 |
| spearman           | 0.821271 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.651354 |
| noncliff test rmse | 0.555201 |
| cliff test rmse    | 0.764642 |
| spearman           | 0.818368 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.908164 |
| noncliff test rmse | 0.873787 |
| cliff test rmse    | 1.210620 |
| spearman           | 0.511709 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.680209 |
| noncliff test rmse | 0.634225 |
| cliff test rmse    | 0.719258 |
| spearman           | 0.653886 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.622379 |
| noncliff test rmse | 0.615001 |
| cliff test rmse    | 0.628627 |
| spearman           | 0.844032 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7301953920728983,
        "noncliff": 0.7381785516457047
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.9303565280714994,
        "noncliff": 0.581935986811542
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.795959903960266,
        "noncliff": 0.6705765166147217
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6342551248387702,
        "noncliff": 0.5715596604938352
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8861072616016318,
        "noncliff": 0.6979007754148319
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.624244065860267,
        "noncliff": 0.6111126043055367
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7740246834048365,
        "noncliff": 0.5856702535733531
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7685183150509347,
        "noncliff": 0.6963175103889713
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7300503041680008,
        "noncliff": 0.6640717643432065
    },
    "CHEMBL228_Ki": {
        "cliff": 0.7293057324794814,
        "noncliff": 0.6712174389626655
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8967181577010717,
        "noncliff": 0.6241621488790461
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8927190608483574,
        "noncliff": 0.7187952483914378
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6725762177918805,
        "noncliff": 0.6478710599664917
    },
    "CHEMBL235_EC50": {
        "cliff": 0.805848909218766,
        "noncliff": 0.5931078371416287
    },
    "CHEMBL236_Ki": {
        "cliff": 0.8049664792238908,
        "noncliff": 0.7154317473608284
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8976417511259183,
        "noncliff": 0.6432556413906527
    },
    "CHEMBL237_Ki": {
        "cliff": 0.8028977743986936,
        "noncliff": 0.6227709320157896
    },
    "CHEMBL238_Ki": {
        "cliff": 0.6963210725272114,
        "noncliff": 0.614543221506927
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8524866803211042,
        "noncliff": 0.6065954931531924
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7862346621900833,
        "noncliff": 0.6359632439851152
    },
    "CHEMBL262_Ki": {
        "cliff": 0.8185115080997011,
        "noncliff": 0.6816678037421049
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6697955394685496,
        "noncliff": 0.5625164628961716
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.8472973636220686,
        "noncliff": 0.3295258583182332
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7741672840398923,
        "noncliff": 0.650872793932447
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.6890363169207653,
        "noncliff": 0.5768093152999758
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.741170123814169,
        "noncliff": 0.5886028542583174
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7646415400277689,
        "noncliff": 0.5552009111365329
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.210620306715513,
        "noncliff": 0.8737874676026035
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7192582716848723,
        "noncliff": 0.6342247460334991
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.628626615064563,
        "noncliff": 0.6150013598381318
    },
}
```

## Random Seed 9001

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.725892 |
| noncliff test rmse | 0.722496 |
| cliff test rmse    | 0.730631 |
| spearman           | 0.848060 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.655777 |
| noncliff test rmse | 0.570579 |
| cliff test rmse    | 0.873546 |
| spearman           | 0.809180 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.695259 |
| noncliff test rmse | 0.639308 |
| cliff test rmse    | 0.791821 |
| spearman           | 0.727030 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.622881 |
| noncliff test rmse | 0.606841 |
| cliff test rmse    | 0.647111 |
| spearman           | 0.792913 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.737942 |
| noncliff test rmse | 0.645358 |
| cliff test rmse    | 0.859308 |
| spearman           | 0.882231 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.619781 |
| noncliff test rmse | 0.611828 |
| cliff test rmse    | 0.631791 |
| spearman           | 0.930726 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.645955 |
| noncliff test rmse | 0.576732 |
| cliff test rmse    | 0.750131 |
| spearman           | 0.823807 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.707955 |
| noncliff test rmse | 0.674983 |
| cliff test rmse    | 0.761838 |
| spearman           | 0.729058 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.668890 |
| noncliff test rmse | 0.645534 |
| cliff test rmse    | 0.703059 |
| spearman           | 0.801017 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.646901 |
| noncliff test rmse | 0.624896 |
| cliff test rmse    | 0.682538 |
| spearman           | 0.846511 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.729625 |
| noncliff test rmse | 0.669662 |
| cliff test rmse    | 0.890397 |
| spearman           | 0.838238 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.774582 |
| noncliff test rmse | 0.697072 |
| cliff test rmse    | 0.873712 |
| spearman           | 0.810875 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.657361 |
| noncliff test rmse | 0.642591 |
| cliff test rmse    | 0.675946 |
| spearman           | 0.835161 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.659416 |
| noncliff test rmse | 0.569823 |
| cliff test rmse    | 0.785321 |
| spearman           | 0.805029 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.730306 |
| noncliff test rmse | 0.676763 |
| cliff test rmse    | 0.806484 |
| spearman           | 0.843399 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.774328 |
| noncliff test rmse | 0.653893 |
| cliff test rmse    | 0.890160 |
| spearman           | 0.830050 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.706789 |
| noncliff test rmse | 0.640290 |
| cliff test rmse    | 0.787184 |
| spearman           | 0.854197 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.618800 |
| noncliff test rmse | 0.604833 |
| cliff test rmse    | 0.657272 |
| spearman           | 0.848295 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.711164 |
| noncliff test rmse | 0.585237 |
| cliff test rmse    | 0.862708 |
| spearman           | 0.761552 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.711184 |
| noncliff test rmse | 0.626962 |
| cliff test rmse    | 0.793426 |
| spearman           | 0.902522 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.700450 |
| noncliff test rmse | 0.680485 |
| cliff test rmse    | 0.782375 |
| spearman           | 0.769649 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.608608 |
| noncliff test rmse | 0.548835 |
| cliff test rmse    | 0.683650 |
| spearman           | 0.830541 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.469762 |
| noncliff test rmse | 0.409632 |
| cliff test rmse    | 0.824809 |
| spearman           | 0.823724 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.719724 |
| noncliff test rmse | 0.655080 |
| cliff test rmse    | 0.812101 |
| spearman           | 0.773475 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.599336 |
| noncliff test rmse | 0.574664 |
| cliff test rmse    | 0.705735 |
| spearman           | 0.886873 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.656698 |
| noncliff test rmse | 0.599747 |
| cliff test rmse    | 0.729201 |
| spearman           | 0.818506 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.672437 |
| noncliff test rmse | 0.578196 |
| cliff test rmse    | 0.784308 |
| spearman           | 0.805844 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.891859 |
| noncliff test rmse | 0.863827 |
| cliff test rmse    | 1.144672 |
| spearman           | 0.555499 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.684498 |
| noncliff test rmse | 0.625666 |
| cliff test rmse    | 0.733638 |
| spearman           | 0.656230 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.618464 |
| noncliff test rmse | 0.589003 |
| cliff test rmse    | 0.642617 |
| spearman           | 0.841598 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7306312345727191,
        "noncliff": 0.7224956781089291
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8735458663171713,
        "noncliff": 0.5705785108102023
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.7918205060720905,
        "noncliff": 0.6393082830887599
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6471106219076909,
        "noncliff": 0.6068409776896899
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8593081915810605,
        "noncliff": 0.6453578659571042
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6317906078595044,
        "noncliff": 0.611827509037191
    },
    "CHEMBL214_Ki": {
        "cliff": 0.750131133947935,
        "noncliff": 0.5767315609781806
    },
    "CHEMBL218_EC50": {
        "cliff": 0.761838159641325,
        "noncliff": 0.6749829918388801
    },
    "CHEMBL219_Ki": {
        "cliff": 0.703058920986193,
        "noncliff": 0.6455341791594447
    },
    "CHEMBL228_Ki": {
        "cliff": 0.6825381751359167,
        "noncliff": 0.6248960552840152
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8903969322762394,
        "noncliff": 0.6696624103932789
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8737118198658574,
        "noncliff": 0.6970723669776756
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6759456049483309,
        "noncliff": 0.642591334075249
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7853212744735734,
        "noncliff": 0.5698234580822937
    },
    "CHEMBL236_Ki": {
        "cliff": 0.8064839257073905,
        "noncliff": 0.6767633871640358
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8901596158472829,
        "noncliff": 0.6538926383011223
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7871841208975864,
        "noncliff": 0.6402897679116163
    },
    "CHEMBL238_Ki": {
        "cliff": 0.6572719458642623,
        "noncliff": 0.6048334798967774
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8627082745230691,
        "noncliff": 0.5852368779444508
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7934259137469017,
        "noncliff": 0.6269621301973576
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7823749238168076,
        "noncliff": 0.6804853870664469
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6836498449248122,
        "noncliff": 0.5488348785123776
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.8248088647927618,
        "noncliff": 0.40963188986117544
    },
    "CHEMBL287_Ki": {
        "cliff": 0.8121014538291994,
        "noncliff": 0.6550801040689981
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.7057346103842362,
        "noncliff": 0.5746643104404635
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.7292006941688409,
        "noncliff": 0.5997474549076935
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7843083433974605,
        "noncliff": 0.578196166596222
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1446724583031982,
        "noncliff": 0.863827493367837
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7336384464643227,
        "noncliff": 0.625666471364228
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6426173209972921,
        "noncliff": 0.5890027948934955
    },
}
```
