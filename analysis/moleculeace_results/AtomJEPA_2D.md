# Atom-JEPA 2D Results (pretrained impl)
timestamp: 2026-11-26T04:12:34.116857
provenance: Atom-JEPA 2D JOINT sweep (frozen per-family configs, models/atomjepa_2d/atomjepa2d_sweep_config.yaml), ckpt models/atomjepa_2d/output/pretrain_joint/encoder_step684000.pt (RIGR D-MPNN d_h 2048 depth 6, 684k steps x bs256 = 175.1M samples on the 18.9M Uni-Mol corpus), sweep dir models/atomjepa_2d/output/sweep_joint_full (commit f1e8121, 290/290 cells, seeds 42/117/709/1701/9001), date 2026-11-26. Fine-tune recipe: paper H.1.4 (AdamW enc 5e-5 head x10, 10-ep encoder freeze, Huber/BCE, EMA 0.99, early-stop patience 10). Shuffle-control: models/atomjepa_2d/output/sweep_shuffle_full/shuffle_vs_joint.md
## Random Seed 42

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.734182 |
| noncliff test rmse | 0.738233 |
| cliff test rmse    | 0.728462 |
| spearman           | 0.863466 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.636578 |
| noncliff test rmse | 0.539888 |
| cliff test rmse    | 0.876251 |
| spearman           | 0.832819 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.717270 |
| noncliff test rmse | 0.669001 |
| cliff test rmse    | 0.801970 |
| spearman           | 0.718967 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.594147 |
| noncliff test rmse | 0.571234 |
| cliff test rmse    | 0.628224 |
| spearman           | 0.812456 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.742092 |
| noncliff test rmse | 0.650118 |
| cliff test rmse    | 0.862855 |
| spearman           | 0.881641 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.607895 |
| noncliff test rmse | 0.583128 |
| cliff test rmse    | 0.644049 |
| spearman           | 0.938959 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.653818 |
| noncliff test rmse | 0.580513 |
| cliff test rmse    | 0.763519 |
| spearman           | 0.818103 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.687112 |
| noncliff test rmse | 0.684623 |
| cliff test rmse    | 0.691414 |
| spearman           | 0.744327 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.684573 |
| noncliff test rmse | 0.651891 |
| cliff test rmse    | 0.731669 |
| spearman           | 0.802993 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.623848 |
| noncliff test rmse | 0.587263 |
| cliff test rmse    | 0.681320 |
| spearman           | 0.846310 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.703994 |
| noncliff test rmse | 0.646982 |
| cliff test rmse    | 0.857145 |
| spearman           | 0.839529 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.797854 |
| noncliff test rmse | 0.739543 |
| cliff test rmse    | 0.874634 |
| spearman           | 0.800835 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.662319 |
| noncliff test rmse | 0.654781 |
| cliff test rmse    | 0.671923 |
| spearman           | 0.811964 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.671400 |
| noncliff test rmse | 0.586895 |
| cliff test rmse    | 0.791458 |
| spearman           | 0.800725 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.719713 |
| noncliff test rmse | 0.685960 |
| cliff test rmse    | 0.769228 |
| spearman           | 0.847098 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.742187 |
| noncliff test rmse | 0.609109 |
| cliff test rmse    | 0.867413 |
| spearman           | 0.845119 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.728216 |
| noncliff test rmse | 0.673534 |
| cliff test rmse    | 0.795659 |
| spearman           | 0.847054 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.653310 |
| noncliff test rmse | 0.621210 |
| cliff test rmse    | 0.737797 |
| spearman           | 0.826894 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.719256 |
| noncliff test rmse | 0.600597 |
| cliff test rmse    | 0.863793 |
| spearman           | 0.761365 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.674523 |
| noncliff test rmse | 0.601152 |
| cliff test rmse    | 0.746826 |
| spearman           | 0.912911 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.715892 |
| noncliff test rmse | 0.698477 |
| cliff test rmse    | 0.788059 |
| spearman           | 0.746787 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.608643 |
| noncliff test rmse | 0.550273 |
| cliff test rmse    | 0.682102 |
| spearman           | 0.819498 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.417271 |
| noncliff test rmse | 0.339112 |
| cliff test rmse    | 0.829453 |
| spearman           | 0.851796 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.680639 |
| noncliff test rmse | 0.647059 |
| cliff test rmse    | 0.730928 |
| spearman           | 0.787452 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.579833 |
| noncliff test rmse | 0.549905 |
| cliff test rmse    | 0.705900 |
| spearman           | 0.904120 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.639521 |
| noncliff test rmse | 0.583789 |
| cliff test rmse    | 0.710440 |
| spearman           | 0.820431 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.669628 |
| noncliff test rmse | 0.562282 |
| cliff test rmse    | 0.794514 |
| spearman           | 0.828260 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.897140 |
| noncliff test rmse | 0.872128 |
| cliff test rmse    | 1.125969 |
| spearman           | 0.503607 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.677365 |
| noncliff test rmse | 0.619241 |
| cliff test rmse    | 0.725920 |
| spearman           | 0.640348 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.617865 |
| noncliff test rmse | 0.586040 |
| cliff test rmse    | 0.643866 |
| spearman           | 0.834789 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7284618306325604,
        "noncliff": 0.738232584039644
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8762512877252712,
        "noncliff": 0.5398882769471905
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.8019700972280543,
        "noncliff": 0.6690008027797693
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6282240874161695,
        "noncliff": 0.5712337391390486
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8628550022393835,
        "noncliff": 0.6501180193924916
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6440486022941643,
        "noncliff": 0.5831282948076628
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7635189436873071,
        "noncliff": 0.580513212149415
    },
    "CHEMBL218_EC50": {
        "cliff": 0.6914139983590816,
        "noncliff": 0.6846234906694845
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7316685675448281,
        "noncliff": 0.6518914142196535
    },
    "CHEMBL228_Ki": {
        "cliff": 0.6813200856854507,
        "noncliff": 0.5872630430485569
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8571449662967201,
        "noncliff": 0.6469820851763404
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8746337423210325,
        "noncliff": 0.739543473837657
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6719231193839437,
        "noncliff": 0.6547813312497132
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7914580014503295,
        "noncliff": 0.5868953353494138
    },
    "CHEMBL236_Ki": {
        "cliff": 0.7692284421295401,
        "noncliff": 0.6859599137716236
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8674131093829712,
        "noncliff": 0.6091090710688437
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7956590298641547,
        "noncliff": 0.6735337849604685
    },
    "CHEMBL238_Ki": {
        "cliff": 0.737797155899157,
        "noncliff": 0.6212099323826207
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8637925935953539,
        "noncliff": 0.6005969052613939
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7468258901069962,
        "noncliff": 0.6011515456346143
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7880588485356957,
        "noncliff": 0.6984768469377205
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6821021324172861,
        "noncliff": 0.5502734438283856
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.829453155436985,
        "noncliff": 0.33911176357433337
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7309280510904442,
        "noncliff": 0.6470592315070853
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.7059001158614397,
        "noncliff": 0.5499052322337112
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.7104395607631874,
        "noncliff": 0.5837894809790898
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.794514474312016,
        "noncliff": 0.5622818510875123
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1259689989325943,
        "noncliff": 0.8721278782619698
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7259203463962277,
        "noncliff": 0.6192407614424281
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6438659804560026,
        "noncliff": 0.5860404798385914
    },
}
```

## Random Seed 117

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.731153 |
| noncliff test rmse | 0.733687 |
| cliff test rmse    | 0.727582 |
| spearman           | 0.869533 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.660604 |
| noncliff test rmse | 0.566379 |
| cliff test rmse    | 0.897171 |
| spearman           | 0.815878 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.719852 |
| noncliff test rmse | 0.671381 |
| cliff test rmse    | 0.804904 |
| spearman           | 0.717210 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.584454 |
| noncliff test rmse | 0.569170 |
| cliff test rmse    | 0.607529 |
| spearman           | 0.827558 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.739748 |
| noncliff test rmse | 0.662087 |
| cliff test rmse    | 0.843809 |
| spearman           | 0.876503 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.607302 |
| noncliff test rmse | 0.583063 |
| cliff test rmse    | 0.642723 |
| spearman           | 0.939299 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.648063 |
| noncliff test rmse | 0.574783 |
| cliff test rmse    | 0.757607 |
| spearman           | 0.824154 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.687659 |
| noncliff test rmse | 0.670968 |
| cliff test rmse    | 0.715723 |
| spearman           | 0.746689 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.686916 |
| noncliff test rmse | 0.651822 |
| cliff test rmse    | 0.737291 |
| spearman           | 0.798334 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.623574 |
| noncliff test rmse | 0.600526 |
| cliff test rmse    | 0.660762 |
| spearman           | 0.854488 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.692755 |
| noncliff test rmse | 0.611998 |
| cliff test rmse    | 0.898325 |
| spearman           | 0.851258 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.812761 |
| noncliff test rmse | 0.745663 |
| cliff test rmse    | 0.900204 |
| spearman           | 0.793060 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.643852 |
| noncliff test rmse | 0.627836 |
| cliff test rmse    | 0.663951 |
| spearman           | 0.837885 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.681840 |
| noncliff test rmse | 0.592149 |
| cliff test rmse    | 0.808477 |
| spearman           | 0.789386 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.738170 |
| noncliff test rmse | 0.690235 |
| cliff test rmse    | 0.807029 |
| spearman           | 0.837097 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.711771 |
| noncliff test rmse | 0.581038 |
| cliff test rmse    | 0.834302 |
| spearman           | 0.859535 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.734828 |
| noncliff test rmse | 0.682122 |
| cliff test rmse    | 0.800067 |
| spearman           | 0.844731 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.633073 |
| noncliff test rmse | 0.597271 |
| cliff test rmse    | 0.726172 |
| spearman           | 0.836078 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.715706 |
| noncliff test rmse | 0.602684 |
| cliff test rmse    | 0.854362 |
| spearman           | 0.757931 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.685234 |
| noncliff test rmse | 0.598547 |
| cliff test rmse    | 0.769243 |
| spearman           | 0.912112 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.709191 |
| noncliff test rmse | 0.697463 |
| cliff test rmse    | 0.758709 |
| spearman           | 0.755139 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.604135 |
| noncliff test rmse | 0.554154 |
| cliff test rmse    | 0.667927 |
| spearman           | 0.823089 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.425995 |
| noncliff test rmse | 0.374906 |
| cliff test rmse    | 0.732895 |
| spearman           | 0.849792 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.661190 |
| noncliff test rmse | 0.631429 |
| cliff test rmse    | 0.705991 |
| spearman           | 0.794302 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.560534 |
| noncliff test rmse | 0.539094 |
| cliff test rmse    | 0.653627 |
| spearman           | 0.909693 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.636999 |
| noncliff test rmse | 0.578098 |
| cliff test rmse    | 0.711528 |
| spearman           | 0.828632 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.682366 |
| noncliff test rmse | 0.587034 |
| cliff test rmse    | 0.795583 |
| spearman           | 0.817541 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.893012 |
| noncliff test rmse | 0.867503 |
| cliff test rmse    | 1.125737 |
| spearman           | 0.525271 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.693089 |
| noncliff test rmse | 0.649722 |
| cliff test rmse    | 0.730083 |
| spearman           | 0.622119 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.644595 |
| noncliff test rmse | 0.594569 |
| cliff test rmse    | 0.684531 |
| spearman           | 0.817971 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7275822076472537,
        "noncliff": 0.7336872887013185
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.897170657657595,
        "noncliff": 0.5663786360462293
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.8049038264964644,
        "noncliff": 0.6713806677238585
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6075293729869726,
        "noncliff": 0.5691695917971163
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8438092716083966,
        "noncliff": 0.6620871295484929
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6427227522167389,
        "noncliff": 0.583062564044677
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7576073773573486,
        "noncliff": 0.5747832849909554
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7157229565452105,
        "noncliff": 0.6709684409131261
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7372905966595885,
        "noncliff": 0.6518215455670939
    },
    "CHEMBL228_Ki": {
        "cliff": 0.6607620165270424,
        "noncliff": 0.6005264929164396
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8983251917115451,
        "noncliff": 0.6119979167471904
    },
    "CHEMBL233_Ki": {
        "cliff": 0.9002040049035979,
        "noncliff": 0.7456626315894362
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6639514245815078,
        "noncliff": 0.6278359114920926
    },
    "CHEMBL235_EC50": {
        "cliff": 0.8084772536374456,
        "noncliff": 0.5921494433592033
    },
    "CHEMBL236_Ki": {
        "cliff": 0.8070285122508446,
        "noncliff": 0.690234532984129
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8343015347979317,
        "noncliff": 0.5810384100433391
    },
    "CHEMBL237_Ki": {
        "cliff": 0.8000667382808889,
        "noncliff": 0.6821224160000587
    },
    "CHEMBL238_Ki": {
        "cliff": 0.72617151622075,
        "noncliff": 0.5972705363720545
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8543621075822172,
        "noncliff": 0.6026837577736307
    },
    "CHEMBL244_Ki": {
        "cliff": 0.769243341850633,
        "noncliff": 0.5985472771400316
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7587092558754209,
        "noncliff": 0.6974629057225243
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6679265403213132,
        "noncliff": 0.5541543465183546
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.7328948082127075,
        "noncliff": 0.374906322452618
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7059905529428735,
        "noncliff": 0.6314294778903787
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.6536271047685728,
        "noncliff": 0.5390935064553651
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.711528248476359,
        "noncliff": 0.578097624883809
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7955825205871109,
        "noncliff": 0.5870339722349465
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1257374818539003,
        "noncliff": 0.8675026402191788
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7300833133810642,
        "noncliff": 0.6497222752812633
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.684530677810241,
        "noncliff": 0.5945691660252648
    },
}
```

