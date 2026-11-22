# Graph Tsetlin Machine Results (two-stage impl)
timestamp: 2026-11-22 09:38:58.631983
impl=two-stage clauses=2000 T=200 s=2.0 s_norm=1.0 depth=4
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=8

## Random Seed 42


### `tdcommons/dili` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.738043 |


### `tdcommons/dili`

Fit time: 8.3s (379 graphs x 15 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| roc_auc  | 0.738043 |



metrics JSON written to output/pilot2s_dili/results_polaris_two-stage.json
# Graph Tsetlin Machine Results (two-stage impl)
timestamp: 2026-11-22 09:39:10.186248
impl=two-stage clauses=2000 T=200 s=2.0 s_norm=1.0 depth=4
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=8

## Random Seed 42


### `tdcommons/dili` polaris table

|    | Test set   | Target label   | Metric   |   Score |
|---:|:-----------|:---------------|:---------|--------:|
|  0 | test       | Y              | roc_auc  |   0.525 |


### `tdcommons/dili`

Fit time: 6.8s (379 graphs x 15 epochs) task=classification

| metric   |   score |
|:---------|--------:|
| roc_auc  |   0.525 |



metrics JSON written to output/pilot2s_dili/results_polaris_two-stage.json
