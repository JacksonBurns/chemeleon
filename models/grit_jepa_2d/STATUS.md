# STATUS — GRIT-JEPA-2D campaign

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
