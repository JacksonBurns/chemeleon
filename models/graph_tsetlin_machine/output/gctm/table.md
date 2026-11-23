# GCTM dev-proxy validation (hpopt 80/20, seeds 42+117)

Baselines = the FROZEN two-stage configs (dev val at the same
seed, output/twostage/freeze_table.md) and the hpopt single-stage
family best (BASELINE_VAL). Metric: val AUC (cls, higher=better)
/ val MAE (reg, lower=better). Best GCTM variant per proxy bolded.

## `tdcommons/dili` (classification) — metric val_auc

| seed | direct | readout_binary | readout_counts | readout_all | 2s base s42/s117 | hp base | verdict |
|---|---|---|---|---|---|---|---|
| 42 | 0.8101 | 0.7879 | **0.8448** | 0.8219 | 0.7235 | 0.7422037422037422 | **WIN** (readout_counts) |
| 117 | 0.7845 | **0.8385** | 0.8129 | 0.8351 | 0.7665 | 0.7422037422037422 | **WIN** (readout_binary) |

- shuffled-stage2 control (seed 42, variant `readout_all`): eval 0.8219 vs control 0.5807 -> **PASS**

## `tdcommons/bbb-martins` (classification) — metric val_auc

| seed | direct | readout_binary | readout_counts | readout_all | 2s base s42/s117 | hp base | verdict |
|---|---|---|---|---|---|---|---|
| 42 | 0.7863 | **0.8284** | 0.7389 | 0.8090 | 0.8386 | 0.8360714285714286 | loss (readout_binary) |
| 117 | 0.7746 | **0.8229** | 0.7640 | 0.8112 | 0.8746 | 0.8360714285714286 | loss (readout_binary) |

- shuffled-stage2 control (seed 42, variant `readout_all`): eval 0.8090 vs control 0.5432 -> **PASS**

## `tdcommons/herg` (classification) — metric val_auc

| seed | direct | readout_binary | readout_counts | readout_all | 2s base s42/s117 | hp base | verdict |
|---|---|---|---|---|---|---|---|
| 42 | **0.8507** | 0.8181 | 0.8227 | 0.8119 | 0.8235 | 0.8069594034797017 | **WIN** (direct) |
| 117 | 0.8219 | 0.8169 | **0.8252** | 0.8219 | 0.8225 | 0.8069594034797017 | **WIN** (readout_counts) |

- shuffled-stage2 control (seed 42, variant `readout_all`): eval 0.8119 vs control 0.4254 -> **PASS**

## `tdcommons/lipophilicity-astrazeneca` (regression) — metric val_mae

| seed | direct | readout_binary | readout_counts | readout_all | 2s base s42/s117 | hp base | verdict |
|---|---|---|---|---|---|---|---|
| 42 | 1.2856 | 0.8915 | 0.8814 | **0.8806** | 0.8645 | 0.9352525324036682 | loss (readout_all) |
| 117 | 1.3769 | 0.8889 | 0.8774 | **0.8758** | 0.8684 | 0.9352525324036682 | loss (readout_all) |

- shuffled-label control (seed 42, variant `readout_all`): eval 0.8806 vs control 0.9672 -> **PASS**

## `polaris/adme-fang-solu-1` (regression) — metric val_mae

| seed | direct | readout_binary | readout_counts | readout_all | 2s base s42/s117 | hp base | verdict |
|---|---|---|---|---|---|---|---|
| 42 | 0.6069 | **0.4893** | 0.5332 | 0.5689 | 0.4609 | 0.39893123408900555 | loss (readout_binary) |
| 117 | 0.6038 | **0.4846** | 0.5034 | 0.5425 | - | 0.39893123408900555 | loss (readout_binary) |

- shuffled-label control (seed 42, variant `readout_all`): eval 0.5689 vs control 0.5929 -> **PASS**

## `CHEMBL1862_Ki` (regression) — metric val_mae

| seed | direct | readout_binary | readout_counts | readout_all | 2s base s42/s117 | hp base | verdict |
|---|---|---|---|---|---|---|---|
| 42 | 1.1687 | **0.8573** | 1.0507 | 0.9421 | 0.8401 | 0.8235772980378206 | loss (readout_binary) |
| 117 | 1.1882 | **0.7653** | 0.8498 | 0.8677 | 0.8288 | 0.8235772980378206 | **WIN** (readout_binary) |

- shuffled-label control (seed 42, variant `readout_all`): eval 0.9421 vs control 1.5715 -> **PASS**

## `CHEMBL4005_Ki` (regression) — metric val_mae

| seed | direct | readout_binary | readout_counts | readout_all | 2s base s42/s117 | hp base | verdict |
|---|---|---|---|---|---|---|---|
| 42 | 1.0126 | **0.6996** | 0.8208 | 0.8148 | 0.6760 | 0.7075787071315058 | loss (readout_binary) |
| 117 | 1.0153 | **0.7562** | 0.8850 | 0.8139 | 0.7077 | 0.7075787071315058 | loss (readout_binary) |

- shuffled-label control (seed 42, variant `readout_all`): eval 0.8148 vs control 0.9936 -> **PASS**

## `CHEMBL234_Ki` (regression) — metric val_mae

| seed | direct | readout_binary | readout_counts | readout_all | 2s base s42/s117 | hp base | verdict |
|---|---|---|---|---|---|---|---|
| 42 | 1.1256 | **0.8054** | 0.8288 | 0.8138 | 0.7886 | 0.8396049974893997 | loss (readout_binary) |
| 117 | 1.1135 | **0.8159** | 0.8361 | 0.8217 | 0.7699 | 0.8396049974893997 | loss (readout_binary) |

- shuffled-label control (seed 42, variant `readout_all`): eval 0.8138 vs control 0.9325 -> **PASS**

## Decision gate

Controls: reg proxies = full shuffled-LABEL pipeline (train labels permuted before the ConvTM fit); cls proxies = shuffled-STAGE2 (readout sees permuted labels, ConvTM real). PASS = eval beats control on the same variant.

Proxy wins vs the frozen 2s config: seed42 2/8, seed117 3/8 (need >=4/8 at both, controls PASS).

**GATE: FAIL** (paired min wins 2/8, controls all PASS)

Grid geometry (S, node cap): `tdcommons/dili` S=101, `tdcommons/bbb-martins` S=67, `tdcommons/herg` S=94, `tdcommons/lipophilicity-astrazeneca` S=70, `polaris/adme-fang-solu-1` S=65, `CHEMBL1862_Ki` S=79, `CHEMBL4005_Ki` S=77, `CHEMBL234_Ki` S=70

## Fit costs (wall s, max per proxy incl. readout scoring)

- `tdcommons/bbb-martins`: 527s
- `polaris/adme-fang-solu-1`: 499s
- `tdcommons/herg`: 416s
- `tdcommons/dili`: 414s
- `CHEMBL4005_Ki`: 394s
- `CHEMBL1862_Ki`: 345s
- `tdcommons/lipophilicity-astrazeneca`: 320s
- `CHEMBL234_Ki`: 274s