## Random Seed 709

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.708011 |
| noncliff test rmse | 0.730062 |
| cliff test rmse    | 0.675862 |
| spearman           | 0.869415 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.630775 |
| noncliff test rmse | 0.526525 |
| cliff test rmse    | 0.884559 |
| spearman           | 0.835151 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.751868 |
| noncliff test rmse | 0.723502 |
| cliff test rmse    | 0.803607 |
| spearman           | 0.695811 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.597504 |
| noncliff test rmse | 0.558407 |
| cliff test rmse    | 0.653844 |
| spearman           | 0.802430 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.753751 |
| noncliff test rmse | 0.675986 |
| cliff test rmse    | 0.858156 |
| spearman           | 0.868812 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.601621 |
| noncliff test rmse | 0.569190 |
| cliff test rmse    | 0.648238 |
| spearman           | 0.942549 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.647624 |
| noncliff test rmse | 0.575980 |
| cliff test rmse    | 0.755020 |
| spearman           | 0.818783 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.684502 |
| noncliff test rmse | 0.672903 |
| cliff test rmse    | 0.704193 |
| spearman           | 0.739897 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.705787 |
| noncliff test rmse | 0.667872 |
| cliff test rmse    | 0.760043 |
| spearman           | 0.797233 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.626041 |
| noncliff test rmse | 0.600170 |
| cliff test rmse    | 0.667556 |
| spearman           | 0.850999 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.683732 |
| noncliff test rmse | 0.606891 |
| cliff test rmse    | 0.880532 |
| spearman           | 0.864335 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.822820 |
| noncliff test rmse | 0.768686 |
| cliff test rmse    | 0.894676 |
| spearman           | 0.790156 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.658005 |
| noncliff test rmse | 0.652445 |
| cliff test rmse    | 0.665112 |
| spearman           | 0.819430 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.651114 |
| noncliff test rmse | 0.574952 |
| cliff test rmse    | 0.760384 |
| spearman           | 0.795979 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.732837 |
| noncliff test rmse | 0.681549 |
| cliff test rmse    | 0.806085 |
| spearman           | 0.845180 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.780719 |
| noncliff test rmse | 0.667629 |
| cliff test rmse    | 0.890569 |
| spearman           | 0.834091 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.707668 |
| noncliff test rmse | 0.650501 |
| cliff test rmse    | 0.777751 |
| spearman           | 0.853608 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.626449 |
| noncliff test rmse | 0.593712 |
| cliff test rmse    | 0.712172 |
| spearman           | 0.840355 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.712576 |
| noncliff test rmse | 0.612136 |
| cliff test rmse    | 0.837946 |
| spearman           | 0.755913 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.686706 |
| noncliff test rmse | 0.624436 |
| cliff test rmse    | 0.749140 |
| spearman           | 0.912233 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.698313 |
| noncliff test rmse | 0.677196 |
| cliff test rmse    | 0.784622 |
| spearman           | 0.762689 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.597373 |
| noncliff test rmse | 0.541919 |
| cliff test rmse    | 0.667391 |
| spearman           | 0.828737 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.417769 |
| noncliff test rmse | 0.364310 |
| cliff test rmse    | 0.733453 |
| spearman           | 0.855453 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.670412 |
| noncliff test rmse | 0.644441 |
| cliff test rmse    | 0.709806 |
| spearman           | 0.791639 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.569143 |
| noncliff test rmse | 0.550714 |
| cliff test rmse    | 0.650279 |
| spearman           | 0.905242 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.639376 |
| noncliff test rmse | 0.586472 |
| cliff test rmse    | 0.707015 |
| spearman           | 0.821271 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.636292 |
| noncliff test rmse | 0.527335 |
| cliff test rmse    | 0.761692 |
| spearman           | 0.819958 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.859217 |
| noncliff test rmse | 0.833343 |
| cliff test rmse    | 1.093798 |
| spearman           | 0.561787 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.672744 |
| noncliff test rmse | 0.611210 |
| cliff test rmse    | 0.723889 |
| spearman           | 0.651462 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.600394 |
| noncliff test rmse | 0.568704 |
| cliff test rmse    | 0.626256 |
| spearman           | 0.854978 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.6758616716535121,
        "noncliff": 0.7300623012700278
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8845593076687465,
        "noncliff": 0.5265251377878393
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.8036069244968385,
        "noncliff": 0.7235023792692677
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6538440396142722,
        "noncliff": 0.5584065389002144
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8581556140984393,
        "noncliff": 0.6759856023243491
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6482380242076499,
        "noncliff": 0.569189846972076
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7550199875789807,
        "noncliff": 0.5759797205943885
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7041933783742118,
        "noncliff": 0.6729026956282057
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7600433552459414,
        "noncliff": 0.6678723166982826
    },
    "CHEMBL228_Ki": {
        "cliff": 0.667556114808779,
        "noncliff": 0.6001698954204074
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8805324171649472,
        "noncliff": 0.6068914199443987
    },
    "CHEMBL233_Ki": {
        "cliff": 0.894676182566129,
        "noncliff": 0.7686857123948863
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6651119208630776,
        "noncliff": 0.6524450021947074
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7603844994685455,
        "noncliff": 0.57495173332731
    },
    "CHEMBL236_Ki": {
        "cliff": 0.8060852938228867,
        "noncliff": 0.6815485878039168
    },
    "CHEMBL237_EC50": {
        "cliff": 0.890568814395794,
        "noncliff": 0.6676294292256479
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7777512500790348,
        "noncliff": 0.6505005312736566
    },
    "CHEMBL238_Ki": {
        "cliff": 0.712172125490015,
        "noncliff": 0.5937117654343191
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8379464601303172,
        "noncliff": 0.6121360733053547
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7491395114976017,
        "noncliff": 0.6244356527057414
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7846221534319299,
        "noncliff": 0.6771958921655571
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6673912713467554,
        "noncliff": 0.5419186902328703
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.7334526339926862,
        "noncliff": 0.36430983312019816
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7098061131263458,
        "noncliff": 0.6444409894487458
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.65027948232232,
        "noncliff": 0.5507137580883203
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.7070149402610462,
        "noncliff": 0.5864718000213495
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7616921443740623,
        "noncliff": 0.5273354421086753
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.0937979331141763,
        "noncliff": 0.8333429225438959
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.723888820067533,
        "noncliff": 0.6112096267168601
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6262559725140304,
        "noncliff": 0.5687036479434538
    },
}
```

## Random Seed 1701

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.717785 |
| noncliff test rmse | 0.733300 |
| cliff test rmse    | 0.695434 |
| spearman           | 0.866552 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.657645 |
| noncliff test rmse | 0.562443 |
| cliff test rmse    | 0.895956 |
| spearman           | 0.822667 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.707424 |
| noncliff test rmse | 0.666237 |
| cliff test rmse    | 0.780544 |
| spearman           | 0.719232 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.567480 |
| noncliff test rmse | 0.543915 |
| cliff test rmse    | 0.602405 |
| spearman           | 0.838638 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.742898 |
| noncliff test rmse | 0.673584 |
| cliff test rmse    | 0.836964 |
| spearman           | 0.879803 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.576556 |
| noncliff test rmse | 0.553848 |
| cliff test rmse    | 0.609758 |
| spearman           | 0.938816 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.656884 |
| noncliff test rmse | 0.584382 |
| cliff test rmse    | 0.765598 |
| spearman           | 0.813402 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.706238 |
| noncliff test rmse | 0.688746 |
| cliff test rmse    | 0.735631 |
| spearman           | 0.733440 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.703317 |
| noncliff test rmse | 0.665707 |
| cliff test rmse    | 0.757153 |
| spearman           | 0.784471 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.665986 |
| noncliff test rmse | 0.640227 |
| cliff test rmse    | 0.707459 |
| spearman           | 0.823714 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.684668 |
| noncliff test rmse | 0.593972 |
| cliff test rmse    | 0.910359 |
| spearman           | 0.858093 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.811886 |
| noncliff test rmse | 0.745104 |
| cliff test rmse    | 0.898945 |
| spearman           | 0.789954 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.670252 |
| noncliff test rmse | 0.665491 |
| cliff test rmse    | 0.676348 |
| spearman           | 0.802080 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.674972 |
| noncliff test rmse | 0.579988 |
| cliff test rmse    | 0.807756 |
| spearman           | 0.789731 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.757046 |
| noncliff test rmse | 0.718211 |
| cliff test rmse    | 0.813723 |
| spearman           | 0.820224 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.713881 |
| noncliff test rmse | 0.592833 |
| cliff test rmse    | 0.828807 |
| spearman           | 0.859315 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.713267 |
| noncliff test rmse | 0.653420 |
| cliff test rmse    | 0.786395 |
| spearman           | 0.848118 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.646163 |
| noncliff test rmse | 0.603189 |
| cliff test rmse    | 0.756150 |
| spearman           | 0.830346 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.730004 |
| noncliff test rmse | 0.615014 |
| cliff test rmse    | 0.871130 |
| spearman           | 0.757247 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.683128 |
| noncliff test rmse | 0.609544 |
| cliff test rmse    | 0.755712 |
| spearman           | 0.909566 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.705927 |
| noncliff test rmse | 0.684699 |
| cliff test rmse    | 0.792723 |
| spearman           | 0.755887 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.589212 |
| noncliff test rmse | 0.543836 |
| cliff test rmse    | 0.647484 |
| spearman           | 0.835249 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.426853 |
| noncliff test rmse | 0.356747 |
| cliff test rmse    | 0.812229 |
| spearman           | 0.851463 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.671872 |
| noncliff test rmse | 0.639128 |
| cliff test rmse    | 0.720944 |
| spearman           | 0.787778 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.576994 |
| noncliff test rmse | 0.561272 |
| cliff test rmse    | 0.647082 |
| spearman           | 0.897969 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.642230 |
| noncliff test rmse | 0.573758 |
| cliff test rmse    | 0.727585 |
| spearman           | 0.826427 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.634731 |
| noncliff test rmse | 0.537024 |
| cliff test rmse    | 0.749125 |
| spearman           | 0.833447 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.898623 |
| noncliff test rmse | 0.866044 |
| cliff test rmse    | 1.187007 |
| spearman           | 0.499540 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.664608 |
| noncliff test rmse | 0.609210 |
| cliff test rmse    | 0.710989 |
| spearman           | 0.667362 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.592379 |
| noncliff test rmse | 0.541829 |
| cliff test rmse    | 0.632460 |
| spearman           | 0.860339 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.6954343597479232,
        "noncliff": 0.7332999674660168
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8959561399175396,
        "noncliff": 0.5624430935214066
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.7805443403757543,
        "noncliff": 0.666237134672941
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6024046000552934,
        "noncliff": 0.5439148759073854
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8369643411483443,
        "noncliff": 0.6735837561103633
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6097580284055075,
        "noncliff": 0.5538483516606223
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7655981626949465,
        "noncliff": 0.5843815722295909
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7356308233513449,
        "noncliff": 0.6887459461717915
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7571528822550427,
        "noncliff": 0.6657072197573142
    },
    "CHEMBL228_Ki": {
        "cliff": 0.7074585869964172,
        "noncliff": 0.6402271223609237
    },
    "CHEMBL231_Ki": {
        "cliff": 0.9103590277455283,
        "noncliff": 0.5939716640725907
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8989446151345162,
        "noncliff": 0.7451044441753666
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6763479002617498,
        "noncliff": 0.6654908027675568
    },
    "CHEMBL235_EC50": {
        "cliff": 0.8077556026414437,
        "noncliff": 0.5799878861137733
    },
    "CHEMBL236_Ki": {
        "cliff": 0.8137234580778727,
        "noncliff": 0.7182113348658162
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8288068330212713,
        "noncliff": 0.5928327318308466
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7863946715755714,
        "noncliff": 0.6534196465012454
    },
    "CHEMBL238_Ki": {
        "cliff": 0.7561498454728433,
        "noncliff": 0.6031886163853601
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8711299343133857,
        "noncliff": 0.6150139799964225
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7557123661750895,
        "noncliff": 0.6095443306621555
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7927230776283204,
        "noncliff": 0.6846985870911911
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6474840649631713,
        "noncliff": 0.5438359754774202
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.812229464458274,
        "noncliff": 0.35674653307484616
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7209439874762819,
        "noncliff": 0.6391282353277553
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.6470823903425188,
        "noncliff": 0.561272250998864
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.7275854243096651,
        "noncliff": 0.5737579726353581
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7491250970596405,
        "noncliff": 0.5370240367748065
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1870065756151031,
        "noncliff": 0.8660435972055632
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.710988709715123,
        "noncliff": 0.6092099732667027
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6324603681370471,
        "noncliff": 0.5418289760327647
    },
}
```

