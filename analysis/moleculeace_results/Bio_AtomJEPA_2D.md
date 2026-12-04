# Atom-JEPA 2D Results (pretrained impl)
timestamp: 2026-12-04T10:43:33.544609
provenance: Chemprop-JEPA-BIO (Bio Atom-JEPA 2D) stage-2 sweep — ckpt models/atomjepa_2d/output/pretrain_bio_full/encoder_step52238.pt (10-epoch PCBA-bio2d stage-2, 1,337,298 train mols x bs256, 52,238 steps, seed 42, init from joint encoder_step684000.pt), frozen per-family configs models/atomjepa_2d/atomjepa2d_sweep_config.yaml, sweep dir (Estes) ~/model-development/chemeleon/models/atomjepa_2d/output/finetune/leaderboard_pretrained (local mirror models/atomjepa_2d/output/finetune_bio/leaderboard_pretrained), verify_sweep PASS 348/348 cells 0 failures, commit b84b916 (code) + 5e46640 (provenance), seeds 42/117/709/1701/9001, date 2026-12-04. Fine-tune recipe: paper H.1.4 (AdamW enc 5e-5 head x10, 10-ep encoder freeze, Huber/BCE, EMA 0.99, patience 10). Shuffle-control: shuffled-42 controls (58 cells) in the same sweep dir, results_*_pretrained_shuffled.json.
## Random Seed 42

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.705493 |
| noncliff test rmse | 0.693171 |
| cliff test rmse    | 0.722427 |
| spearman           | 0.862769 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.593155 |
| noncliff test rmse | 0.510262 |
| cliff test rmse    | 0.802109 |
| spearman           | 0.848069 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.691520 |
| noncliff test rmse | 0.648172 |
| cliff test rmse    | 0.768035 |
| spearman           | 0.733193 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.610400 |
| noncliff test rmse | 0.608564 |
| cliff test rmse    | 0.613254 |
| spearman           | 0.800590 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.734036 |
| noncliff test rmse | 0.637970 |
| cliff test rmse    | 0.859249 |
| spearman           | 0.885278 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.613594 |
| noncliff test rmse | 0.603069 |
| cliff test rmse    | 0.629403 |
| spearman           | 0.940691 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.639664 |
| noncliff test rmse | 0.566855 |
| cliff test rmse    | 0.748412 |
| spearman           | 0.829081 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.688843 |
| noncliff test rmse | 0.687523 |
| cliff test rmse    | 0.691130 |
| spearman           | 0.748823 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.660507 |
| noncliff test rmse | 0.626068 |
| cliff test rmse    | 0.709881 |
| spearman           | 0.811795 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.663936 |
| noncliff test rmse | 0.608261 |
| cliff test rmse    | 0.748814 |
| spearman           | 0.834737 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.680494 |
| noncliff test rmse | 0.586044 |
| cliff test rmse    | 0.913459 |
| spearman           | 0.856125 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.793271 |
| noncliff test rmse | 0.737814 |
| cliff test rmse    | 0.866549 |
| spearman           | 0.800617 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.655311 |
| noncliff test rmse | 0.645485 |
| cliff test rmse    | 0.667780 |
| spearman           | 0.813371 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.672227 |
| noncliff test rmse | 0.597426 |
| cliff test rmse    | 0.780227 |
| spearman           | 0.802250 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.720380 |
| noncliff test rmse | 0.694373 |
| cliff test rmse    | 0.759028 |
| spearman           | 0.850155 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.769621 |
| noncliff test rmse | 0.673437 |
| cliff test rmse    | 0.864808 |
| spearman           | 0.842602 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.686752 |
| noncliff test rmse | 0.638726 |
| cliff test rmse    | 0.746312 |
| spearman           | 0.860782 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.618061 |
| noncliff test rmse | 0.594775 |
| cliff test rmse    | 0.680536 |
| spearman           | 0.845293 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.713129 |
| noncliff test rmse | 0.619796 |
| cliff test rmse    | 0.830848 |
| spearman           | 0.762908 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.671563 |
| noncliff test rmse | 0.596624 |
| cliff test rmse    | 0.745214 |
| spearman           | 0.915130 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.709273 |
| noncliff test rmse | 0.695791 |
| cliff test rmse    | 0.765856 |
| spearman           | 0.753131 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.598268 |
| noncliff test rmse | 0.559126 |
| cliff test rmse    | 0.649172 |
| spearman           | 0.827653 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.428770 |
| noncliff test rmse | 0.353456 |
| cliff test rmse    | 0.834224 |
| spearman           | 0.854181 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.693558 |
| noncliff test rmse | 0.650257 |
| cliff test rmse    | 0.757412 |
| spearman           | 0.759754 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.614721 |
| noncliff test rmse | 0.562875 |
| cliff test rmse    | 0.818890 |
| spearman           | 0.899910 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.616710 |
| noncliff test rmse | 0.564323 |
| cliff test rmse    | 0.683530 |
| spearman           | 0.835087 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.698246 |
| noncliff test rmse | 0.641364 |
| cliff test rmse    | 0.770005 |
| spearman           | 0.827794 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.879613 |
| noncliff test rmse | 0.849820 |
| cliff test rmse    | 1.145755 |
| spearman           | 0.543012 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.694881 |
| noncliff test rmse | 0.659388 |
| cliff test rmse    | 0.725477 |
| spearman           | 0.623342 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.619321 |
| noncliff test rmse | 0.583274 |
| cliff test rmse    | 0.648597 |
| spearman           | 0.833366 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7224268610746846,
        "noncliff": 0.6931710746191837
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8021094908169133,
        "noncliff": 0.510262122229197
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.76803486629063,
        "noncliff": 0.6481721729586347
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6132536901326112,
        "noncliff": 0.6085641784739588
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8592491152829125,
        "noncliff": 0.6379700184031055
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6294028733301369,
        "noncliff": 0.6030693877677701
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7484115387339699,
        "noncliff": 0.5668553806000275
    },
    "CHEMBL218_EC50": {
        "cliff": 0.6911298769164909,
        "noncliff": 0.687522941954881
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7098811097218657,
        "noncliff": 0.6260676304680619
    },
    "CHEMBL228_Ki": {
        "cliff": 0.7488136560582143,
        "noncliff": 0.6082606157551446
    },
    "CHEMBL231_Ki": {
        "cliff": 0.9134587853810239,
        "noncliff": 0.5860444924228224
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8665485246943324,
        "noncliff": 0.7378143225528564
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6677799527516932,
        "noncliff": 0.6454849810392123
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7802266174628969,
        "noncliff": 0.597425859978614
    },
    "CHEMBL236_Ki": {
        "cliff": 0.7590279966967644,
        "noncliff": 0.6943726179464327
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8648084583695053,
        "noncliff": 0.6734374581515413
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7463121588349378,
        "noncliff": 0.6387260580480808
    },
    "CHEMBL238_Ki": {
        "cliff": 0.680535880826323,
        "noncliff": 0.5947751098591942
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8308476825806609,
        "noncliff": 0.6197960386711988
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7452141861218855,
        "noncliff": 0.5966242500891272
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7658560366516304,
        "noncliff": 0.6957913407961762
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6491716883450716,
        "noncliff": 0.5591256099499421
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.8342243131926511,
        "noncliff": 0.3534556084243386
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7574122371962051,
        "noncliff": 0.6502573327107284
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.8188900359497847,
        "noncliff": 0.5628750029371459
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.6835298590262114,
        "noncliff": 0.5643232252480062
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7700053658261643,
        "noncliff": 0.6413641195132469
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1457547673030477,
        "noncliff": 0.8498197370337675
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7254767830248994,
        "noncliff": 0.6593876813142011
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6485966902687981,
        "noncliff": 0.583274016964896
    },
}
```

## Random Seed 117

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.706727 |
| noncliff test rmse | 0.698418 |
| cliff test rmse    | 0.718221 |
| spearman           | 0.870823 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.611177 |
| noncliff test rmse | 0.522479 |
| cliff test rmse    | 0.833096 |
| spearman           | 0.837864 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.701036 |
| noncliff test rmse | 0.666993 |
| cliff test rmse    | 0.762241 |
| spearman           | 0.738119 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.623567 |
| noncliff test rmse | 0.618927 |
| cliff test rmse    | 0.630736 |
| spearman           | 0.790381 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.716527 |
| noncliff test rmse | 0.637076 |
| cliff test rmse    | 0.822311 |
| spearman           | 0.890883 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.613448 |
| noncliff test rmse | 0.621511 |
| cliff test rmse    | 0.600865 |
| spearman           | 0.942164 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.636467 |
| noncliff test rmse | 0.563566 |
| cliff test rmse    | 0.745266 |
| spearman           | 0.830523 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.680439 |
| noncliff test rmse | 0.658183 |
| cliff test rmse    | 0.717456 |
| spearman           | 0.766782 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.663205 |
| noncliff test rmse | 0.634299 |
| cliff test rmse    | 0.705062 |
| spearman           | 0.817403 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.669919 |
| noncliff test rmse | 0.633208 |
| cliff test rmse    | 0.727859 |
| spearman           | 0.840178 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.671635 |
| noncliff test rmse | 0.588721 |
| cliff test rmse    | 0.880617 |
| spearman           | 0.857755 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.792264 |
| noncliff test rmse | 0.742515 |
| cliff test rmse    | 0.858519 |
| spearman           | 0.803759 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.628353 |
| noncliff test rmse | 0.615948 |
| cliff test rmse    | 0.644010 |
| spearman           | 0.835548 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.674505 |
| noncliff test rmse | 0.596345 |
| cliff test rmse    | 0.786777 |
| spearman           | 0.800979 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.737088 |
| noncliff test rmse | 0.697474 |
| cliff test rmse    | 0.794736 |
| spearman           | 0.846719 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.759982 |
| noncliff test rmse | 0.644530 |
| cliff test rmse    | 0.871394 |
| spearman           | 0.848568 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.678801 |
| noncliff test rmse | 0.630296 |
| cliff test rmse    | 0.738857 |
| spearman           | 0.864873 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.617653 |
| noncliff test rmse | 0.600599 |
| cliff test rmse    | 0.664213 |
| spearman           | 0.850216 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.703965 |
| noncliff test rmse | 0.606817 |
| cliff test rmse    | 0.825596 |
| spearman           | 0.768988 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.696977 |
| noncliff test rmse | 0.602918 |
| cliff test rmse    | 0.787415 |
| spearman           | 0.908332 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.669619 |
| noncliff test rmse | 0.664541 |
| cliff test rmse    | 0.691550 |
| spearman           | 0.778897 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.598158 |
| noncliff test rmse | 0.564739 |
| cliff test rmse    | 0.642080 |
| spearman           | 0.826220 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.430618 |
| noncliff test rmse | 0.383658 |
| cliff test rmse    | 0.719589 |
| spearman           | 0.846927 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.678019 |
| noncliff test rmse | 0.626939 |
| cliff test rmse    | 0.752226 |
| spearman           | 0.780873 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.600134 |
| noncliff test rmse | 0.549649 |
| cliff test rmse    | 0.799026 |
| spearman           | 0.903716 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.618100 |
| noncliff test rmse | 0.564236 |
| cliff test rmse    | 0.686644 |
| spearman           | 0.836125 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.728202 |
| noncliff test rmse | 0.668842 |
| cliff test rmse    | 0.803084 |
| spearman           | 0.809509 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.872408 |
| noncliff test rmse | 0.846906 |
| cliff test rmse    | 1.104446 |
| spearman           | 0.545739 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.708541 |
| noncliff test rmse | 0.687931 |
| cliff test rmse    | 0.726672 |
| spearman           | 0.624446 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.629819 |
| noncliff test rmse | 0.589303 |
| cliff test rmse    | 0.662545 |
| spearman           | 0.826352 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.71822149031405,
        "noncliff": 0.6984180009712996
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8330961772421077,
        "noncliff": 0.5224788852613251
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.7622410233480928,
        "noncliff": 0.6669927772852466
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.63073602684499,
        "noncliff": 0.6189272035934763
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8223106560186079,
        "noncliff": 0.6370760909568863
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6008650113411141,
        "noncliff": 0.6215112876335847
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7452655645632139,
        "noncliff": 0.5635658309353091
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7174562792743511,
        "noncliff": 0.6581830062482291
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7050623384409068,
        "noncliff": 0.6342994516301321
    },
    "CHEMBL228_Ki": {
        "cliff": 0.727858737002084,
        "noncliff": 0.6332081498517277
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8806166893793484,
        "noncliff": 0.5887206453422954
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8585191092307222,
        "noncliff": 0.7425152130288977
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6440095771629877,
        "noncliff": 0.6159475209224923
    },
    "CHEMBL235_EC50": {
        "cliff": 0.786777096741597,
        "noncliff": 0.5963451953528087
    },
    "CHEMBL236_Ki": {
        "cliff": 0.7947356178853965,
        "noncliff": 0.6974741824426788
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8713943752155312,
        "noncliff": 0.6445304726001676
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7388571105685104,
        "noncliff": 0.6302963754594838
    },
    "CHEMBL238_Ki": {
        "cliff": 0.6642129891500159,
        "noncliff": 0.600599251617813
    },
    "CHEMBL239_EC50": {
        "cliff": 0.825595673168009,
        "noncliff": 0.6068174459126009
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7874152415405221,
        "noncliff": 0.6029176231437929
    },
    "CHEMBL262_Ki": {
        "cliff": 0.6915499299541469,
        "noncliff": 0.6645414322113138
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6420797150150864,
        "noncliff": 0.5647392630186137
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.7195887173410416,
        "noncliff": 0.3836581755159853
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7522263181871168,
        "noncliff": 0.6269394339020725
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.7990255315660683,
        "noncliff": 0.5496488156448402
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.6866436694675658,
        "noncliff": 0.5642359052091682
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.8030842261506043,
        "noncliff": 0.668841590618883
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.104445688259635,
        "noncliff": 0.846905732334577
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7266717848114469,
        "noncliff": 0.6879314670255886
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6625453297545424,
        "noncliff": 0.5893032790591994
    },
}
```

