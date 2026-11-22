# Graph Tsetlin Machine Results (two-stage impl)
timestamp: 2026-11-22 09:39:28.487787
impl=two-stage clauses=2000 T=1000 s=1.0 s_norm=1.0 depth=2
epochs=25 hypervector_size=128
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=8

## Random Seed 42


### `CHEMBL1862_Ki`

Fit time: 9.1s (633 graphs x 25 epochs) task=regression

| metric            |    score |
|:------------------|---------:|
| mae               | 0.839356 |
| rmse              | 1.12647  |
| mae_mean_baseline | 1.24648  |
| spearman          | 0.721406 |
| cliff_rmse        | 0.878281 |
| noncliff_rmse     | 1.2742   |



metrics JSON written to output/pilot2s_1862/results_moleculeace_two-stage.json
# Graph Tsetlin Machine Results (two-stage impl)
timestamp: 2026-11-22 09:39:40.128743
impl=two-stage clauses=2000 T=1000 s=1.0 s_norm=1.0 depth=2
epochs=25 hypervector_size=128
hypervector_bits=2 one_hot=False
message_size=256 message_bits=2
max_included_literals=8

## Random Seed 42


### `CHEMBL1862_Ki`

Fit time: 8.3s (633 graphs x 25 epochs) task=regression

| metric            |     score |
|:------------------|----------:|
| mae               | 1.39703   |
| rmse              | 1.72593   |
| mae_mean_baseline | 1.24648   |
| spearman          | 0.0801866 |
| cliff_rmse        | 1.434     |
| noncliff_rmse     | 1.90692   |



metrics JSON written to output/pilot2s_1862/results_moleculeace_two-stage.json