## Random Seed 9001

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.721455 |
| noncliff test rmse | 0.738149 |
| cliff test rmse    | 0.697361 |
| spearman           | 0.868636 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.643503 |
| noncliff test rmse | 0.555815 |
| cliff test rmse    | 0.865627 |
| spearman           | 0.823919 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.710571 |
| noncliff test rmse | 0.668474 |
| cliff test rmse    | 0.785209 |
| spearman           | 0.720149 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.594608 |
| noncliff test rmse | 0.574742 |
| cliff test rmse    | 0.624338 |
| spearman           | 0.814413 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.731887 |
| noncliff test rmse | 0.650983 |
| cliff test rmse    | 0.839645 |
| spearman           | 0.888152 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.602318 |
| noncliff test rmse | 0.571029 |
| cliff test rmse    | 0.647395 |
| spearman           | 0.936106 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.647394 |
| noncliff test rmse | 0.576389 |
| cliff test rmse    | 0.753947 |
| spearman           | 0.819393 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.698091 |
| noncliff test rmse | 0.681812 |
| cliff test rmse    | 0.725498 |
| spearman           | 0.723988 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.715109 |
| noncliff test rmse | 0.680388 |
| cliff test rmse    | 0.765096 |
| spearman           | 0.779429 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.626566 |
| noncliff test rmse | 0.596976 |
| cliff test rmse    | 0.673702 |
| spearman           | 0.853800 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.701149 |
| noncliff test rmse | 0.631079 |
| cliff test rmse    | 0.883959 |
| spearman           | 0.855067 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.797457 |
| noncliff test rmse | 0.737117 |
| cliff test rmse    | 0.876685 |
| spearman           | 0.796210 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.642936 |
| noncliff test rmse | 0.621244 |
| cliff test rmse    | 0.669895 |
| spearman           | 0.838806 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.643430 |
| noncliff test rmse | 0.552542 |
| cliff test rmse    | 0.770416 |
| spearman           | 0.815792 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.726054 |
| noncliff test rmse | 0.686452 |
| cliff test rmse    | 0.783632 |
| spearman           | 0.844232 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.728567 |
| noncliff test rmse | 0.616828 |
| cliff test rmse    | 0.836252 |
| spearman           | 0.854628 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.713838 |
| noncliff test rmse | 0.657432 |
| cliff test rmse    | 0.783118 |
| spearman           | 0.850296 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.630012 |
| noncliff test rmse | 0.605732 |
| cliff test rmse    | 0.695061 |
| spearman           | 0.836369 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.717620 |
| noncliff test rmse | 0.589206 |
| cliff test rmse    | 0.871868 |
| spearman           | 0.758975 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.682691 |
| noncliff test rmse | 0.608337 |
| cliff test rmse    | 0.755954 |
| spearman           | 0.909943 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.695757 |
| noncliff test rmse | 0.684503 |
| cliff test rmse    | 0.743318 |
| spearman           | 0.765591 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.594668 |
| noncliff test rmse | 0.541502 |
| cliff test rmse    | 0.662041 |
| spearman           | 0.832735 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.453011 |
| noncliff test rmse | 0.399312 |
| cliff test rmse    | 0.776566 |
| spearman           | 0.847320 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.680586 |
| noncliff test rmse | 0.636648 |
| cliff test rmse    | 0.745218 |
| spearman           | 0.795524 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.576633 |
| noncliff test rmse | 0.563281 |
| cliff test rmse    | 0.636768 |
| spearman           | 0.895226 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.651473 |
| noncliff test rmse | 0.594540 |
| cliff test rmse    | 0.723902 |
| spearman           | 0.824685 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.649585 |
| noncliff test rmse | 0.550624 |
| cliff test rmse    | 0.765631 |
| spearman           | 0.821189 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.885455 |
| noncliff test rmse | 0.858978 |
| cliff test rmse    | 1.125709 |
| spearman           | 0.542511 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.666183 |
| noncliff test rmse | 0.595934 |
| cliff test rmse    | 0.723851 |
| spearman           | 0.671299 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.591402 |
| noncliff test rmse | 0.547694 |
| cliff test rmse    | 0.626409 |
| spearman           | 0.859565 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.6973607983622734,
        "noncliff": 0.7381488385569593
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8656267600558869,
        "noncliff": 0.555815472154055
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.785208569113067,
        "noncliff": 0.6684738292307132
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6243379864969816,
        "noncliff": 0.5747415551141936
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8396453058005096,
        "noncliff": 0.6509827900577161
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.647395211101129,
        "noncliff": 0.571029170101234
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7539468583801245,
        "noncliff": 0.5763885684349639
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7254978972205588,
        "noncliff": 0.6818124220232736
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7650961192631158,
        "noncliff": 0.6803877756149753
    },
    "CHEMBL228_Ki": {
        "cliff": 0.6737024000343135,
        "noncliff": 0.5969763016394221
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8839585098907224,
        "noncliff": 0.6310788058040987
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8766845671836032,
        "noncliff": 0.7371168521530428
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6698953919866283,
        "noncliff": 0.6212440494130294
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7704155007359244,
        "noncliff": 0.5525420058965729
    },
    "CHEMBL236_Ki": {
        "cliff": 0.7836318922014144,
        "noncliff": 0.6864522217877251
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8362516935796577,
        "noncliff": 0.6168275855432626
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7831175522860111,
        "noncliff": 0.6574321526074367
    },
    "CHEMBL238_Ki": {
        "cliff": 0.6950609893226002,
        "noncliff": 0.6057319074277671
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8718683798021435,
        "noncliff": 0.5892055003273327
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7559540056312478,
        "noncliff": 0.6083368205843402
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7433180364293981,
        "noncliff": 0.6845028662527876
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6620405681301161,
        "noncliff": 0.5415020950196682
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.7765661037742743,
        "noncliff": 0.39931246913321744
    },
    "CHEMBL287_Ki": {
        "cliff": 0.745218317488195,
        "noncliff": 0.6366480591419491
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.6367681373896452,
        "noncliff": 0.5632806525844436
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.7239017619370223,
        "noncliff": 0.5945397106826176
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7656313109807337,
        "noncliff": 0.55062350840814
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1257091850015273,
        "noncliff": 0.8589781368799076
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.723851037075757,
        "noncliff": 0.595933821797455
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6264090644538549,
        "noncliff": 0.547693604014642
    },
}
```