## Random Seed 709

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.696650 |
| noncliff test rmse | 0.716406 |
| cliff test rmse    | 0.667948 |
| spearman           | 0.872117 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.590306 |
| noncliff test rmse | 0.487820 |
| cliff test rmse    | 0.837053 |
| spearman           | 0.853698 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.752636 |
| noncliff test rmse | 0.743102 |
| cliff test rmse    | 0.770639 |
| spearman           | 0.702714 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.624471 |
| noncliff test rmse | 0.619167 |
| cliff test rmse    | 0.632657 |
| spearman           | 0.781862 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.735041 |
| noncliff test rmse | 0.649041 |
| cliff test rmse    | 0.848797 |
| spearman           | 0.887673 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.597403 |
| noncliff test rmse | 0.588625 |
| cliff test rmse    | 0.610628 |
| spearman           | 0.944431 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.642192 |
| noncliff test rmse | 0.570396 |
| cliff test rmse    | 0.749672 |
| spearman           | 0.829703 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.667448 |
| noncliff test rmse | 0.654197 |
| cliff test rmse    | 0.689859 |
| spearman           | 0.762572 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.656485 |
| noncliff test rmse | 0.623307 |
| cliff test rmse    | 0.704138 |
| spearman           | 0.815142 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.663846 |
| noncliff test rmse | 0.616881 |
| cliff test rmse    | 0.736559 |
| spearman           | 0.836822 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.651405 |
| noncliff test rmse | 0.556334 |
| cliff test rmse    | 0.883602 |
| spearman           | 0.871184 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.809279 |
| noncliff test rmse | 0.755558 |
| cliff test rmse    | 0.880539 |
| spearman           | 0.791930 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.622082 |
| noncliff test rmse | 0.608685 |
| cliff test rmse    | 0.638957 |
| spearman           | 0.842075 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.649443 |
| noncliff test rmse | 0.574291 |
| cliff test rmse    | 0.757414 |
| spearman           | 0.799152 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.732885 |
| noncliff test rmse | 0.692997 |
| cliff test rmse    | 0.790885 |
| spearman           | 0.848197 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.801272 |
| noncliff test rmse | 0.724253 |
| cliff test rmse    | 0.879621 |
| spearman           | 0.836450 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.678127 |
| noncliff test rmse | 0.620304 |
| cliff test rmse    | 0.748679 |
| spearman           | 0.865505 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.596321 |
| noncliff test rmse | 0.573601 |
| cliff test rmse    | 0.657234 |
| spearman           | 0.859084 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.704531 |
| noncliff test rmse | 0.624616 |
| cliff test rmse    | 0.807186 |
| spearman           | 0.769380 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.689334 |
| noncliff test rmse | 0.616974 |
| cliff test rmse    | 0.760897 |
| spearman           | 0.910907 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.671975 |
| noncliff test rmse | 0.656864 |
| cliff test rmse    | 0.734866 |
| spearman           | 0.780448 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.602802 |
| noncliff test rmse | 0.567426 |
| cliff test rmse    | 0.649151 |
| spearman           | 0.826375 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.428550 |
| noncliff test rmse | 0.377618 |
| cliff test rmse    | 0.735229 |
| spearman           | 0.859679 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.689208 |
| noncliff test rmse | 0.634929 |
| cliff test rmse    | 0.767753 |
| spearman           | 0.775597 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.599911 |
| noncliff test rmse | 0.557598 |
| cliff test rmse    | 0.771165 |
| spearman           | 0.898831 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.618914 |
| noncliff test rmse | 0.573223 |
| cliff test rmse    | 0.677898 |
| spearman           | 0.831733 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.658579 |
| noncliff test rmse | 0.578801 |
| cliff test rmse    | 0.755131 |
| spearman           | 0.823596 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.848041 |
| noncliff test rmse | 0.814696 |
| cliff test rmse    | 1.139830 |
| spearman           | 0.578883 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.662301 |
| noncliff test rmse | 0.605999 |
| cliff test rmse    | 0.709367 |
| spearman           | 0.682889 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.605521 |
| noncliff test rmse | 0.575631 |
| cliff test rmse    | 0.629989 |
| spearman           | 0.857667 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.6679476022612831,
        "noncliff": 0.7164063600976364
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8370525181847078,
        "noncliff": 0.4878195245929894
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.7706389843819269,
        "noncliff": 0.7431015094316367
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6326568346629472,
        "noncliff": 0.6191674124624748
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8487972695075245,
        "noncliff": 0.6490409016685351
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.610628304133847,
        "noncliff": 0.5886246534728491
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7496717418335258,
        "noncliff": 0.570396483817386
    },
    "CHEMBL218_EC50": {
        "cliff": 0.6898593574922687,
        "noncliff": 0.6541967643347909
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7041381236813048,
        "noncliff": 0.6233068787768199
    },
    "CHEMBL228_Ki": {
        "cliff": 0.7365588235208183,
        "noncliff": 0.6168814112729498
    },
    "CHEMBL231_Ki": {
        "cliff": 0.8836016210466164,
        "noncliff": 0.5563337121711038
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8805388711630505,
        "noncliff": 0.7555577547733137
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6389571572390537,
        "noncliff": 0.6086848380383802
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7574139413254132,
        "noncliff": 0.5742911367545621
    },
    "CHEMBL236_Ki": {
        "cliff": 0.7908854395121862,
        "noncliff": 0.6929972579119956
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8796206853107676,
        "noncliff": 0.7242529231186066
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7486794904624847,
        "noncliff": 0.620304380907266
    },
    "CHEMBL238_Ki": {
        "cliff": 0.6572338472996839,
        "noncliff": 0.5736012067413311
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8071857162650843,
        "noncliff": 0.6246156822791268
    },
    "CHEMBL244_Ki": {
        "cliff": 0.760897404951799,
        "noncliff": 0.6169743820987169
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7348663974269324,
        "noncliff": 0.656863622046401
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6491508813679082,
        "noncliff": 0.5674260384554051
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.7352292591369208,
        "noncliff": 0.3776178008274099
    },
    "CHEMBL287_Ki": {
        "cliff": 0.76775327222222,
        "noncliff": 0.6349286146227362
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.7711645663412566,
        "noncliff": 0.557598376737111
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.6778978273180993,
        "noncliff": 0.5732225410368654
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7551306150130491,
        "noncliff": 0.5788008619010806
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1398301768840877,
        "noncliff": 0.8146956709057195
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.709367330266853,
        "noncliff": 0.6059992989522339
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6299888694405621,
        "noncliff": 0.5756305125148726
    },
}
```

## Random Seed 1701

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.710004 |
| noncliff test rmse | 0.712581 |
| cliff test rmse    | 0.706372 |
| spearman           | 0.863298 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.635154 |
| noncliff test rmse | 0.544225 |
| cliff test rmse    | 0.863278 |
| spearman           | 0.835769 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.698084 |
| noncliff test rmse | 0.669512 |
| cliff test rmse    | 0.749977 |
| spearman           | 0.738772 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.595143 |
| noncliff test rmse | 0.592356 |
| cliff test rmse    | 0.599465 |
| spearman           | 0.808187 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.741018 |
| noncliff test rmse | 0.657500 |
| cliff test rmse    | 0.851999 |
| spearman           | 0.879907 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.605008 |
| noncliff test rmse | 0.604566 |
| cliff test rmse    | 0.605685 |
| spearman           | 0.939970 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.642337 |
| noncliff test rmse | 0.574601 |
| cliff test rmse    | 0.744474 |
| spearman           | 0.827432 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.695401 |
| noncliff test rmse | 0.679650 |
| cliff test rmse    | 0.721942 |
| spearman           | 0.736627 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.664297 |
| noncliff test rmse | 0.634013 |
| cliff test rmse    | 0.708047 |
| spearman           | 0.812255 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.692659 |
| noncliff test rmse | 0.656133 |
| cliff test rmse    | 0.750454 |
| spearman           | 0.814216 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.665755 |
| noncliff test rmse | 0.554225 |
| cliff test rmse    | 0.930375 |
| spearman           | 0.869001 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.808533 |
| noncliff test rmse | 0.754580 |
| cliff test rmse    | 0.880073 |
| spearman           | 0.792278 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.652110 |
| noncliff test rmse | 0.647999 |
| cliff test rmse    | 0.657379 |
| spearman           | 0.813067 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.666828 |
| noncliff test rmse | 0.579919 |
| cliff test rmse    | 0.789700 |
| spearman           | 0.804612 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.751004 |
| noncliff test rmse | 0.720805 |
| cliff test rmse    | 0.795660 |
| spearman           | 0.834528 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.760617 |
| noncliff test rmse | 0.658388 |
| cliff test rmse    | 0.860893 |
| spearman           | 0.851220 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.683803 |
| noncliff test rmse | 0.624120 |
| cliff test rmse    | 0.756472 |
| spearman           | 0.863266 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.648089 |
| noncliff test rmse | 0.619374 |
| cliff test rmse    | 0.724276 |
| spearman           | 0.833483 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.720258 |
| noncliff test rmse | 0.630319 |
| cliff test rmse    | 0.834408 |
| spearman           | 0.763148 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.689413 |
| noncliff test rmse | 0.617021 |
| cliff test rmse    | 0.761008 |
| spearman           | 0.911081 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.697695 |
| noncliff test rmse | 0.685354 |
| cliff test rmse    | 0.749654 |
| spearman           | 0.754876 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.588933 |
| noncliff test rmse | 0.555404 |
| cliff test rmse    | 0.632946 |
| spearman           | 0.830847 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.424746 |
| noncliff test rmse | 0.360095 |
| cliff test rmse    | 0.788328 |
| spearman           | 0.856335 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.694070 |
| noncliff test rmse | 0.645619 |
| cliff test rmse    | 0.764909 |
| spearman           | 0.766358 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.614024 |
| noncliff test rmse | 0.569772 |
| cliff test rmse    | 0.792568 |
| spearman           | 0.895324 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.615077 |
| noncliff test rmse | 0.552966 |
| cliff test rmse    | 0.692963 |
| spearman           | 0.841151 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.673887 |
| noncliff test rmse | 0.605963 |
| cliff test rmse    | 0.757845 |
| spearman           | 0.826287 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.899800 |
| noncliff test rmse | 0.870099 |
| cliff test rmse    | 1.166015 |
| spearman           | 0.511012 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.664653 |
| noncliff test rmse | 0.635366 |
| cliff test rmse    | 0.690063 |
| spearman           | 0.677098 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.584948 |
| noncliff test rmse | 0.533979 |
| cliff test rmse    | 0.625298 |
| spearman           | 0.869844 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7063721988153853,
        "noncliff": 0.7125813129693548
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.8632784598415149,
        "noncliff": 0.5442247876439731
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.7499768956497904,
        "noncliff": 0.6695122944425043
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.599464965207397,
        "noncliff": 0.5923555734364127
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8519993685606241,
        "noncliff": 0.6575004151372258
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6056851018231556,
        "noncliff": 0.6045660972822
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7444735414866186,
        "noncliff": 0.5746011634352605
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7219423682418666,
        "noncliff": 0.679650174562639
    },
    "CHEMBL219_Ki": {
        "cliff": 0.7080469796333423,
        "noncliff": 0.6340130328082946
    },
    "CHEMBL228_Ki": {
        "cliff": 0.7504535826905264,
        "noncliff": 0.656132600763978
    },
    "CHEMBL231_Ki": {
        "cliff": 0.9303751554770286,
        "noncliff": 0.5542246135641797
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8800731927597107,
        "noncliff": 0.7545801042151674
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6573788289233334,
        "noncliff": 0.6479987816361089
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7897002370930061,
        "noncliff": 0.5799185344562009
    },
    "CHEMBL236_Ki": {
        "cliff": 0.7956596535298521,
        "noncliff": 0.7208051893951285
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8608927452762443,
        "noncliff": 0.6583878967668022
    },
    "CHEMBL237_Ki": {
        "cliff": 0.756472469196422,
        "noncliff": 0.6241203117441637
    },
    "CHEMBL238_Ki": {
        "cliff": 0.7242764483701619,
        "noncliff": 0.619373634120056
    },
    "CHEMBL239_EC50": {
        "cliff": 0.8344079289377972,
        "noncliff": 0.6303192593275262
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7610076884035141,
        "noncliff": 0.6170210655830102
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7496535865603187,
        "noncliff": 0.6853542059998786
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6329464156505475,
        "noncliff": 0.5554040312425615
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.7883284735324636,
        "noncliff": 0.3600952446995099
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7649085451730376,
        "noncliff": 0.6456191740186387
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.7925677265286777,
        "noncliff": 0.5697721323403243
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.6929625886025721,
        "noncliff": 0.5529661135297268
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7578445428479452,
        "noncliff": 0.6059627287850937
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.1660149629766312,
        "noncliff": 0.8700985084297672
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.6900632098032126,
        "noncliff": 0.6353655910870882
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6252977978084338,
        "noncliff": 0.5339788378082446
    },
}
```

