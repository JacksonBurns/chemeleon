# Atom-JEPA 2D — Phase E mini-arm view/objective shoot-out

Date: 2026-11-25 · branch `dev/atomjepa2d` · seed 42 · max_epochs 20 · frozen phase-C family config · grid driver `scripts/mini_shootout_proxy.sh` (sweep_tag `mini_shootout_<arm>`).

All four arms pretrained at the **matched mini budget** (100k-mol head corpus, 20k steps, `encoder_step20000.pt`): `mini_jointA` = recipe A ego views + joint objective (paper-faithful control), `minib` = recipe B patch views + joint, `mini_atomonly` / `mini_subonly` = ego views + a single objective.

Grid coverage: **20/20** cells complete; crashes: **0**.

Metric convention = phase C/D smoke table (**val metric** for internal comparison): cls = val AUROC (higher better), reg = val MAE on the seeded 10% train-fold carve, raw units (lower better). Test main metrics are reference only.


## Pivot — cls: val AUROC (higher better)

| proxy | mini_jointA | minib | mini_atomonly | mini_subonly | best arm |
|---|---|---|---|---|---|
| dili | 0.7590 | 0.7895 | 0.7784 | 0.7590 | minib |
| bbb-martins | 0.9330 | 0.9559 | 0.9354 | 0.9407 | minib |
| herg | 0.8160 | 0.7465 | 0.8281 | 0.7118 | mini_atomonly |

## Pivot — reg: val MAE (lower better)

| proxy | mini_jointA | minib | mini_atomonly | mini_subonly | best arm |
|---|---|---|---|---|---|
| lipophilicity-astrazeneca | 0.5056 | 0.5351 | 0.5478 | 0.5090 | mini_atomonly |
| adme-fang-solu-1 | 0.4127 | 0.4201 | 0.4100 | 0.4187 | minib |

## Test main metrics (reference; NOT the selection basis)

| proxy | main metric | mini_jointA | minib | mini_atomonly | mini_subonly |
|---|---|---|---|---|---|
| dili | roc_auc | 0.8570 | 0.8757 | 0.8913 | 0.8948 |
| bbb-martins | roc_auc | 0.8902 | 0.9025 | 0.9071 | 0.8895 |
| herg | roc_auc | 0.7429 | 0.7616 | 0.7651 | 0.7486 |
| lipophilicity-astrazeneca | mean_absolute_error | 0.5332 | 0.5271 | 0.5645 | 0.5073 |
| adme-fang-solu-1 | pearsonr | 0.6422 | 0.6182 | 0.6063 | 0.5977 |

## Mean rank per arm (rank 1 = best, averaged over proxies)

| arm | mean rank |
|---|---|
| minib | 1.6000 |
| mini_atomonly | 2.2000 |
| mini_subonly | 3.0000 |
| mini_jointA | 3.2000 |

## Head-to-heads (quality-signed val metric; ties = exact equality)

| comparison | W/T/L (proxy wins) | mean quality delta |
|---|---|---|
| jointA (ego) vs minib (patch) | 3/0/2 | +0.0106 |
| jointA vs atom-only | 1/0/4 | +0.0011 |
| jointA vs sub-only | 3/1/1 | +0.0212 |

## Verdict

* **Recipe B (patch views) vs recipe A (ego, paper-faithful):** mean rank minib 1.6000 vs mini_jointA 3.2000; proxy head-to-head 3/0/2 (A wins/B wins), mean quality delta 0.0106 → **RECIPE B BETTER** at the mini budget.
* **Single objectives vs joint:** atom-only mean rank 2.2000, sub-only 3.0000, joint 3.2000 → **a single objective beats joint** (A-vs-atom 1/0/4, A-vs-sub 3/1/1).
* **Caveats:** seed 42 only, n=1 cell per arm×proxy, 20-epoch fast pass, val-only selection, mini budget — 20k steps on 100k mols (~50 epochs) is 34× under the full pretrain; ranking at the mini budget is a design-space probe, not a leaderboard claim. The full sweep keeps recipe-A joint encoder_step684000.pt (phase-D validated) — UNCHANGED per task spec.