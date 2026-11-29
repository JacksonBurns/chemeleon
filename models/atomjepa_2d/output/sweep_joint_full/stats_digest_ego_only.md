# WSP phase I — statistical digest: EGO arm only (PATCH-B retired from the leaderboards)

Date: 2026-11-28 · branch `dev/atomjepa2d` · owner: Hermes (Subagent I)

All four analysis notebooks re-executed fresh with the **AtomJEPA_2D (ego,
recipe-A joint) arm only** in every pool — `analysis/hsd.ipynb` +
`analysis/cliffs.ipynb` (full pool) and `analysis/hsd_subset.ipynb` +
`analysis/cliffs_subset.ipynb` (published-paper pool, 9 models incl.
AtomJEPA_2D) — via

```
conda run -n graph-tm jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=chemeleon --ExecutePreprocessor.timeout=900
```

All four executed **exit 0, zero cell errors** (logs
`analysis/*_exec_20261128c.log`). The retired patchb arm
(`AtomJEPA_2D_PatchB` MDs, git-deleted per Jackson) is now **absent from every
ranking table, figure, and CSV** (grep over the executed notebooks: 0
`PatchB` occurrences). Raw extracted cells: `stats_digest_raw_ego_only.json`.
Plots: `plots/exec_20261128c_*.png` copies in `analysis/*/` + readable-named
grids/rankings in `plots/` (polaris_grid, polaris_ranking, mace_grid,
mace_ranking, polaris_subset_grid, polaris_subset_selected, mace_subset_grid,
mace_subset_cliffdiff).

Leaderboard MD inputs: `analysis/{polaris,moleculeace}_results/AtomJEPA_2D.md`
(ckpt `output/pretrain_joint/encoder_step684000.pt`, sweep
`output/sweep_joint_full`, frozen `atomjepa2d_sweep_config.yaml`, seeds
42/117/709/1701/9001).

## 1. Full pool — Polaris (hsd.ipynb)

Friedman chi2 = **179.02**, p = **3.742e-30**, 28 complete benchmarks ×
**k = 16 models** (MSE/MAE scaled per benchmark, higher = better). Nemenyi
**CD = 2.49** (α = 0.05, n = 28, k = 16).

| model | avg rank | mean score | rank Δ vs CheMeleon | signif. (Nemenyi) | Tukey winner-set win rate |
|---|---|---|---|---|---|
| **AtomJEPA_2D (ego)** | **4.32** | 0.7350 | −0.25 | False | **89.3% (25/28)** |
| CheMeleon | 4.57 | 0.7393 | 0.00 | — | 71.4% (20/28) |
| RF_Morgan_Physchem | 4.96 | 0.7054 | +0.39 | False | 60.7% (17/28) |
| RF | 5.68 | 0.6749 | +1.11 | False | 60.7% (17/28) |
| minimol | 5.71 | 0.6708 | +1.14 | False | 64.3% (18/28) |
| MLP_PLR_Pretrained | 6.64 | 0.6709 | +2.07 | False | 42.9% (12/28) |
| fastprop | 7.57 | 0.6622 | +3.00 | **True** | 42.9% (12/28) |
| RF_Mordred | 9.00 | 0.6449 | +4.43 | **True** | 42.9% (12/28) |
| PCA_MLP_Prefitted | 9.54 | 0.6352 | +4.96 | **True** | 32.1% (9/28) |
| PCA_MLP | 9.57 | 0.6358 | +5.00 | **True** | 32.1% (9/28) |
| MoLFormer | 9.61 | 0.5547 | +5.04 | **True** | 32.1% (9/28) |
| Chemprop_Mordred | 9.82 | 0.6097 | +5.25 | **True** | 32.1% (9/28) |
| Chemprop | 10.11 | 0.5910 | +5.54 | **True** | 25.0% (7/28) |
| RF_Morgan | 10.21 | 0.6120 | +5.64 | **True** | 42.9% (12/28) |
| MolCLR | 13.93 | 0.4434 | +9.36 | **True** | 14.3% (4/28) |
| GraphTM | 14.75 | 0.3794 | +10.18 | **True** | 7.1% (2/28) |

**Ego is #1 by average rank (4.32)**, best winner-set rate (25/28 = 89.3%).
Full CSV: `analysis/hsd/nemenyi_ranks.csv`.

## 2. Full pool — MoleculeACE (cliffs.ipynb)

Friedman chi2 = **336.76**, p = **2.448e-63**, 30 complete benchmarks ×
**k = 15 models** (molecule-count-weighted cliff+noncliff RMSE, lower =
better). Nemenyi **CD = 2.26** (α = 0.05, n = 30, k = 15).