## Random Seed 9001

### `CHEMBL1862_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.713341 |
| noncliff test rmse | 0.705572 |
| cliff test rmse    | 0.724099 |
| spearman           | 0.858745 |


### `CHEMBL1871_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.600979 |
| noncliff test rmse | 0.521297 |
| cliff test rmse    | 0.803878 |
| spearman           | 0.843530 |


### `CHEMBL2034_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.684629 |
| noncliff test rmse | 0.644075 |
| cliff test rmse    | 0.756532 |
| spearman           | 0.747947 |


### `CHEMBL2047_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.625520 |
| noncliff test rmse | 0.627119 |
| cliff test rmse    | 0.623017 |
| spearman           | 0.790020 |


### `CHEMBL204_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.714851 |
| noncliff test rmse | 0.635603 |
| cliff test rmse    | 0.820368 |
| spearman           | 0.892600 |


### `CHEMBL2147_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.608230 |
| noncliff test rmse | 0.600751 |
| cliff test rmse    | 0.619530 |
| spearman           | 0.937917 |


### `CHEMBL214_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.643752 |
| noncliff test rmse | 0.576650 |
| cliff test rmse    | 0.745074 |
| spearman           | 0.826178 |


### `CHEMBL218_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.702268 |
| noncliff test rmse | 0.694737 |
| cliff test rmse    | 0.715159 |
| spearman           | 0.744400 |


