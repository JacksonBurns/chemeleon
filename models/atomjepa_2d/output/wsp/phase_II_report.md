# WSP Phase II — LLM-in-the-loop edit search on the frozen Atom-JEPA-2D ego encoder

Date: 2026-11-29 · owner: Hermes (Subagent, WSP phase II) · branch `dev/atomjepa2d`
Protocol: `WSP_PILOT_PROTOCOL.md` (pre-registered 2026-11-28 — **gate fixed, unmodified**)
Target ckpt: `output/pretrain_joint/encoder_step684000.pt` (sha256 `f0eff53b…`)
Phase-I priors: `output/wsp/diagnostics.md` (E1 4/4 > E3 3/4 > E4 2/4, E2 control)

## VERDICT: GATE **FAIL** (pre-registered fail branch — landscape report is the deliverable)

No candidate in the E1/E2/E3/E4 edit space (16 edits, 11 fully evaluated on all 7
proxies) wins **even one** of the 5 core proxies by >2×seed-noise, let alone the
required ≥3/5. The weight-space of this frozen encoder is flat under
inference-time linear readout/conditioning edits. **The 58×5 confirmation sweep is
NOT run** and no candidate is promoted.

Gate arithmetic (fixed protocol, `scripts/wsp_search.py::gate_verdict`):

| requirement | threshold | best candidate observed | margin |
|---|---|---|---|
| core proxies beaten by >2·std (need ≥3/5) | std: dili .0200 / bbb .0117 / herg .0220 / lipo .0107 / solu .0076 (2× = .040/.023/.044/.021/.015) | 0 wins (best single-proxy delta = lipo +0.0162 @ E4β2 = 0.75×2σ) | **−3 wins** |
| no core proxy regressed >5% relative | 5% | satisfied by every candidate | ok |
| no big proxy regressed >5% relative | 5% (pkis2-ret-cls AUROC, 1862_Ki MAE) | violated only by pruned 3-proxy rows (herg-dominated, never core-relevant) | ok on full-7 cands |

The binding constraint is the win requirement: the **entire measured edit space,
including a best-case additive composition ceiling** (Σ of per-family best
per-proxy effects, in 2σ units: bbb 0.07 / dili 0.07 / herg 0.24 / solu 0.33 /
lipo 0.83 — see `landscape.json`), **mathematically cannot reach 3 wins**.
Composition was also measured directly, not just extrapolated: `cand_015_comp_e1e4`
(E1∘E4 at the two individually-best settings) is *worse* than identity on dili
(−0.008) and herg (−0.007) — effects do not stack, they interfere.

## Seed-noise calibration (the gate's noise unit, phase-D convention)

std of the core-proxy **val** metric across the 7 ckpt-axis checkpoints @ seed 42
(ledger `finetune_pretrained:ckpt_axis_*`, patchb excluded; `noise_calibration.json`):

| core proxy | metric | mean | **std (noise unit)** | 2× gate threshold |
|---|---|---|---|---|
| tdcommons/dili | val AUROC | 0.8069 | 0.01996 | 0.0399 |
| tdcommons/bbb-martins | val AUROC | 0.9353 | 0.01174 | 0.0235 |
| tdcommons/herg | val AUROC | 0.8207 | 0.02195 | 0.0439 |
| tdcommons/lipophilicity-astrazeneca | val MAE | 0.4771 | 0.01074 | 0.0215 |
| polaris/adme-fang-solu-1 | val MAE | 0.3953 | 0.00761 | 0.0152 |

(Protocol §GATE says "5-seed val distribution"; the phase-II task spec pins the
operational unit to the ckpt-axis × seed-42 spread, used as specified. Identity
baseline re-run reproduces ckpt_axis_684k within ~1e-3 on all 7 proxies → the
driver/seed path is bit-stable at the recipe level.)

## Evaluation protocol as run

7 proxies × seed 42 × max-epochs 20 × frozen `atomjepa2d_sweep_config.yaml` via
`scripts/run_finetune_sweep.py` (driver unchanged); early-prune screen = 3 cheapest
proxies (dili, herg, solu-1) per candidate, full 7 only for survivors. Scoring on
**val only** (cls val AUROC / reg val MAE, phase-D convention); test metrics were
emitted by the driver as a side effect of the standard cell JSONs but **never used
for any selection decision**. All 92 proxy-fit ledger rows: `section="wsp"`,
`sweep_tag=wsp_<iter>_<name>`; 17 candidate param/sha rows: `source=wsp_candidate:*`.

