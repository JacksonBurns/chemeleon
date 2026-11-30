# STATUS — GRIT-JEPA-2D campaign

## P1 (2026-11-30): GRITJEPA integration + 500-step GPU smoke (real corpus)

Branch `dev/gritjepa2d` (never pushed). The Atom-JEPA-2D objective (validated
in `models/atomjepa_2d/`, READ-ONLY reference) is wired onto the P0-verified
GRIT backbone. Commits: "P1: GRITJEPA model + train fork", "P1: GPU smoke
500 steps + ledger + STATUS".

### Files (new/changed, LOC)

| File | LOC | Role |
|---|---|---|
| `gritjepa2d/model.py` | 342 | `GRITJEPA` + `GRITPredictor` (shallow GRIT d_p 384/L3/H8 + graph/atom heads + RPE), schedules/EMA/permute |
| `gritjepa2d/train.py` | 444 | `--arch grit` fork of atomjepa2d train.py (reuses its data/views/metrics + loop machinery by import) |
| `gritjepa2d/config.py` | +19 | JEPA fields: d_p 384, pred_layers 3, pred_heads 8, pred_dropout 0, rpe_emb 128, tau 0.995->1.0, lambda 1/1; `grad_checkpoint` flag |
| `gritjepa2d/grit.py` | +13 | training-only activation checkpointing (cfg-gated, OFF default) + fp16 autocast dtype fix (wV) |
| `gritjepa2d/scatter.py` | +3 | fp16 autocast dtype fix (segment_softmax denom follows exp's fp32 promotion) |
| `tests/test_jepa_model.py` | 253 | 10 JEPA unit tests |
| `gritjepa2d/_probe_vram.py` | 84 | bs256 VRAM probe (ckpt on/off) |
| `scripts/p1_smoke.sh` | 42 | smoke launcher (idle check, mkdir-before-redirect) |

Param counts: online encoder 58,261,690 (= P0), EMA target 58,261,690
(frozen), predictor 7,207,416, **trainable 65,469,106**.

### Integration decisions (spec-exact, plus P3-deferred calls resolved)

- `GRITEncoder.forward(bmg) -> [N,720]` atom rows feed `s_ctx` directly;
  target-atom indices `tgt_a/tgt_b` align (contract-tested). MH attention
  `pool()` replaces `pool_mean` for BOTH the atom-head `g_feat` and the
  predictor's `hbar` (DESIGN D8); `pool_mean` stays for the substructure
  TARGET pooling (mean of EMA atom feats per graph, as in the reference).
- EMA target: `.eval()` + **BN running-stat buffers are EMA'd with the same
  tau** (params + float buffers; `num_batches_tracked` copied). The P0
  STATUS left this to P3; with BN in the backbone, a smooth-snapshot target
  needs the running stats to track (the D-MPNN reference had no BN).
- Predictor GRIT stack runs with a **virtual node** (deviation D10) — an ego
  ctx can be 1 atom with 0 internal edges (recipe A shrinks k to 0), which
  crashes BatchNorm1d on the empty edge stream in train mode; the vn makes
  the stream >= 2 edges/atom and matches the encoder. No RRWP inside the
  predictor (the encoder carries the PE).
- fp16: GradScaler `init_scale=4096` (not the default 65536). GRIT's init
  dual-MSE loss is O(1) (BN'd on both sides, measured first-step ~0.11);
  65536 x O(1) overflows fp16 (max 65504) at the loss node -> inf-skips.
  Measured: 0 inf-skips across 650 total steps at 4096.

### fp16 autocast bug fixed (P0 backbone had never run under autocast)

`segment_softmax` (`scatter.py`) and the attention aggregation (`grit.py`
`wV`): `torch.exp` promotes fp16 -> fp32 under autocast, so the scatter
buffers built from the input dtype (`torch.zeros_like(V_h)`, the denom)
crashed with "index_add_(): self (Half) and source (Float) must have the
same scalar type". Both now follow the source dtype — no-ops in fp32, all
P0 parity suites stay green (gritpar 11 passed / 3 skipped).

### Unit tests (chemeleon env)

`pytest -q tests/` = **27 passed, 2 skipped** in 6.2s (P0 was 17/2; the 10
new JEPA tests: construction + param counts, full-spec instantiate, CPU
fp32 fwd+bwd (grads on online+predictor, target grads None, final-layer
edge-stream mask), target eval/no-grad, EMA moves params (exact
`tau*a+(1-tau)*b`), EMA copies BN buffers, schedules, shuffle-targets
changes loss, state_dict strict round-trip + `refresh_param_cache` rebind,
atom-row/target-index alignment, `--arch grit` CLI + smoke preset).
`gritpar` env: 11 passed, 3 skipped (JEPA module chemprop-skips by design).
`test_no_banned_imports` green — runtime imports stay plain torch/numpy/
chemprop (+ views by importlib file-load, chemprop-free).

### P1 GPU smoke (bs 256, recipe A, fp16, real corpus stream, seed 42)

Quadro RTX 6000 24G; idle pre-flight 685 MiB (no compute apps).
Two segments: run1 steps 1-400 (SIGTERM for the resume test), run2 resumed
from the step-250 `latest.pt` -> steps 251-500.

| Metric | Value |
|---|---|
| steps/s (mean last 200) | **1.511** (windows 1.493/1.523/1.484/1.487/1.527/1.495) |
| peak VRAM | **13.02 GB** (of 24; bs256 fits without checkpointing) |
| loss start (step-100 window mean) | 0.062394 |
| loss end (step-500 window mean) | 0.011604 (L_sub 0.001785, L_atom 0.009818) |
| loss min (per-step, resumed segment) | 0.010407 |
| GradScaler inf-skips | **0** (loss_scale 4096 -> 4096, no over/undershoot) |
| data skips | 0 |
| RankMe online / alpha-ReQ online (end) | **41.68 / 3.357** |
| RankMe target / alpha-ReQ target (end) | 4.875 / 4.085 |
| tau at end | **1.0** (0.995 -> 1.0 linear) |
| resume verified | **y** — resumed at exactly step 250, n_samples=64000=250x256, lr matches the schedule (4.5755e-05 at step 300 in both segments), loss continuous (run1 step-400 window 0.011193; first resumed step 0.011143) |
| ckpt files | encoder_step250.pt, encoder_step500.pt, latest.pt |
| ledger | `output/ledger/runs.jsonl` row `grit_jepa_2d/p1_jepa_smoke` (section=smoke) |

Logs: `output/p1_smoke/console.log` (run1) + `console_resume.log` (run2);
metrics `output/p1_smoke/metrics.jsonl`. CUDACachingAllocator OOM *warnings*
at ~4-5 GB single-alloc requests are recoverable cache-flush retries (the
run completes; 0 skips). Note: the first step after resume logs sps=8.7 —
that window includes no warmup artifact, it is the prefetch queue filling;
steady windows are ~1.5.

### Projection (data-matched budget: 175M samples = 684k steps @ bs 256)

- 684,000 steps / 1.511 sps = **125.7 h ≈ 5.24 days** on this box.
- Mini-budget gate NOT met: 1.511 << 5.5 steps/s (20k steps < 1h). 20k
  steps = 3.67 h. STOPPED at 500 steps per the gate; the mini-budget
  decision is Jackson's at Check-in B.
- **bs 128 fallback (measured, 80-step probe `output/p1_probe_bs128/`):**
  2.42 steps/s, peak 7.29 GB, 0 inf-skips, loss 0.187 -> 0.0185. Same
  175M-sample budget = 1.368M steps @ bs128 = 157.0 h ≈ 6.5 days (worse
  than bs256's 5.24 days: 310 mol/s vs 387 mol/s — bs256 is the efficient
  point; bs128 only matters if VRAM gets tight).
- bs 256 fits (13 GB); bs 512 untested. `--grad-checkpoint` measured 2.86 GB
  peak at bs256 (3-step probe, `output/p1_probe/console.log`: 1.48 sps with
  ckpt ON vs 0.97 OFF — too noisy for a projection; expect <= native sps).

### Gotchas for P3

- GRIT+JEPA is compute-bound: ~1.5 steps/s bs256 = ~380 mol/s. A full
  684k-step arm = ~5.2 days; two arms (A/B recipe, shuffle control) need
  sequencing (single-GPU box).
- The 8-head predictor (not 10) at d_p=384 — documented D-Dev; the graph
  head reads 384-dim hbar, not 1024 (D-MPNN) — fine-tune-phase loaders
  must not assume 1024.
- Encoder ckpt `encoder_step<N>.pt` = bare GRITEncoder state_dict (GRIT key
  names) — the phase-C chemprop-BondMessagePassing loader does NOT apply;
  GRIT fine-tune needs the GRIT encoder class (models/grit_jepa_2d).
- BN-buffer EMA is ON (params + float buffers, nbt copied). If P3 wants the
  target fully static (no BN drift), set buffers to copy-only-on-load.
- `atomjepa2d`'s train.py `save_checkpoints`/`load_state` are reused VERBATIM
  (they read `model.encoder/target_encoder/predictor` attrs — same names).
- Import shim: model.py loads views.py BY FILE PATH (importlib) — the
  atomjepa2d package __init__ drags chemprop; gritpar env lacks it.
- `result_ledger` import must be by absolute path (`_ROOT/result_ledger.py`)
  — sys.path carries atomjepa_2d/ first and a bare import writes rows to
  the REFERENCE's ledger (fixed; hit live in P1).
- Corpus: stream is fine, 0 data skips; 6 workers keep bs256 fed
  (collate ~1.5 s/bs256 on the head subset vs 0.66 s/step GPU).

## P0 (2026-11-30): scaffold + plain-torch GRIT port + parity + contract + GPU smoke

Branch `dev/gritjepa2d` from `dev/atomjepa2d` HEAD ee609a8. Model dir
`models/grit_jepa_2d/`. Commits: scaffold+port, tests, status (see
`git log --oneline`). **Never pushed.**

### Files (LOC)

| File | LOC | Role |
|---|---|---|
| `gritjepa2d/__init__.py` | 24 | exports |
| `gritjepa2d/config.py` | 51 | `GRITConfig` (spec defaults) |
| `gritjepa2d/scatter.py` | 57 | segment_softmax (pyg_softmax 1e-16 port) + segment_sum |
| `gritjepa2d/rrwp.py` | 126 | RRWP (add_full_rrwp semantics, on-the-fly dense, batched) |
| `gritjepa2d/virtnode.py` | 99 | virtual node (exp_edge_fixer convention, rev rebuild) |
| `gritjepa2d/grit.py` | 377 | MH attention + layer + GRITEncoder (line-for-line port) |
| `gritjepa2d/pooling.py` | 44 | MH gated attention pool (supervised2d math) |
| `gritjepa2d/_smoke.py` | 125 | GPU smoke driver (run; log at output/smoke_p0/console.log) |
| `tests/test_grit_parity.py` | 248 | Route-A parity vs live OpenGT classes |
| `tests/test_rrwp_parity.py` | 186 | RRWP parity (numpy oracle + live add_full_rrwp) |
| `tests/test_grit_contract.py` | 191 | encoder contract on 20 real corpus mols |
| `tests/test_pooling.py` | 80 | pooling parity vs supervised2d + NaN safety |
| `tests/test_no_banned_imports.py` | 41 | runtime-import hygiene gate |
| `DESIGN.md` | ~157 | spec, source mapping, deviations D1-D9 |

### Parity gate — ROUTE A (live OpenGT reference)

Env `gritpar`: python 3.11, torch 2.14.0+cu130 (**identical torch to
chemeleon**), torch_geometric 2.8.1, torch_scatter 2.1.2 (CPU source build —
parity is CPU fp32; `CUDA_VISIBLE_DEVICES=` + `--no-build-isolation` needed),
torch_sparse 0.6.18 (same), opt_einsum, yacs. Reference classes imported
from `~/src/OpenGT` (opengt/__init__ bypassed via importlib shim — its
encoder chain drags in ogb).

Max abs diff, fp32, eval mode, BN running stats pre-seeded identical,
identical weights via strict `load_state_dict` (name-matched 1:1):

| Test | max abs diff |
|---|---|
| `test_mha_attn_parity` (N=37, d=40, H=5, 3 graphs) | h **2.384e-07**, e **0.0** |
| `test_grit_layer_parity` (full layer incl. deg scaler, BN1/BN2, FFN) | x **3.576e-07**, edge_attr **0.0** |
| `test_grit_layer_parity_stacked` (3 layers, edge feedback) | x **7.153e-07**, e **9.537e-07** |
| `test_log_deg_parity` (vs pyg.utils.degree branch) | **0.0** (bit-exact) |
| `test_segment_softmax_parity_vs_pyg` (4 shapes) | **0.0** (bit-exact) |
| `test_rrwp_shapes_and_values_numpy_oracle` (chain/cycle/star/disc/1-atom/tree20) | ≤ **1.51e-07** (tree20; batched matmul fp32 assoc), chain/cycle/disc/1-atom = 0.0, star 4.97e-09 |
| `test_rrwp_against_reference_transform` (live `add_full_rrwp`, coo edge lookup) | abs **0.0**, edge **0.0** (bit-exact) |

All under the 1e-5 gate; the non-zeros are fp32 summation-order residuals
between matmul layouts.

### Contract (chemeleon env, 20 real Uni-Mol corpus molecules, RIGR)

- `pytest -q tests/` (chemeleon): **17 passed, 2 skipped** in 5.1s
  (skips = the torch_geometric/torch_sparse parity modules — by design).
- `pytest -q tests/` (gritpar, CPU): **11 passed, 2 skipped** in 2.7s
  (skips = chemprop-dependent modules: contract + pooling).
- Verified invariants: node feats [N,720] finite; graph feat [G,720];
  G>1; single-atom graph (V[1,52], E=[]) no crash; disconnected C.C graph;
  induced_subgraph_batch(ctx) encodes; eval determinism (bit-equal forwards);
  grads finite for all params except structurally-dead final-layer edge
  stream (O_e, BN1_e) — identical in the reference; rev[rev[i]]==i involution
  + (src,dst) swap after virtual-node insertion (also asserted for the vn
  star edges: deg_in == deg_out == n_atoms per graph).
- Full-spec instantiation (d_h 720, L 10, H 10, RRWP 20, vn): CPU forward
  finite. **Param count: 58,261,690.**

### GPU smoke (section="smoke", ledgered; output/smoke_p0/console.log)

Quadro RTX 6000 24G; idle baseline 683-684 MiB (pre-run check passed).
Loss = dummy surrogate (mean squared node activation) — throughput probe
only, NOT the JEPA objective.

- 20 steps fwd+bwd @ bs 64: **5.16 steps/s** (3.88 s), peak
  `torch.cuda.max_memory_allocated` = **5023.1 MiB**.
- loss trajectory 0.5944 → 0.0438 (min 0.0292) — backbone trains (loss
  decreasing under AdamW 1e-4 on the surrogate).
- bs probes (1 fwd+bwd step): **128 OK (8138 MiB), 192 OK (10228 MiB),
  256 OK (13086 MiB)** — no OOM; max feasible probed = **256** (fits with
  ~11.5 GB headroom on 24 GB).
- sustained 5-step run @ bs 256: **1.74 steps/s** (peak 13087 MiB).
  → data-matched budget (684k steps) at bs256 ≈ 109 h on this box: feasible
  but multi-day (HANDOFF anticipated this).

### Deviations from OpenGT

See DESIGN.md D1–D9 (linear feature encoders, on-the-fly dense RRWP,
molecule-graph PE w/ vn stripped, sparse-only RRWP edge add, dropout
0.1/0.1 = our choice, vn appended per-graph + rev rebuild, tensor API
(no Batch obj), on-the-fly in-degree log_deg, MH attention pool replaces
san_graph head, use_bias=False). All parity-verified above.

### For P3 (JEPA integration)

- `GRITEncoder(bmg) -> [N, d_h]` atom rows only (vn stripped at rows
  0..N-1) — drop-in for the injected BondMessagePassing in
  `atomjepa2d/model.py`; `forward_graph(bmg) -> (node, graph_feat)`;
  `pool(x, batch)` is the attention pool (replaces pool_mean for g_feat).
- EMA target: deepcopy + `.eval()` (dropout off, BN running stats —
  determinism tested). BN running-stat buffers are in the state_dict;
  EMA-copying them is your choice (target BN stats track online by EMA of
  params only, like the D-MPNN path did with plain BN — decide at P3).
- ctx subgraphs from induced_subgraph_batch feed `forward()` directly.
- The last layer's O_e/BN1-e gradients are structurally dead (mask them
  out of any grad-norm asserts; optimizer wd on them is harmless).
- d_h 720 ≠ D-MPNN 2048: `Predictor.in_proj` d_h must be set from cfg
  (JEPA2D ctor hard-codes D_H=2048 — parameterize it).
- Corpus featurization (CPU) is included in the smoke steps/s: ~0.19 s/mol
  batch overhead per step at bs64 — dataloader workers recommended (the
  atomjepa2d data.py pipeline is backbone-agnostic and reusable as-is).
- bs 256 fits; bs 512 untested. LR/wd for GRIT pretraining = P3's call
  (GRIT reference uses AdamW lr 1e-3 wd 1e-5; atomjepa2d used wd 0.04).

### Environment incident (fixed)

`~/miniforge3/envs` symlink target (NVMe /media/jackson/pciedisk) was
unmounted at session start (headless boot — known pitfall, skill
`conda-envs-on-nvme`); remounted with `udisksctl mount -b /dev/nvme0n1p1`.
The corpus file and all conda envs live on that drive.