### `CHEMBL219_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.657160 |
| noncliff test rmse | 0.624143 |
| cliff test rmse    | 0.704599 |
| spearman           | 0.813362 |


### `CHEMBL228_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.662163 |
| noncliff test rmse | 0.617617 |
| cliff test rmse    | 0.731417 |
| spearman           | 0.836535 |


### `CHEMBL231_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.678651 |
| noncliff test rmse | 0.598310 |
| cliff test rmse    | 0.882629 |
| spearman           | 0.860369 |


### `CHEMBL233_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.796078 |
| noncliff test rmse | 0.749073 |
| cliff test rmse    | 0.858940 |
| spearman           | 0.797113 |


### `CHEMBL234_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.621127 |
| noncliff test rmse | 0.602382 |
| cliff test rmse    | 0.644515 |
| spearman           | 0.843538 |


### `CHEMBL235_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.641492 |
| noncliff test rmse | 0.559336 |
| cliff test rmse    | 0.757931 |
| spearman           | 0.816200 |


### `CHEMBL236_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.731179 |
| noncliff test rmse | 0.699558 |
| cliff test rmse    | 0.777769 |
| spearman           | 0.848184 |


### `CHEMBL237_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.779614 |
| noncliff test rmse | 0.685739 |
| cliff test rmse    | 0.872918 |
| spearman           | 0.843928 |


