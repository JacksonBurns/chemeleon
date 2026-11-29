# Weight-Space Programming (WSP) pilot — PRE-REGISTERED protocol

Registered 2026-11-28, BEFORE any edit was proposed (commit follows). Greenlight: Jackson.
Target: encoder checkpoint `output/pretrain_joint/encoder_step684000.pt` (the archived
ego arm flagship, sha256 f0eff53b...). WSP edits are inference-time weight edits on the
FROZEN pretrained encoder — no retraining, no fine-tune-loop access.

## Hypothesis
The 8.6M-param D-MPNN encoder (W_i 2048x54, W_h 2048x2048, W_o 2048x2100, bias) has
interpretable deficiency axes (channel gains, a suppressed atom-feature pathway in W_o's
cols 2048..2099, low-rank dead directions) that targeted parametric edits can repair,
improving downstream transfer on the benchmark families where the frozen model underperforms.

## Diagnostic battery (phase I, CPU)
D1 per-channel gain stats: row/col norms, effective rank, condition number per tensor.
D2 atom-feature pathway: per-column |W_o| in the 52 feature columns vs hidden columns
    (ratio = "direct feature path" strength; near-zero => candidate for amplification).
D3 linear decodability probes: ridge probe from pooled node states (frozen encoder on
    20k random corpus molecules) for descriptors: MW, TPSA, logP(XLogP3), num_aromatic,
    num_rings, halogen_count, num_HBD/HBA, formal-charge-abs, heavy-atom-count.
    Report R^2 per property; deficient axes = low-R^2 properties in benchmark-relevant families.
D4 per-benchmark linkage: pkis2-ret/kit-reg, herg, pgp, ames, MACE Ki — probe correlations
    of proxy val errors (ego arm, 5 seeds, from sweep JSONs) with D3 decodability.

## Edit space (parameterized, all logged; any edit = delta on the archived ckpt)
E1 channel gains: W_o rows, W_h cols scaled by per-channel vector g (init 1, patch-localized).
E2 atom-pathway boost: scale W_o's 52 feature columns by alpha (0->2 range search).
E3 low-rank patches: W_o += U V^T, rank r<=8 (fit by supervised least-squares on TRAIN-only
    proxy residuals; init zero). W_h same, r<=4.
E4 feature-residual readout: W_o += beta * broadcast(ridge map descriptor->rows) (closed-form
    from D3 probes on TRAIN molecules only).
Edits are composed; each candidate is one vector of edit params.

## Loop (phase II; LLM-in-the-loop over diagnostics, <=100 GPU proxy evals)
Propose -> materialize edited ckpt (delta file + hash) -> fit proxies -> record.
Proxies: dili, bbb, herg, lipo, solu-1 (max-epochs 20, seed 42) + pkis2-ret-wt-cls +
CHEMBL1862_Ki (bigger, catch destructive edits). Frozen family config, standard driver.
ALL eval uses TRAIN/VAL ONLY (official val; polaris 10% carve). Test splits are never
scored during search (protocol law; test = one final sweep only).

## GATE (fixed now, no post-hoc adjustment)
Advance to full 58x5 sweep iff the single best edit set beats ego-684k on >=3/5 core
proxies by >2x seed-noise (std of the 5-seed val distribution per proxy from the
ckpt-axis pass), AND regresses NO proxy by >5% (relative), on BOTH core and big proxies.
Fail => write-up (diagnostics + edit landscape) is the deliverable; FINDINGS addendum.
Budget: <=100 proxy evals (~5 h GPU), one sweep (10 h) iff gate passes.

## Final evaluation (gate pass only)
Full 58x5 frozen sweep, verify_sweep, winloss vs Chemprop/CheMeleon/ego, leaderboard MD
`AtomJEPA_2D_WSP`, hsd/cliffs + subset notebooks, plots, FINDINGS section, archival
copy on Desktop alongside (NOT replacing) the existing archive, with PROVENANCE.

## Ledger + provenance discipline
Every candidate edit: params + sha256(delta) + proxy table -> result_ledger (section="wsp").
Every GPU eval: standard finetune ledger row with sweep_tag wsp_<iter>.
