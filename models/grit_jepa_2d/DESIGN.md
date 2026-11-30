# GRIT-JEPA-2D — P0 Design (backbone port)

Model dir: `~/chemeleon-working/models/grit_jepa_2d/` · branch `dev/gritjepa2d`.
Backbone: plain-torch port of OpenGT's GRIT transformer (Li et al.,
"Graph Inductive Biased Transformers...", arXiv 2301.12943; reference repo
`~/src/OpenGT` @ b6201de) configured per the approved Monroe spec
(Jackson 2026-11-30). P0 = backbone + parity gates + contract. The
Atom-JEPA-2D objective attached in **P1** (GRITJEPA — see "Predictor
(P1, built)" and STATUS.md P1).

## Approved architecture (spec → implementation)

| Spec item | Value | Where |
|---|---|---|
| d_h (node & edge hidden) | 720 | `GRITConfig.d_h` |
| Layers | 10 × GritTransformerLayer | `grit.py:GRITEncoder.layers` |
| Heads | 10 (d_head = 72) | `grit.py` attention |
| FFN | 720→1440→720 (relu + dropout) | `GritTransformerLayer.FFN_h_layer1/2`, `ffn_mult=2` |
| Normalisation layout | pre-activation residual + BatchNorm (batch_norm=True, layer_norm=False, eps 1e-5, momentum 0.1) | `grit.py:GritTransformerLayer` (143-272) |
| Attention | sparse edge-restricted O(|E|), full_attn=False, clamp ±5, edge_enhance=True, O_e=True, norm_e=True, attn act relu, use_bias=False | `MultiHeadAttentionLayerGrit` (50-140) |
| deg_scaler | True (learnable node-degree scaling, `deg_coef` xavier, shape [1, d_h, 2]) | `grit.py:187-191, 225-228` |
| RRWP | enabled, R (ksteps) = 20 | `rrwp.py` + `GRITEncoder.encode` |
| Virtual node | 1 per molecule, bidirectional, learnable node/edge embeddings | `virtnode.py` |
| Pooling | MH attention pooling, 10 heads, gate_dropout 0.05 | `pooling.py` |
| Node encoder | Linear(52→720) on V | `GRITEncoder.node_enc` |
| Edge encoder | Linear(2→720) on E | `GRITEncoder.edge_enc` |
| dropout / attn_dropout | 0.1 / 0.1 (see Deviations) | `GRITConfig` |

Param count (full spec): **58,261,690** (57.66M layers + 69k encoders +
2.2k vn + 526k pooler).

## Source mapping (OpenGT file:lines → our file:lines)

| OpenGT (b6201de) | GritJEPA-2D |
|---|---|
| `opengt/layer/grit_layer.py:17-39` (pyg_softmax) | `scatter.py:segment_softmax` (1e-16 eps preserved) |
| `opengt/layer/grit_layer.py:43-141` (MultiHeadAttentionLayerGritSparse) | `grit.py:MultiHeadAttentionLayerGrit:50-140` |
| `opengt/layer/grit_layer.py:144-349` (GritTransformerLayer) | `grit.py:GritTransformerLayer:143-272` |
| `opengt/layer/grit_layer.py:352-367` (get_log_deg, on-the-fly branch) | `grit.py:get_log_deg:36-48` |
| `opengt/network/grit_model.py:33-92` (FeatureEncoder + rrwp encoders + layer stack wiring) | `grit.py:GRITEncoder:275-377` |
| `opengt/encoder/feature_encoder.py:8-49` + Atom/Bond embedding encoders | `grit.py` node_enc/edge_enc Linear (deviation D1) |
| `opengt/encoder/rrwp_encoder.py:61-99` (RRWPLinearNodeEncoder, fc bias=False, xavier_uniform, adds to x) | `grit.py:GRITEncoder.rrwp_node` + `encode()` add |
| `opengt/encoder/rrwp_encoder.py:102-193` (RRWPLinearEdgeEncoder, sparse path, pad_to_full_graph=False) | `grit.py:GRITEncoder.rrwp_edge` (deviation D3) |
| `opengt/transform/rrwp.py:37-102` (add_full_rrwp) | `rrwp.py:rrwp_dense/compute_rrwp_batch` (deviation D2: on-the-fly) |
| `opengt/encoder/exp_edge_fixer.py:71-89` (virtual nodes num_virt_node=1) | `virtnode.py:VirtualNodeEncoder` |
| `models/atomjepa_2d/atomjepa2d/supervised2d.py:55-144` (segment_softmax + AttentionPooling, MONROE) | `scatter.py:segment_softmax`, `pooling.py:AttentionPooling` (verbatim reuse) |
| `configs/GRIT/ogbg-molpcba-GRIT.yaml` (attn clamp 5, edge_enhance, O_e, norm_e, full_attn false, batch_norm true, layer_norm false, act relu) | `config.py:GRITConfig` defaults |

## Attention math reproduced line-for-line

`score = K[src] + Q[dst]` → `score *= E_w` → signed-sqrt-relu
`sqrt(relu(s)) − sqrt(relu(−s))` → `+= E_b` → `act=relu` → `wE = score.flatten(1)`
→ `einsum('ehd,dhc->ehc', score, Aw)` (identical string to
`oe.contract("ehd, dhc->ehc", ..., backend="torch")`) → `clamp(±5)` →
`pyg_softmax` over `edge_index[1]` → attn dropout →
`msg = V[src] * score` aggregated at dst (`index_add_` into zeros — verified
bit-identical to `torch_scatter.scatter(reduce='add')`) → edge_enhance:
`rowV = segment_sum(e_t*score, dst)`; `einsum('nhd,dhc->nhc', rowV, VeRow)`;
`wV += rowV`. Layer tail: flatten heads, dropout, deg-scaler
`stack([h, h*log_deg],−1) * deg_coef` summed, `O_h` / `O_e`, residual,
BN(h), BN(e), FFN(h) + residual + BN(h). All xavier_normal_ inits copied.

## Encoder contract (P3 drop-in)

```
GRITEncoder.forward(bmg: BatchCuikMolGraph) -> [N, d_h]   # atom rows only
GRITEncoder.forward_graph(bmg) -> (node [N, d_h], graph [G, d_h])
GRITEncoder.pool(x, batch) -> [G, d_h]
```
Same (batch)->node-features contract as the injected chemprop
`BondMessagePassing` of atomjepa2d (model.py:19-25). Virtual nodes are
stripped from the returned atom states (rows 0..N-1) so `s_ctx` rows align
with target-atom indices exactly as the D-MPNN path. Pooling is over ATOM
nodes with `bmg.batch` (the vn is a communication device inside the stack,
not a pool member) — drop-in for `pool_mean(s_ctx, ctx.batch, n_graphs)`.
EMA-target safe: `eval()` ⇒ dropout off, BN uses running stats (verified by
the determinism test).

## Deviations from the OpenGT reference (with rationale)

- **D1 — vocab Embedding → Linear encoders.** OpenGT's Atom/Bond encoders
  sum `nn.Embedding` tables over OGB one-hot feature vocabularies
  (feature_encoder.py:20-40). RIGR features are continuous [N,52]/[E,2],
  so `Linear(52→720)` / `Linear(2→720)` is the faithful analogue (spec
  ruling).
- **D2 — RRWP computed on-the-fly, dense per graph.** The reference caches
  `rrwp/rrwp_index/rrwp_val` on the dataset (posenc_stats.py:196-204 +
  rrwp.py). We recompute per batch in `rrwp.py` with identical semantics
  (D⁻¹A propagation, add_identity → pe list `[I, A, ..., A^{K-1}]` = K
  columns, walks k=0..K-1, abs = `pe.diagonal().transpose(0,1)`, rel at
  (src=u,dst=v) = `pe[v,u]` — the right-mul row/col switch documented at
  rrwp.py:84-86). Drug-like N ≤ 100 ⇒ dense [G, Nmax, Nmax, 20] is cheap;
  vectorised across the batch. Parity: 6 graph classes vs the numpy
  transcription of the reference, all diffs 0 (see STATUS.md), and vs the
  live `add_full_rrwp` when torch_sparse is present.
- **D2b — RRWP defined on the molecule graph, not the vn-augmented graph.**
  The virtual node is injected AFTER the RRWP add (`GRITEncoder.encode`
  order: encoders → RRWP add → vn → layers), so atom PE stays molecule-local
  and the vn carries the dedicated learnable embeddings only. The spec's
  "vn gets its own RRWP = 0 row" is realized this way: the vn contributes
  no PE row at all (its features are pure learned embeddings); atoms keep
  the reference PE.
- **D3 — sparse RRWP edge add only.** `pad_to_full_graph=False` (spec;
  full_attn=False ⇒ attention consumes exactly the bond edges + vn edges),
  no `add_self_loops`/`torch_sparse.coalesce` merge (rrwp_encoder.py:158-165):
  chemprop's edge set already contains every bond in both directions, and
  OpenGT's coalesce *adds* rrwp_val onto matching edge rows — for mol graphs
  the rrwp coo covers all pairs, the non-bond pairs are dropped by the
  sparse-attention mask; for our bond edges the values coincide with
  `Linear(rrwp_val[edge])` added to the edge encoding. Verified by the
  edge-parity test (values at directed bond pairs match the reference coo).
- **D4 — dropout/attn_dropout = 0.1/0.1.** OpenGT mol configs use 0.5/0.5
  (supervised finetuning, tiny d=48 models); self-supervised pretraining
  convention (and the atomjepa2d D-MPNN path) uses low dropout. Ours is
  configurable (spec ruling); documented as OUR choice, not the paper's.
- **D5 — node order after virtual-node insertion.** exp_edge_fixer appends
  all vn nodes at the END of the batch (`batch + num_node`,
  exp_edge_fixer.py:77-85); we append per-graph in graph order (graph g's
  vn = N+g) and rebuild `rev_edge_index` with the chemprop invariants
  (involution + (src,dst)-swap, tested). Ordering is a permutation — the
  attention/BN math is row-set-local, so it's equivalent; ours keeps
  graph-contiguous atoms+vn for pooling.
- **D6 — attention consumes tensors, not a PyG Batch.** The reference
  mutates a `Batch` (batch.K_h, batch.E, ...); `grit.py` takes
  `(x, edge_index, edge_attr)` and returns `(h, e)` — identical math, no
  torch_geometric at runtime.
- **D7 — `deg` for log_deg.** Reference uses `data.log_deg` from the RRWP
  transform (= log(raw degree+1), rrwp.py:99); ours computes the on-the-fly
  IN-degree (get_log_deg's no-attr branch, grit_layer.py:360-366) —
  identical on symmetric directed batches (both directions per bond),
  verified bit-exact vs `pyg.utils.degree`.
- **D8 — head.** Spec replaces OpenGT's `san_graph` head (graph_token /
  virtual-node readout, `gnn.head: san_graph`) with MONROE-style MH
  attention pooling (`pooling.py`), reusing supervised2d's exact gated-
  attention math + segment_softmax (clamp_min 1e-30 guard) for P3.
- **D9 — K/V bias use_bias=False** (reference default `attn.get("use_bias",
  False)`); Q/E keep bias per the reference Linear construction.
- **D10 — predictor virtual node (P1).** The JEPA predictor's GRIT stack
  runs with a `VirtualNodeEncoder` at d_p (encoder-consistent; required for
  correctness: single-atom ego contexts have 0 internal edges and
  BatchNorm1d raises on the empty edge stream in train mode). No RRWP in
  the predictor. See "Predictor (P1, built)".
- **D10a — predictor heads 8, not 10** (384/10 = 38.4 non-integer; 384/8 =
  48). Approved spec.
- **D11 — training-only activation checkpointing** (`cfg.grad_checkpoint`,
  default OFF = exact P0 math; BN running-stat double-update caveat
  documented at the call site in `grit.py`).
- No rezero, no GELU, no pre-mp layers, no graphormer path — spec lists
  none; defaults of the mol config reproduced.

## Predictor (P1, built)

The JEPA predictor consumes `s_ctx = encoder(ctx)` node states; GRIT's
`forward(ctx)` returns atom-aligned `[N, d_h]` rows exactly like
BondMessagePassing. P1 replaces `Predictor.mp` (a D-MPNN) with a **shallow
GRIT stack: d_p 384, L 3, H 8** (deviation D10a — the reference's 10 heads
give d_head 38.4 at 384, not an integer; 8 heads give d_head 48, the
closest divisor pattern; approved spec Jackson 2026-11-30). Layers reuse
`GritTransformerLayer` verbatim at d_p (same attention math, parity-gated
at P0 — it is the same class), dropout 0 (matching the reference predictor;
the encoder keeps 0.1). Heads (mirroring `atomjepa2d.model.Predictor`
shapes, parameterised by d_h):

* graph head: predictor MH attention pool `hbar [G, 384]` ->
  `MLP(384, 384, 720)` -> `g_pred [G, 720]`.
* atom head: `concat[g_feat (720, the ONLINE encoder's MH-attention pool of
  s_ctx — replaces pool_mean per DESIGN D8), rpe_emb (4 x 128)]` ->
  `MLP(1232, 720, 720)`.

Edge stream: `edge_enc Linear(2 -> 384)` on `ctx.E` (the D-MPNN consumed
d_e=2 raw; GRIT layers need edges at layer width). **Virtual node inside
the predictor** (D10b): an ego context can be a single atom with zero
internal edges (recipe A shrinks k to 0 on tiny/dense graphs) and
BatchNorm1d raises on an empty edge stream in train mode; the vn (same
`VirtualNodeEncoder` as the encoder, at d_p) guarantees 2 edges per atom
and keeps the predictor architecture-consistent with the encoder. The vn
rows are stripped before pooling (pool over atom rows with `ctx.batch`).
**No RRWP inside the predictor** — the positional encoding is the
encoder's job (P0 spec; adding it to the ctx subgraph would also change
the PE semantics mid-network).