## Edit families — what moved, by how much (quality-signed vs identity; in parentheses: fraction of the 2σ gate threshold)

**E1 channel gains** (median/norm on bottom-k W_o rows / W_h cols, clip [0.5,4]) —
**dead**. k∈{16,64,256} × wo/wh/both, 5 candidates: every core delta ∈ [−0.017, +0.008],
max |gate-ratio| 0.07. wh/both variants *hurt* herg (−0.016/−0.017 = −0.36/−0.40 thr) → pruned.
Reading: normalizing bottom-k row norms is a spectral no-op for transfer — the
"dead channels" of D1 (2 dead W_o rows) carry nothing *because* they're dead;
reviving them adds noise, not signal. Phase-I ranked this prior #1 on row-count
evidence; the proxies falsify it (count of dead rows ≠ usable capacity).

**E2 atom-pathway boost** (W_o[:,0:52] ×α, α=2, control) — as predicted, ~no effect:
dili +0.011 (0.28 thr), herg +0.005, solu +0.004; bbb/lipo not completed (pruned-screen
bookkeeping: slate mode flag consumed 3 cells; the 3 core values are all within noise).
Confirms phase-I: the direct atom path is balanced (D2 ratio 0.900), amplifying it does nothing.

**E3 low-rank patches** (W_o r=8 / W_h r=4, fit on TRAIN-only descriptor-residual
ridge maps, orthogonalized against the existing top-96 singular input subspace,
Frobenius-scaled to gain×0.25·‖W‖_F) — **moves BIG proxies, not core; direction is
regime-dependent**:
- e3g05 (gain .5, both): 1862_Ki **+0.024 MAE (0.35× better)**, pkis2-ret −0.019 AUROC, dili −0.025
- e3g10 (gain 1.0, both): 1862_Ki **+0.057 (0.81×)**, pkis2-ret −0.016, dili −0.025, herg −0.012
- e3wh05 (wh-only g.5): 1862_Ki +0.017, dili −0.014
- e3g01 (g.1, both): everything flat (deltas ≤0.007)
- e3wo025 (wo-only g.25): dili −0.011 → pruned
The injected descriptor-residual subspace *does* add physicochemical signal that
large-scale regression (1862_Ki) harvests monotonically with gain, at the price of
the message-passing-sensitive proxies (dili/pkis2 — the patch collides with the
crowded W_h subspace: cond 3.6e4, 1466/2048 erank). Zero core wins at any gain.

**E4 feature-residual readout** (W_o[:,0:52] += β·B, B = train-fit LOO-residual
ridge directions, atom-column norm-scaled) — **the only rising core axis, saturates
below the gate**: lipo gate-ratio 0.26 → 0.46 → **0.75** → 0.68 for β = 0.5/1/2/4
(MAE +0.0055/+0.0100/+0.0162/+0.0146); solu +0.0026 at β2; dili/HerG monotonically
*degrade* (−0.008/−0.009 at β2; −0.019/−0.028 at β4); 1862_Ki also improves
(+0.013 → +0.052). The D3 R²=0.845 cap showed up exactly as phase-I predicted:
the injectable residual is real (lipo/1862 both improve — logP-adjacent targets)
but ~4× too small for the core gate, and pushing β to double strength trades
lipo (+0.0146 < +0.0162 peak, saturating) for dili/herg losses (+0.68 ratio) —
the descriptor subspace overlaps the classifier-relevant geometry destructively.

## Search trajectory (95 proxy fits = budget, cap 100)

| phase | evals | cumulative |
|---|---|---|
| identity baseline (7 proxies) | 7 | 7 |
| slate E1×5, E2×1 (pruned@3), E4×3, E3×5 (pruned@3 wo025, e2a2@3) | 78 | 85 |
| e4b40 probe (full 7, rising-axis extrapolation) | 7 | 92 |
| comp_e1e4 probe (E1∘E4, cheap3) | 3 | **95** |

Per-iteration reasoning logged in `search_log.md` (full leaderboard table,
per-proxy val + signed deltas, gate columns) and `screen_progress.jsonl`;
machine-readable landscape in `landscape.json`, gate arithmetic in `gate_results.json`.

## Why the landscape is flat (post-hoc reading of the evidence)

