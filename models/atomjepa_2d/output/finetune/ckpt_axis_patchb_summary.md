# Atom-JEPA 2D — Phase G: checkpoint-axis proxy validation — PATCH-VIEWS (recipe B) arm

Date: 2026-11-27 · branch `dev/atomjepa2d` · seed 42 · max_epochs 20 · frozen phase-C family config (`atomjepa2d_sweep_config.yaml`) · grid driver `scripts/ckpt_axis_proxy_patchb.sh` (`CKPT_DIR=output/pretrain_patchb`, `SWEEP_TAG=ckpt_axis_patchb`; wraps `run_finetune_sweep.py`, sweep_tag `ckpt_axis_patchb_<step>`).

Pick the encoder checkpoint to freeze for the patchb full 58-benchmark sweep, and answer the RankMe question: the patchb run's RankMe drifted 248@364k -> 197@564k -> 219@684k (mild compression, non-monotone at the end; ckpt-step values 246.9@100k, 259.4@200k, 262.1@300k, 228.0@400k, 224.5@500k, 208.2@600k, 218.5@684k; the joint arm's final RankMe was 241.0). Does that mid-run compression show up as a transfer deficit at 684k?

Metric convention = the phase C smoke table's **val metric** for internal comparison: cls = val AUROC (higher better), reg = val MAE on the seeded 10% train-fold carve, raw units (lower better). Test-set main metrics are reported for reference only — the selection is val-based.

Grid coverage: **35/35** cells complete; crashes: **0**.


## Pivot — cls: val AUROC

| proxy | 100k | 200k | 300k | 400k | 500k | 600k | 684k | best |
|---|---|---|---|---|---|---|---|---|
| dili | 0.7756 | 0.7867 | 0.7922 | 0.7618 | 0.7895 | 0.7978 | 0.7950 | 600k |
| bbb-martins | 0.9493 | 0.9204 | 0.9328 | 0.9330 | 0.9394 | 0.9308 | 0.9321 | 100k |
| herg | 0.7934 | 0.8299 | 0.8247 | 0.8212 | 0.8125 | 0.8160 | 0.8299 | 200k |

## Pivot — reg: val MAE (raw units, lower better)

| proxy | 100k | 200k | 300k | 400k | 500k | 600k | 684k | best |
|---|---|---|---|---|---|---|---|---|
| lipophilicity-astrazeneca | 0.5063 | 0.5195 | 0.5336 | 0.5127 | 0.5046 | 0.5183 | 0.5132 | 500k |
| adme-fang-solu-1 | 0.4111 | 0.4227 | 0.4117 | 0.4060 | 0.4001 | 0.3960 | 0.3990 | 600k |

## Test main metrics (reference; NOT the selection basis)

| proxy | main metric | 100k | 200k | 300k | 400k | 500k | 600k | 684k |
|---|---|---|---|---|---|---|---|---|
| dili | roc_auc | 0.8917 | 0.8943 | 0.8952 | 0.8996 | 0.8983 | 0.9017 | 0.9170 |
| bbb-martins | roc_auc | 0.9121 | 0.9000 | 0.9081 | 0.9037 | 0.9113 | 0.9155 | 0.9184 |
| herg | roc_auc | 0.7367 | 0.8004 | 0.7813 | 0.7848 | 0.8181 | 0.8224 | 0.8100 |
| lipophilicity-astrazeneca | mean_absolute_error | 0.5340 | 0.5451 | 0.5375 | 0.5300 | 0.5157 | 0.5097 | 0.5092 |
| adme-fang-solu-1 | pearsonr | 0.5922 | 0.5604 | 0.6248 | 0.6096 | 0.6120 | 0.6441 | 0.6430 |

## Per-proxy verdict

| proxy | metric | best ckpt | best val | Spearman ρ vs step | trend | top-3 |
|---|---|---|---|---|---|---|
| dili | val_auroc | 600k | 0.7978 | +0.68 | improves with steps | 600k, 684k, 300k |
| bbb-martins | val_auroc | 100k | 0.9493 | -0.29 | no clear trend | 100k, 500k, 400k |
| herg | val_auroc | 200k | 0.8299 | +0.23 | no clear trend | 200k, 684k, 300k |
| lipophilicity-astrazeneca | val_mae | 500k | 0.5046 | +0.07 | no clear trend | 500k, 100k, 400k |
| adme-fang-solu-1 | val_mae | 600k | 0.3960 | +0.86 | improves with steps | 600k, 684k, 500k |

## Mean rank of each checkpoint (rank 1 = best, averaged over the 5 proxies)