Batch ids: pooling takes `bmg.batch` (atom rows); after `encode()` atoms
are rows `0..N-1`, matching `bmg.batch` verbatim.
EMA target: `.eval()` (dropout off, BN on running stats) AND the BN
running-stat buffers (running_mean/running_var) are EMA'd with the same
tau; `num_batches_tracked` is copied (the P0 STATUS left this to P3;
with BatchNorm in the backbone a smooth-snapshot target needs the
buffers to track — the D-MPNN reference had no BN so it had nothing to
mirror).

## fp16 autocast integration (P1)

Under `torch.amp.autocast(fp16)`, `torch.exp` (inside `segment_softmax`)
promotes fp16 -> fp32, so scatter buffers allocated from the *input*
dtype crashed with "index_add_(): self (Half) and source (Float) must
have the same scalar type". Fixed in `scatter.py` (softmax denominator
follows `out.dtype`) and `grit.py` (`wV = msg.new_zeros(...)`). Both are
dtype no-ops in fp32 — all P0 parity tests stay green. GradScaler runs
with `init_scale=4096`: GRIT's init dual-MSE loss is O(1) (BatchNorm on
both sides), where the default 65536 overflows fp16 (max 65504) at the
scaled loss node; measured 0 inf-skips at 4096.

## Data contract (chemprop BatchCuikMolGraph)

V [N,52] float (RIGR), E [E,2] float, edge_index (2,E) both directions per
bond, rev_edge_index involution, batch [N] graph ids, atoms contiguous per
graph, N ≤ 100. Induced-subgraph contexts (`subgraph.induced_subgraph_batch`)
re-index atoms + edges and are consumed directly (tested). Single-atom
(E=0) and disconnected graphs are supported by the vn augmentation (tested).
