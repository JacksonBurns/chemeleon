# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 12:59:29.517206
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/pkis2-kit-wt-cls-v2` polaris table

|    | Test set   | Target label   | Metric      |      Score |
|---:|:-----------|:---------------|:------------|-----------:|
|  0 | test       | CLS_KIT        | mcc         | -0.0451127 |
|  1 | test       | CLS_KIT        | f1          |  0         |
|  2 | test       | CLS_KIT        | accuracy    |  0.801724  |
|  3 | test       | CLS_KIT        | roc_auc     |  0.55029   |
|  4 | test       | CLS_KIT        | pr_auc      |  0.220912  |
|  5 | test       | CLS_KIT        | cohen_kappa | -0.0167683 |


### `polaris/pkis2-kit-wt-cls-v2`

Fit time: 16.0s (524 graphs x 40 epochs) task=classification

| metric      |      score |
|:------------|-----------:|
| pr_auc      |  0.220912  |
| mcc         | -0.0451127 |
| f1          |  0         |
| accuracy    |  0.801724  |
| roc_auc     |  0.55029   |
| cohen_kappa | -0.0167683 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 12:59:49.716042
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/pkis2-ret-wt-cls-v2` polaris table

|    | Test set   | Target label   | Metric      |    Score |
|---:|:-----------|:---------------|:------------|---------:|
|  0 | test       | CLS_RET        | roc_auc     | 0.540317 |
|  1 | test       | CLS_RET        | cohen_kappa | 0        |
|  2 | test       | CLS_RET        | f1          | 0        |
|  3 | test       | CLS_RET        | accuracy    | 0.839623 |
|  4 | test       | CLS_RET        | pr_auc      | 0.173218 |
|  5 | test       | CLS_RET        | mcc         | 0        |


### `polaris/pkis2-ret-wt-cls-v2`

Fit time: 14.4s (534 graphs x 40 epochs) task=classification

| metric      |    score |
|:------------|---------:|
| pr_auc      | 0.173218 |
| roc_auc     | 0.540317 |
| cohen_kappa | 0        |
| f1          | 0        |
| accuracy    | 0.839623 |
| mcc         | 0        |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:00:08.237177
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/ames` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.412013 |


### `tdcommons/ames`

Fit time: 163.1s (5821 graphs x 40 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| roc_auc  | 0.412013 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:02:57.502752
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/bbb-martins` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.353561 |


### `tdcommons/bbb-martins`