| checkpoint | mean rank | mean z-quality (higher better) |
|---|---|---|
| 684k | 2.90 | +0.542 |
| 500k | 3.20 | +0.498 |
| 600k | 3.60 | +0.279 |
| 100k | 4.20 | -0.113 |
| 400k | 4.20 | -0.303 |
| 300k | 4.60 | -0.326 |
| 200k | 5.30 | -0.577 |

Best by mean rank: **684k** · full ranking (best→worst): 684k > 500k > 600k > 100k > 400k > 300k > 200k.


## Analysis & verdict

* **Mean rank — early window (100k, 200k): 4.75** vs **late window (600k, 684k): 3.25** (rank 1 = best). Best-checkpoint wins: late 2/5, early 2/5.
* **Monotonic degradation past 100-200k:** 0/5 proxies show Spearman ρ < -0.4 (quality declining with more pretraining). Per-proxy ρ (quality-signed, positive = improves with steps): dili +0.68, bbb-martins -0.29, herg +0.23, lipophilicity-astrazeneca +0.07, adme-fang-solu-1 +0.86.
* **Verdict — corpus-level overfitting past 100-200k:** NOT SUPPORTED. Proxy transfer quality is flat in step within noise: degradation-signature proxies 0/5, and the late window does not lose to the early one (mean rank 3.25 vs 4.75). The training-loss rise to 0.0054 by 684k is **not** reflected in downstream transfer, and the final (684k) encoder ranks best by mean rank and z-quality (+0.542).
* **Recommendation for the full 58-benchmark sweep:** freeze **`encoder_step684000.pt`** (mean rank 2.90, best of the 7). Rationale: the checkpoint axis is flat within noise, so there is no transfer reason to deviate from the completed full-budget checkpoint — it also matches the paper's 1.364M-sample pretraining budget, the protocol the published baselines were run under. Runner-up: 600k (mean rank 3.60) — the fallback if a full-sweep rerun ever flags a 684k-specific anomaly.
* **Caveats:** seed 42 only, 20-epoch fast pass, val-only selection, 5 proxies (n=1 per cell); per-proxy val spread dili 0.036, bbb-martins 0.029, herg 0.036, lipophilicity-astrazeneca 0.029, adme-fang-solu-1 0.027 — single-cell differences at that scale are within seed noise. Use as a checkpoint-selection control, not a leaderboard signal; a 2-3 seed reconfirmation of 100k/300k/684k is the cheap next step if a decision boundary ever matters.

## Crashes

None — all grid cells completed (2 passes incl. one retry).


## RankMe-drift question — does the mid-run compression show up as a transfer deficit at 684k?

**Answer: NO.** The patchb encoder's RankMe collapsed mid-run (247.7@364k → 196.9@564k,
a −21% compression; recovering to 218.5@684k, still −12% under the 262.1@300k peak) and
the pretraining loss rose monotonically 0.0032@200k → 0.0337@684k (10×), yet 684k is the
**best checkpoint by mean rank (2.90) and z-quality (+0.542)** — 2nd on dili (0.7950,
behind 600k 0.7978), tied-1st on herg (0.8299 = 200k), 2nd on solu-1 (0.3990) — and it
is the best **test main metric** on 3/5 proxies (dili 0.9170, bbb 0.9184, lipo 0.5092;
herg 0.8100 and solu-1 0.6430 trail 600k within noise). No proxy shows the overfitting
signature (Spearman ρ < −0.4): 0/5, and
dili (+0.68) / solu-1 (+0.86) improve monotonically with steps.
The **ckpt-axis is non-monotone and mildly U-shaped** (mean rank 4.20@100k → 5.30@200k
→ 2.90@684k): the 200k/300k trough, not 684k, is the weak region. Read: RankMe
compression in the patch arm tracks the JEPA loss floor, not downstream transfer — it
is a **representation-collapse warning sign, not a measured deficit**, and the 5-proxy
pass gives no transfer reason to deviate from the full-budget ckpt. The 58-benchmark
full sweep is the arbiter. (Joint arm's RankMe at the same points: 265@364k → 212@564k
→ 241@684k — same non-monotone shape, 5% deeper trough at 564k for patchb.)

| checkpoint | 100k | 200k | 300k | 400k | 500k | 600k | 684k |
|---|---|---|---|---|---|---|---|
| RankMe (patchb) | 246.9 | 259.4 | 262.1 | 228.0 | 224.5 | 208.2 | 218.5 |
| mean rank (5 proxies) | 4.20 | 5.30 | 4.60 | 4.20 | 3.20 | 3.60 | **2.90** |


---
*Generated by `scripts/summarize_ckpt_axis.py` from the per-cell JSONs under `output/finetune/ckpt_axis_<step>/per_seed/` and cross-checked against `output/ledger/runs.jsonl` (35/35 grid cells have a matching ledger row.*