| model | avg rank | mean RMSE | rank Δ vs CheMeleon | signif. (Nemenyi) | Tukey winner-set rate |
|---|---|---|---|---|---|
| CheMeleon | 2.20 | 0.6614 | 0.00 | — | 96.7% (29/30) |
| **AtomJEPA_2D (ego)** | **2.73** | 0.6686 | +0.53 | False | **86.7% (26/30)** |
| RF_Morgan | 3.87 | 0.6889 | +1.67 | False | 56.7% (17/30) |
| minimol | 4.10 | 0.6958 | +1.90 | False | 53.3% (16/30) |
| RF | 4.53 | 0.6985 | +2.33 | **True** | 56.7% (17/30) |
| fastprop | 6.70 | 0.7296 | +4.50 | **True** | 10.0% (3/30) |
| RF_Mordred | 7.77 | 0.7316 | +5.57 | **True** | 23.3% (7/30) |
| MoLFormer | 8.60 | 0.7414 | +6.40 | **True** | 6.7% (2/30) |
| MLP_PLR_Pretrained | 8.60 | 0.7401 | +6.40 | **True** | 6.7% (2/30) |
| PCA_MLP_Prefitted | 9.10 | 0.7448 | +6.90 | **True** | 3.3% (1/30) |
| PCA_MLP | 9.73 | 0.7490 | +7.53 | **True** | 3.3% (1/30) |
| Chemprop_Mordred | 10.37 | 0.7559 | +8.17 | **True** | 6.7% (2/30) |
| Chemprop | 12.80 | 0.8287 | +10.60 | **True** | — |
| GraphTM | 14.07 | 0.9288 | +11.87 | **True** | — |
| MolCLR | 14.83 | 0.9749 | +12.63 | **True** | — |

Cliff t-test: **nonsignificant differences vs best: ego 0/30 (0.0%)** — best
in pool (with RF 0/30); CheMeleon 3, RF_Morgan 1, RF_Mordred 2, rest ≥4.
Ego appears in **26/30** Tukey winner sets. Cliff-consistency (beats CheMeleon
on ALL of cliff+noncliff+overall): ego 1/30 = 3.3% (pool-leading consistency
belongs to MolCLR 53.3% — a small-n cliff-slice artifact, documented in
FINDINGS). CSV: `analysis/cliffs/nemenyi_ranks.csv`.

## 3. Published-paper pool — Polaris (hsd_subset.ipynb, k = 9)

Friedman chi2 = **90.93**, p = **3.006e-16**, 28 benchmarks × 9 models,
**CD = 1.43**.

| model | avg rank | mean score | rank Δ vs CheMeleon | signif. | win rate |
|---|---|---|---|---|---|
| **AtomJEPA_2D (ego)** | **3.04** | 0.7246 | −0.11 | False | **85.7% (24/28)** |
| CheMeleon | 3.14 | 0.7333 | 0.00 | — | 71.4% (20/28) |
| minimol | 3.61 | 0.6603 | +0.46 | False | 67.9% (19/28) |
| RF | 3.86 | 0.6577 | +0.71 | False | 60.7% (17/28) |
| fastprop | 5.14 | 0.6512 | +2.00 | **True** | 35.7% (10/28) |
| RF_Mordred | 5.57 | 0.6331 | +2.43 | **True** | 42.9% (12/28) |
| MoLFormer | 6.07 | 0.5249 | +2.93 | **True** | 28.6% (8/28) |
| Chemprop | 6.32 | 0.5785 | +3.18 | **True** | 28.6% (8/28) |
| MolCLR | 8.25 | 0.4001 | +5.11 | **True** | 10.7% (3/28) |

Strata: **small (<600) win rate ego 85.7% (12/14)** — 1st; RF 71.4%, minimol
64.3%, CheMeleon 64.3%. **large (>600) win rate ego 85.7% (12/14)** — 1st;
CheMeleon 78.6%, minimol 71.4%.

## 4. Published-paper pool — MoleculeACE (cliffs_subset.ipynb, k = 9)

Friedman chi2 = **194.12**, p = **1.109e-37**, 30 benchmarks × 9 models,
**CD = 1.39**.

| model | avg rank | mean RMSE | rank Δ vs CheMeleon | signif. | win rate |
|---|---|---|---|---|---|
| CheMeleon | 1.83 | 0.6614 | 0.00 | — | 93.3% (28/30) |
| **AtomJEPA_2D (ego)** | **2.33** | 0.6686 | +0.50 | False | **73.3% (22/30)** |
| minimol | 3.27 | 0.6958 | +1.43 | **True** | 33.3% (10/30) |
| RF | 3.50 | 0.6985 | +1.67 | **True** | 46.7% (14/30) |
| fastprop | 5.43 | 0.7296 | +3.60 | **True** | 6.7% (2/30) |
| RF_Mordred | 5.73 | 0.7316 | +3.90 | **True** | 20.0% (6/30) |
| MoLFormer | 6.00 | 0.7414 | +4.17 | **True** | 6.7% (2/30) |
| Chemprop | 7.90 | 0.8287 | +6.07 | **True** | — |
| MolCLR | 9.00 | 0.9749 | +7.17 | **True** | — |

Cliff t-test nonsignificant counts: **ego 0/30 (0.0%)** (RF 0, CheMeleon 3,
RF_Mordred 2, rest ≥5). Ego is the only model besides CheMeleon inside the CD.
CHEMBL1862_Ki winner set: {AtomJEPA_2D, CheMeleon, RF, RF_Mordred, minimol}.

## Read (phase H addendum confirmed on the ego-only boards)

With the patchb arm retired the ego arm is #1 by average rank on Polaris
(both pools) and #2 — inside CheMeleon's CD — on MoleculeACE (both pools),
top-2 winner-set rates everywhere, and 0/30 nonsignificant cliff deficits.
All leaderboard assets are now internally consistent with a single AtomJEPA 2D
entry: `AtomJEPA 2D` = the recipe-A joint-ego model at encoder_step684000.pt.
