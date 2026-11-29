# WSP phase I — diagnostics D1–D4 (ego-684k encoder)

Date: 2026-11-28 · protocol `WSP_PILOT_PROTOCOL.md` (pre-registered) · CPU-only · ckpt `output/pretrain_joint/encoder_step684000.pt` (strict-load identity verified). NO proxy evaluations (phase II).

## D1 — per-channel gain / rank / conditioning

| tensor | shape | eff. rank | cond. number | row-norm med | col-norm med | dead rows (<½med) | dead cols (<½med) |
|---|---|---|---|---|---|---|---|
| W_i | 2048×54 | 19.9 | 3224.1 | 0.5200 | 0.2806 | 296 | 25 |
| W_h | 2048×2048 | 1466.2 | 35555.9 | 1.6635 | 1.6278 | 4 | 0 |
| W_o | 2048×2100 | 1440.0 | 2261.8 | 1.6933 | 1.6341 | 2 | 33 |

W_h dead cols below 10% of median: 0; W_i cond 3224.1.

## D2 — atom-feature pathway in W_o

Layout: `W_o = Linear(d_v+d_h, d_h)` consumes `cat(x_v, m_v)` → the **direct atom-feature columns are 0:52** (protocol's 'cols 2048..2099' label is inside the hidden block; both reported).

- atom vs hidden (correct slicing): mean|W_o[:,0:52]| = 0.0257 vs mean|W_o[:,52:2100]| = 0.0285 → global ratio **0.900**
- per-row ratio (atom/hidden): mean 0.919, median 0.787, p10 0.432, p90 1.542, min 0.213, max 5.668
- rows with per-row ratio < 0.1: 0/2048
- task-literal slices (cols 2048:2100 vs 0:2048): global ratio 1.020, per-row median 1.015

## D3 — linear decodability probes (frozen encoder, 20k corpus mols)

Reservoir sample seed 20261128; kept 20000 molecules (featurizer skips 0); pooled mean over graph nodes -> 20000×2048 fp32; 16k/4k split, train standardization, RidgeCV alpha grid 1e-2..1e4; TEST R^2:

| descriptor | test R^2 | chosen alpha |
|---|---|---|
| ExactMolWt | 0.8365 | 3.16e+03 |
| TPSA | 0.8323 | 1.78e+03 |
| MolLogP | 0.8408 | 1.78e+03 |
| NumAromaticRings | 0.8325 | 1.78e+03 |
| RingCount | 0.8959 | 1.78e+03 |
| NumHalogenAtoms | 0.8874 | 1e+03 |
| NumHDonors | 0.8491 | 1.78e+03 |
| NumHAcceptors | 0.7891 | 1.78e+03 |

## D4 — per-benchmark linkage (ego arm, sweep_joint_full, 5 seeds)

| benchmark | metric | ego mean ± std | CheMeleon | Chemprop | ego−CheMeleon (signed + = ego better) |
|---|---|---|---|---|---|
| polaris/pkis2-ret-wt-reg-v2 | mean_squared_error | 711.3490 ± 62.6239 | 664.2500 | 1092.7200 | -47.0990 |
| polaris/pkis2-kit-wt-reg-v2 | mean_squared_error | 845.0790 ± 29.5597 | 832.2300 | 1204.4300 | -12.8490 |
| tdcommons/herg | roc_auc | 0.8108 ± 0.0154 | 0.8558 | 0.7052 | -0.0450 |
| tdcommons/pgp-broccatelli | roc_auc | 0.9340 ± 0.0017 | 0.9342 | 0.8794 | -0.0001 |
| tdcommons/ames | roc_auc | 0.8523 ± 0.0019 | 0.8510 | 0.8425 | +0.0013 |
| CHEMBL1862_Ki | overall_test_rmse | 0.7225 ± 0.0105 | 0.7783 | 0.9475 | +0.0558 |

Qualitative linkage to D3: all 8 bulk descriptors are decodable from the pooled frozen representation at R^2 0.79–0.90 (mean 0.845) — the encoder knows size/shape/polarity; the weakest axes are the H-bond-detail counts (NumHAcceptors, NumHDonors). D4: the ego arm's deficits are pkis2-ret/kit-reg (MSE far behind CheMeleon, heavy-tail regression) and herg (−0.045 AUC); it matches pgp, and beats CheMeleon on ames and 1862_Ki. The deficit benchmarks hinge on specific-contact / physicochemical detail at ATOM resolution, not bulk size — and D2 shows the direct atom-feature pathway is NOT suppressed (ratio ≈ 0.9), so the atom-level information loss sits in the message-passing subspace (D1: erank(W_i)≈20/54, W_h cond ≈ 3.6e4) rather than in the readout gain. This falsifies the protocol's E2 'suppressed pathway' hypothesis and points the priors at E1/E3 (channel/subspace repair) with E4 as the descriptor-residual injection. Linkage is correlational; phase II proxies decide.

## PROPOSED EDIT PRIORS (phase II shortlist; ranked by phase-I evidence)

**1. E1 channel gains** (evidence score 4/4)
- parameterization: W_o rows and W_h cols scaled by per-channel vector g, init 1, patch-localized: g[j] = median_norm / norm[j] clipped to [0.5, 4] for the k=64 lowest-norm W_o rows and W_h cols (dead-channel list from D1), identity elsewhere
- evidence: W_i has 296/2048 dead output rows (<½ median norm) and 25/54 dead input cols; erank(W_i)=19.9/54 (bond features live in a low-dim subspace), cond(W_h)=35556; W_o dead rows 2. Per-channel gain rebalancing has concrete, numerous targets.

**2. E3 low-rank patches** (evidence score 3/4)
- parameterization: W_o += U V^T, r<=8 (fit supervised least-squares on TRAIN-only proxy residuals, init zero); W_h += U V^T, r<=4
- evidence: erank(W_h)=1466/2048 (28% unused) and erank(W_o)=1440/2048 (30% unused): hundreds of orthogonal directions carry no signal — supervised low-rank patches have room; target the pkis2-reg/herg residual structure D4 flags.

**3. E4 feature-residual readout** (evidence score 2/4)
- parameterization: W_o += beta * B; B = 52-wide closed-form block mapping the 8 D3 ridge descriptors (residualized: y - ridge-LOO-yhat) into the atom-feature columns of W_o, fit on TRAIN molecules only; beta in {0.5, 1, 2}
- evidence: mean probe R^2=0.845 (range 0.789..0.896): bulk descriptors are already ~linearly decodable, so the INJECTABLE signal is the ~15% residual; R^2>0.9 props: none — moderate, not top, prior.

**4. E2 atom-pathway boost** (evidence score 1/4)
- parameterization: W_o[:, 0:52] *= alpha, alpha in {1.5, 2} (protocol range 0->2), inference-time delta on the archived ckpt
- evidence: atom pathway mean|W_o[:,0:52]| / mean|W_o[:,52:2100]| = 0.900, per-row median 0.787, min ratio row 0.213, rows < 0.1: 0/2048. PROTOCOL HYPOTHESIS FALSIFIED: the direct atom-feature path is NOT suppressed (ratio ~ 1, balanced); alpha>1 amplification is a control candidate, not a repair target. (Task-literal slices 2048:2100 vs 0:2048: ratio 1.020 — same conclusion.)

Composition rule (protocol): each phase-II candidate is one vector of edit params, edits composed (E4 residual readout ⊕ E2 pathway gain ⊕ E1 channel gains), materialized as a delta file + sha256, scored only on the 7 proxies with TRAIN/VAL, gate per protocol.