Fit time: 45.5s (1624 graphs x 40 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| roc_auc  | 0.353561 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:03:48.236730
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/bioavailability-ma` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.478384 |


### `tdcommons/bioavailability-ma`

Fit time: 14.8s (512 graphs x 40 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| roc_auc  | 0.478384 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:04:07.098550
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/cyp2c9-substrate-carbonmangels` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.363288 |


### `tdcommons/cyp2c9-substrate-carbonmangels`

Fit time: 14.9s (534 graphs x 40 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| pr_auc   | 0.363288 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:04:26.170952
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/cyp2d6-substrate-carbonmangels` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | pr_auc   | 0.495832 |


### `tdcommons/cyp2d6-substrate-carbonmangels`

Fit time: 15.8s (532 graphs x 40 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| pr_auc   | 0.495832 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:04:46.080372
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/cyp3a4-substrate-carbonmangels` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.430832 |


### `tdcommons/cyp3a4-substrate-carbonmangels`

Fit time: 16.7s (535 graphs x 40 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| roc_auc  | 0.430832 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:05:07.006084
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/dili` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.341087 |


### `tdcommons/dili`

Fit time: 12.0s (379 graphs x 40 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| roc_auc  | 0.341087 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:05:23.215079
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/herg` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.426362 |


### `tdcommons/herg`

Fit time: 16.3s (523 graphs x 40 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| roc_auc  | 0.426362 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:05:43.655627
impl=single clauses=200 T=200 s=2.0 s_norm=0.2 depth=3
epochs=40 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/pgp-broccatelli` polaris table

|    | Test set   | Target label   | Metric   |    Score |
|---:|:-----------|:---------------|:---------|---------:|
|  0 | test       | Y              | roc_auc  | 0.550453 |


### `tdcommons/pgp-broccatelli`

Fit time: 30.7s (973 graphs x 40 epochs) task=classification

| metric   |    score |
|:---------|---------:|
| roc_auc  | 0.550453 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:06:18.568761
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/adme-fang-hclint-1`

Fit time: 17.9s (2229 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | LOG_HLM_CLint  | mean_squared_error  |  0.410386   |
|  1 | test       | LOG_HLM_CLint  | r2                  | -0.0565804  |
|  2 | test       | LOG_HLM_CLint  | spearmanr           |  0.0771008  |
|  3 | test       | LOG_HLM_CLint  | explained_var       |  0.00277862 |
|  4 | test       | LOG_HLM_CLint  | mean_absolute_error |  0.530473   |
|  5 | test       | LOG_HLM_CLint  | pearsonr            |  0.0864541  |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:06:42.778370
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/adme-fang-hppb-1`

Fit time: 2.1s (126 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | LOG_HPPB       | explained_var       | -0.00617147 |
|  1 | test       | LOG_HPPB       | pearsonr            |  0.0638877  |
|  2 | test       | LOG_HPPB       | mean_absolute_error |  0.703458   |
|  3 | test       | LOG_HPPB       | mean_squared_error  |  0.625489   |
|  4 | test       | LOG_HPPB       | spearmanr           |  0.0764351  |
|  5 | test       | LOG_HPPB       | r2                  | -0.0327762  |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:06:49.053749
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/adme-fang-perm-1`

Fit time: 15.9s (1919 graphs x 15 epochs) task=regression

|    | Test set   | Target label     | Metric              |      Score |
|---:|:-----------|:-----------------|:--------------------|-----------:|
|  0 | test       | LOG_MDR1-MDCK_ER | pearsonr            |  0.294805  |
|  1 | test       | LOG_MDR1-MDCK_ER | spearmanr           |  0.324775  |
|  2 | test       | LOG_MDR1-MDCK_ER | mean_squared_error  |  0.546584  |
|  3 | test       | LOG_MDR1-MDCK_ER | mean_absolute_error |  0.557543  |
|  4 | test       | LOG_MDR1-MDCK_ER | r2                  | -0.103334  |
|  5 | test       | LOG_MDR1-MDCK_ER | explained_var       |  0.0134314 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:07:10.885001
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/adme-fang-rclint-1`

Fit time: 18.4s (2218 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | LOG_RLM_CLint  | spearmanr           |  0.130462   |
|  1 | test       | LOG_RLM_CLint  | mean_absolute_error |  0.633674   |
|  2 | test       | LOG_RLM_CLint  | r2                  | -0.00277679 |
|  3 | test       | LOG_RLM_CLint  | explained_var       |  0.00592923 |
|  4 | test       | LOG_RLM_CLint  | mean_squared_error  |  0.566111   |
|  5 | test       | LOG_RLM_CLint  | pearsonr            |  0.127544   |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:07:35.636974
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/adme-fang-rppb-1`

Fit time: 1.9s (111 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | LOG_RPPB       | explained_var       | -0.0563623 |
|  1 | test       | LOG_RPPB       | spearmanr           | -0.0910876 |
|  2 | test       | LOG_RPPB       | mean_squared_error  |  0.978642  |
|  3 | test       | LOG_RPPB       | r2                  | -0.101476  |
|  4 | test       | LOG_RPPB       | pearsonr            | -0.128221  |
|  5 | test       | LOG_RPPB       | mean_absolute_error |  0.860591  |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:07:41.835436
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/adme-fang-solu-1`

Fit time: 14.0s (1578 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |      Score |
|---:|:-----------|:---------------|:--------------------|-----------:|
|  0 | test       | LOG_SOLUBILITY | r2                  | -0.157034  |
|  1 | test       | LOG_SOLUBILITY | spearmanr           |  0.195271  |
|  2 | test       | LOG_SOLUBILITY | pearsonr            |  0.191578  |
|  3 | test       | LOG_SOLUBILITY | mean_absolute_error |  0.463325  |
|  4 | test       | LOG_SOLUBILITY | mean_squared_error  |  0.627319  |
|  5 | test       | LOG_SOLUBILITY | explained_var       |  0.0125234 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:08:01.498090
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/pkis2-egfr-wt-reg-v2`

Fit time: 5.3s (496 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |        Score |
|---:|:-----------|:---------------|:--------------------|-------------:|
|  0 | test       | EGFR           | spearmanr           |  -0.107266   |
|  1 | test       | EGFR           | mean_absolute_error |  20.7588     |
|  2 | test       | EGFR           | mean_squared_error  | 862.029      |
|  3 | test       | EGFR           | pearsonr            |  -0.0506832  |
|  4 | test       | EGFR           | explained_var       |  -0.00744847 |
|  5 | test       | EGFR           | r2                  |  -0.0698221  |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:08:11.200077
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/pkis2-kit-wt-reg-v2`

Fit time: 5.7s (524 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |         Score |
|---:|:-----------|:---------------|:--------------------|--------------:|
|  0 | test       | KIT            | spearmanr           |    0.135404   |
|  1 | test       | KIT            | pearsonr            |    0.0974372  |
|  2 | test       | KIT            | mean_absolute_error |   29.3984     |
|  3 | test       | KIT            | mean_squared_error  | 1504.74       |
|  4 | test       | KIT            | r2                  |   -0.247004   |
|  5 | test       | KIT            | explained_var       |    0.00526257 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:08:21.652420
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `polaris/pkis2-ret-wt-reg-v2`

Fit time: 5.5s (534 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |       Score |
|---:|:-----------|:---------------|:--------------------|------------:|
|  0 | test       | RET            | pearsonr            |  nan        |
|  1 | test       | RET            | explained_var       |    0        |
|  2 | test       | RET            | mean_squared_error  | 1634.41     |
|  3 | test       | RET            | mean_absolute_error |   27.5387   |
|  4 | test       | RET            | r2                  |   -0.376454 |
|  5 | test       | RET            | spearmanr           |  nan        |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:08:31.973501
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/caco2-wang`

Fit time: 7.6s (728 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |   Score |
|---:|:-----------|:---------------|:--------------------|--------:|
|  0 | test       | Y              | mean_absolute_error | 0.57721 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:08:44.336152
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/clearance-hepatocyte-az`

Fit time: 9.8s (970 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | 0.0432223 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:08:58.978598
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/clearance-microsome-az`

Fit time: 8.4s (881 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric    |    Score |
|---:|:-----------|:---------------|:----------|---------:|
|  0 | test       | Y              | spearmanr | 0.381293 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:09:12.345035
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/half-life-obach`

Fit time: 5.2s (532 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | -0.042098 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:09:22.143471
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/ld50-zhu`

Fit time: 38.8s (5907 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.830974 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:10:09.175199
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/lipophilicity-astrazeneca`

Fit time: 30.3s (3360 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |    Score |
|---:|:-----------|:---------------|:--------------------|---------:|
|  0 | test       | Y              | mean_absolute_error | 0.963823 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:10:47.187786
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/ppbr-az`

Fit time: 22.8s (2231 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric              |   Score |
|---:|:-----------|:---------------|:--------------------|--------:|
|  0 | test       | Y              | mean_absolute_error |  9.9207 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
# Graph Tsetlin Machine Results (single impl)
timestamp: 2026-11-21 13:11:16.382550
impl=single clauses=1000 T=200 s=1.0 s_norm=5.0 depth=3
epochs=15 hypervector_size=256
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=16

## Random Seed 42


### `tdcommons/vdss-lombardo`

Fit time: 8.3s (904 graphs x 15 epochs) task=regression

|    | Test set   | Target label   | Metric    |     Score |
|---:|:-----------|:---------------|:----------|----------:|
|  0 | test       | Y              | spearmanr | -0.060533 |



metrics JSON written to output/benchmark_polaris_tuned/results_polaris_single_shuffled.json