### `CHEMBL237_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.679661 |
| noncliff test rmse | 0.635022 |
| cliff test rmse    | 0.735273 |
| spearman           | 0.863028 |


### `CHEMBL238_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.604282 |
| noncliff test rmse | 0.584511 |
| cliff test rmse    | 0.657780 |
| spearman           | 0.853759 |


### `CHEMBL239_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.706465 |
| noncliff test rmse | 0.603792 |
| cliff test rmse    | 0.834049 |
| spearman           | 0.764279 |


### `CHEMBL244_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.674590 |
| noncliff test rmse | 0.593420 |
| cliff test rmse    | 0.753710 |
| spearman           | 0.913336 |


### `CHEMBL262_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.689320 |
| noncliff test rmse | 0.685486 |
| cliff test rmse    | 0.705969 |
| spearman           | 0.772631 |


### `CHEMBL264_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.586463 |
| noncliff test rmse | 0.556042 |
| cliff test rmse    | 0.626622 |
| spearman           | 0.834780 |


### `CHEMBL2835_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.470266 |
| noncliff test rmse | 0.422847 |
| cliff test rmse    | 0.767639 |
| spearman           | 0.836689 |


### `CHEMBL287_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.709196 |
| noncliff test rmse | 0.648220 |
| cliff test rmse    | 0.796711 |
| spearman           | 0.781654 |


