# Atom-JEPA 2D — Phase D: checkpoint-axis proxy validation

Date: 2026-11-24 · branch `dev/atomjepa2d` · seed 42 · max_epochs 20 · frozen phase-C family config (`atomjepa2d_sweep_config.yaml`) · grid driver `scripts/ckpt_axis_proxy.sh` (wraps `run_finetune_sweep.py`, sweep_tag `ckpt_axis_<step>`).

Purpose: pick the encoder checkpoint to freeze for the full 58-benchmark sweep. Suspected overfitting: pretraining loss bottomed ~100-200k steps and rose to 0.0054 by 684k.

Metric convention = the phase C smoke table's **val metric** for internal comparison: cls = val AUROC (higher better), reg = val MAE on the seeded 10% train-fold carve, raw units (lower better). Test-set main metrics are reported for reference only — the selection is val-based.

Grid coverage: **35/35** cells complete; crashes: **0**.


## Pivot — cls: val AUROC

| proxy | 100k | 200k | 300k | 400k | 500k | 600k | 684k | best |
|---|---|---|---|---|---|---|---|---|
| dili | 0.7922 | 0.8366 | 0.8061 | 0.8006 | 0.7756 | 0.8199 | 0.8172 | 200k |
| bbb-martins | 0.9400 | 0.9142 | 0.9471 | 0.9334 | 0.9345 | 0.9290 | 0.9486 | 684k |
| herg | 0.8073 | 0.7865 | 0.8368 | 0.8507 | 0.8056 | 0.8264 | 0.8316 | 400k |

## Pivot — reg: val MAE (raw units, lower better)

| proxy | 100k | 200k | 300k | 400k | 500k | 600k | 684k | best |
|---|---|---|---|---|---|---|---|---|
| lipophilicity-astrazeneca | 0.4589 | 0.4813 | 0.4893 | 0.4872 | 0.4803 | 0.4743 | 0.4686 | 100k |
| adme-fang-solu-1 | 0.4053 | 0.4039 | 0.3943 | 0.3989 | 0.3882 | 0.3905 | 0.3860 | 684k |

## Test main metrics (reference; NOT the selection basis)

| proxy | main metric | 100k | 200k | 300k | 400k | 500k | 600k | 684k |
|---|---|---|---|---|---|---|---|---|
| dili | roc_auc | 0.9252 | 0.8878 | 0.8835 | 0.8939 | 0.8778 | 0.9174 | 0.9152 |
| bbb-martins | roc_auc | 0.9000 | 0.8873 | 0.8926 | 0.8997 | 0.8978 | 0.8972 | 0.9047 |
| herg | roc_auc | 0.7842 | 0.8152 | 0.8081 | 0.8128 | 0.7971 | 0.8025 | 0.8146 |
| lipophilicity-astrazeneca | mean_absolute_error | 0.4859 | 0.5175 | 0.4932 | 0.5103 | 0.4990 | 0.4953 | 0.5035 |
| adme-fang-solu-1 | pearsonr | 0.6211 | 0.6265 | 0.6458 | 0.6423 | 0.6549 | 0.6672 | 0.6726 |

## Per-proxy verdict

| proxy | metric | best ckpt | best val | Spearman ρ vs step | trend | top-3 |
|---|---|---|---|---|---|---|
| dili | val_auroc | 200k | 0.8366 | +0.14 | no clear trend | 200k, 600k, 684k |
| bbb-martins | val_auroc | 684k | 0.9486 | +0.21 | no clear trend | 684k, 300k, 100k |
| herg | val_auroc | 400k | 0.8507 | +0.29 | no clear trend | 400k, 300k, 684k |
| lipophilicity-astrazeneca | val_mae | 100k | 0.4589 | +0.14 | no clear trend | 100k, 684k, 600k |
| adme-fang-solu-1 | val_mae | 684k | 0.3860 | +0.93 | improves with steps | 684k, 500k, 600k |

## Mean rank of each checkpoint (rank 1 = best, averaged over the 5 proxies)

| checkpoint | mean rank | mean z-quality (higher better) |
|---|---|---|
| 684k | 2.00 | +0.900 |
| 600k | 3.60 | +0.276 |
| 300k | 3.80 | +0.151 |
| 100k | 4.40 | -0.119 |
| 400k | 4.40 | -0.113 |
| 500k | 4.60 | -0.363 |
| 200k | 5.20 | -0.732 |

Best by mean rank: **684k** · full ranking (best→worst): 684k > 600k > 300k > 100k > 400k > 500k > 200k.


## Analysis & verdict

* **Mean rank — early window (100k, 200k): 4.80** vs **late window (600k, 684k): 2.80** (rank 1 = best). Best-checkpoint wins: late 2/5, early 2/5.
* **Monotonic degradation past 100-200k:** 0/5 proxies show Spearman ρ < -0.4 (quality declining with more pretraining). Per-proxy ρ (quality-signed, positive = improves with steps): dili +0.14, bbb-martins +0.21, herg +0.29, lipophilicity-astrazeneca +0.14, adme-fang-solu-1 +0.93.
* **Verdict — corpus-level overfitting past 100-200k:** NOT SUPPORTED. Proxy transfer quality is flat in step within noise: degradation-signature proxies 0/5, and the late window does not lose to the early one (mean rank 2.80 vs 4.80). The training-loss rise to 0.0054 by 684k is **not** reflected in downstream transfer, and the final (684k) encoder ranks best by mean rank and z-quality (+0.900).
* **Recommendation for the full 58-benchmark sweep:** freeze **`encoder_step684000.pt`** (mean rank 2.00, best of the 7). Rationale: the checkpoint axis is flat within noise, so there is no transfer reason to deviate from the completed full-budget checkpoint — it also matches the paper's 1.364M-sample pretraining budget, the protocol the published baselines were run under. Runner-up: 600k (mean rank 3.60) — the fallback if a full-sweep rerun ever flags a 684k-specific anomaly.
* **Caveats:** seed 42 only, 20-epoch fast pass, val-only selection, 5 proxies (n=1 per cell); per-proxy val spread dili 0.061, bbb-martins 0.034, herg 0.064, lipophilicity-astrazeneca 0.030, adme-fang-solu-1 0.019 — single-cell differences at that scale are within seed noise. Use as a checkpoint-selection control, not a leaderboard signal; a 2-3 seed reconfirmation of 100k/300k/684k is the cheap next step if a decision boundary ever matters.

## Crashes

None — all grid cells completed (2 passes incl. one retry).


---
*Generated by `scripts/summarize_ckpt_axis.py` from the per-cell JSONs under `output/finetune/ckpt_axis_<step>/per_seed/` and cross-checked against `output/ledger/runs.jsonl` (35/35 grid cells have a matching ledger row.*