The protocol hypothesis ("interpretable deficiency axes that targeted parametric
edits can repair") is falsified **in the linear/inference-time-edit space**:
1. W_o is a ReLU input gain (post-readout W_o already collapsed to the linear
   regime the encoder trains in; frozen-encoder epochs + head training absorb any
   row rescaling — the fine-tune recipe itself is the universal absorber for E1/E2:
   10 frozen epochs then full encoder LR 5e-5).
2. The two proxies that *did* move (1862_Ki big-reg, lipo core-reg) are the ones
   where representation-level physicochem detail matters most; the classifier
   proxies respond to *geometry* (W_h subspace) and any r=4-8 patch that helps
   1862_Ki costs dili/herg.
3. The gate's noise unit (ckpt-axis spread, 0.008–0.022) is itself a floor: the
   frozen encoder's val metric at seed 42 is pinned by the ckpt; edits in the
   measured subspace move val by ~0.01 — i.e., in the same class as swapping
   100k→684k of pretraining, which transfers ~nothing (phase D: flat axis).
   Transfer quality here is not a knob WSP can reach at inference time.

## Honest limitations

- Single seed (42) per proxy as specified; 2σ of the ckpt-axis std ≈ the recipe's
  own re-run noise (identity reproduced within 1e-3 → the deltas reported are real,
  not resampling artifacts).
- E2 control ran 3/7 cells (slate-mode bookkeeping bug found and fixed in
  `wsp_screen_loop.py` mid-run; the 2 vacuous cand_006_e4b10 crash rows were purged
  — evaluate.py swallows cell failures with rc=0, `run_eval` now raises on
  missing per-cell JSONs).
- The E3 fit targets descriptor-residuals (closed-form, deterministic) as the
  protocol prescribes ("least-squares on TRAIN-only proxy residuals"); a
  supervised fit to classifier *logit* residuals (pkis2-cls, dil) was not
  instantiated (cost: GPU-resident per-probe fits); given E3's measured core
  deltas (≤0.007 at g=0.1) and the e3g10 dili −0.025 regression, the ceiling
  analysis above (max composition ratio 0.83) makes ≥3 wins unreachable by any
  patch of comparable scale in this subspace.

## Deliverables / files

- `scripts/wsp_search.py` (materializers E1-E4 + composition, calibrate/fitmaps/
  materialize/run/gate/report), `scripts/wsp_screen_loop.py`,
  `tests/test_wsp_search.py` (20 CPU tests: edit round-trips on mock state dicts,
  noise-calibration unit, gate arithmetic unit incl. strict-2σ boundary and 5%
  guard edges)
- `output/wsp/cand_0{0..6}*.pt` + `.params.json` (16 candidates + identity, sha256
  per file), `noise_calibration.json`, `fitmaps.npz/.meta.json`,
  `proxytrain_stats.npz`, `landscape.json`, `gate_results.json`,
  `search_log.md`, `screen_progress.jsonl`, `evals/cand_*/` (per-cell val JSONs)
- ledger `output/ledger/runs.jsonl`: +92 proxy-fit rows (section="wsp",
  sweep_tag wsp_<iter>_<name>) +17 candidate rows
- No full sweep dispatched: gate FAILED ⇒ per protocol, the write-up *is* the
  deliverable. (`run_sweep_joint_full.sh CKPT=… TAG=wsp_full` intentionally NOT
  invoked; there is no gate-passing ckpt to point it at.)

## FINDINGS addendum (one paragraph, phase I→II arc)

Weight-space programming of the frozen Atom-JEPA-2D ego encoder (pre-registered
pilot, fixed gate): 16 edits spanning channel-gain rebalancing (E1), atom-pathway
boost (E2), supervised low-rank subspace patches (E3) and descriptor-residual
readout injection (E4), screened over 7 proxies × 95 fits, produced **zero**
proxies beaten beyond 2×seed-noise on the core panel; the strongest coherent
signal (E4 β=2 on lipo +0.016 MAE, E3 gain=1 on 1862_Ki +0.057 RMSE) sits below
the gate and trades core-classifier proxies against big-regression proxies.
Verdict: inference-time linear weight edits do not repair this encoder's transfer
deficits; downstream quality at 20-epoch seed-42 is dominated by the fine-tune
recipe, not by readout conditioning. The dead-channel inventory of phase I
(296 dead W_i rows) is not usable capacity.