### `CHEMBL2971_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.600990 |
| noncliff test rmse | 0.559212 |
| cliff test rmse    | 0.770431 |
| spearman           | 0.894240 |


### `CHEMBL3979_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.618095 |
| noncliff test rmse | 0.550412 |
| cliff test rmse    | 0.702213 |
| spearman           | 0.837873 |


### `CHEMBL4005_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.676115 |
| noncliff test rmse | 0.607076 |
| cliff test rmse    | 0.761332 |
| spearman           | 0.818418 |


### `CHEMBL4203_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.851247 |
| noncliff test rmse | 0.816778 |
| cliff test rmse    | 1.151566 |
| spearman           | 0.590673 |


### `CHEMBL4616_EC50`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.660592 |
| noncliff test rmse | 0.608872 |
| cliff test rmse    | 0.704090 |
| spearman           | 0.689264 |


### `CHEMBL4792_Ki`

| metric             |    value |
|:-------------------|---------:|
| overall test rmse  | 0.609441 |
| noncliff test rmse | 0.562344 |
| cliff test rmse    | 0.647049 |
| spearman           | 0.850161 |


### Summary

```
results_dict = {
    "CHEMBL1862_Ki": {
        "cliff": 0.7240994752717013,
        "noncliff": 0.7055719776665768
    },
    "CHEMBL1871_Ki": {
        "cliff": 0.803877814387592,
        "noncliff": 0.5212967609342134
    },
    "CHEMBL2034_Ki": {
        "cliff": 0.7565324997925272,
        "noncliff": 0.6440747723349467
    },
    "CHEMBL2047_EC50": {
        "cliff": 0.6230169637680062,
        "noncliff": 0.627118650144696
    },
    "CHEMBL204_Ki": {
        "cliff": 0.8203676842250427,
        "noncliff": 0.6356031459736389
    },
    "CHEMBL2147_Ki": {
        "cliff": 0.6195304117653159,
        "noncliff": 0.6007507255792187
    },
    "CHEMBL214_Ki": {
        "cliff": 0.7450739678940735,
        "noncliff": 0.5766496653288194
    },
    "CHEMBL218_EC50": {
        "cliff": 0.7151586409651297,
        "noncliff": 0.6947373966988973
    },
    "CHEMBL219_Ki": {
        "cliff": 0.704599029835467,
        "noncliff": 0.6241427699092966
    },
    "CHEMBL228_Ki": {
        "cliff": 0.7314171076549693,
        "noncliff": 0.6176171092052823
    },
    "CHEMBL231_Ki": {
        "cliff": 0.882628865291437,
        "noncliff": 0.5983095644667872
    },
    "CHEMBL233_Ki": {
        "cliff": 0.8589404782192032,
        "noncliff": 0.7490725710752411
    },
    "CHEMBL234_Ki": {
        "cliff": 0.6445153978646299,
        "noncliff": 0.6023817431905373
    },
    "CHEMBL235_EC50": {
        "cliff": 0.7579314440687771,
        "noncliff": 0.5593364956648257
    },
    "CHEMBL236_Ki": {
        "cliff": 0.7777689446601204,
        "noncliff": 0.699558276834712
    },
    "CHEMBL237_EC50": {
        "cliff": 0.8729175956569043,
        "noncliff": 0.6857393589897973
    },
    "CHEMBL237_Ki": {
        "cliff": 0.7352728585742384,
        "noncliff": 0.6350223847154914
    },
    "CHEMBL238_Ki": {
        "cliff": 0.6577795576711954,
        "noncliff": 0.5845114204650781
    },
    "CHEMBL239_EC50": {
        "cliff": 0.834048683748667,
        "noncliff": 0.6037924206045089
    },
    "CHEMBL244_Ki": {
        "cliff": 0.7537103281047549,
        "noncliff": 0.5934204249670191
    },
    "CHEMBL262_Ki": {
        "cliff": 0.7059685243269911,
        "noncliff": 0.6854855824865168
    },
    "CHEMBL264_Ki": {
        "cliff": 0.6266220084527223,
        "noncliff": 0.5560415397426729
    },
    "CHEMBL2835_Ki": {
        "cliff": 0.7676391925756701,
        "noncliff": 0.4228469587749008
    },
    "CHEMBL287_Ki": {
        "cliff": 0.7967114170783821,
        "noncliff": 0.6482196636337941
    },
    "CHEMBL2971_Ki": {
        "cliff": 0.7704314615089727,
        "noncliff": 0.5592124539777761
    },
    "CHEMBL3979_EC50": {
        "cliff": 0.7022125678791786,
        "noncliff": 0.5504118036071886
    },
    "CHEMBL4005_Ki": {
        "cliff": 0.7613318514122169,
        "noncliff": 0.6070755948068032
    },
    "CHEMBL4203_Ki": {
        "cliff": 1.151565691924575,
        "noncliff": 0.8167781636283694
    },
    "CHEMBL4616_EC50": {
        "cliff": 0.7040896909152738,
        "noncliff": 0.6088715919812646
    },
    "CHEMBL4792_Ki": {
        "cliff": 0.6470491595407093,
        "noncliff": 0.5623437456828039
    },
}
```
