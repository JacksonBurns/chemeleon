# Atom-JEPA 2D — design

Hypothesis (Jackson): Atom-JEPA (arXiv 2610.08400) went to 3D too fast; the
JEPA objective is native to 2D bond graphs. Port the objective, swap the
EquiformerV3 backbone for chemprop's D-MPNN, pretrain on the same Uni-Mol
corpus, benchmark on CheMeleon's canonical suites.

## References
- Paper code: `~/src/atom-jepa` (key files: `atom_jepa/data/masking.py`,
  `atom_jepa/models/jepa_equiformer.py`, `pretraining/train.py`,
  `pretraining/metrics.py`, `conf/pretrain.yaml`).
- 2D graph-JEPA reference: `~/src/graph-jepa` (arXiv 2309.16014,
  Graphormer+patch views). **Constraint: no torch_geometric / torch_sparse /
  metis / networkx** — everything reimplemented in plain torch (chemprop
  style: index_add_ / scatter_reduce / dense masks).
- Paper facts used: k-hop ego partition (k∈{1,3,5,10}, hop-dist on bond
  graph, complement guaranteed non-empty — masking.py verbatim), target
  encoder = EMA(θ) sees FULL graph, context encoder sees subgraph,
  symmetric directions, loss = MSE(1/C‖a−b‖²) on l=0 (2D: node features),
  graph_loss_weight=1.0 (substructure, target = mean-pooled target-encoder
  features over the complement) + tgt_atom_loss_weight=1.0 (per-target-atom;
  3D equivariant centroid query → 2D graph-distance RPE),
  predictor = shallow (3 blocks, width 128 vs 256) GNN on the context node
  states, enc→pred linear projection, rankme/α-ReQ collapse metrics every
  4000 steps, EMA τ 0.995→1.0 linear, wd 0.04 const, cosine LR + 15% warmup.
  Uni-Mol pretraining: 19,152,324 SMILES (clean_smi.csv.gz in the official
  tarball), 100k valid (valid.lmdb), 11 conformers/mol (irrelevant 2D), no H.
  Steps: 1.364M @ bs 128 (8×16), lr 2.42e-4 (scaled for bs 16/GPU: their
  data/unimol.yaml sets batch 16 lr 2.42e-4 epochs 10; multi-GPU effective
  batch 128).

## Architecture (2D) — backbone config (Jackson, 2026-11-22)

- **Featurizer: RIGR** (resonance-invariant graph representation):
  `featurizers.CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")`
  in chemprop 2.3.1 — a BATCH featurizer: `feat(list_of_smiles) ->
  BatchCuikMolGraph` (5 fields incl. `batch`; per-mol calls TypeError).
  RIGR dims **d_v=52, d_e=2** (V2/simple = 72/14). Rust cuikmolmaker kernel —
  throughput measured in Subagent A's audit (expected ≫ 2101 mol/s).
  RIGR + d_h 2048 / depth 6 is an architecture UPGRADE over the published
  CheMeleon ckpt (simple featurizer, W_i 2048×86) — state this in the
  FINDINGS comparison.
- **Encoder**: chemprop `BondMessagePassing(d_v=52, d_e=2, d_h=2048,
  depth=6, bias=False)` — d_h 2048, depth 6 per Jackson (CheMeleon capacity).
  Subclassed as PR-shaped module `mpnn_jepa.py` in chemprop source layout;
  pretraining uses the SAME class the fine-tune path instantiates →
  state_dict identity into `models.MPNN`.
- **Aggregation: `MeanAggregation`** over node states [N,2048] → [G,2048]
  (Jackson, 2026-11-22, explicit). No x_d descriptor block.
- **Target encoder**: EMA copy (τ 0.995→1.0 linear, as paper).
- **Predictor**: depth 3, d_h 1024 (half encoder, paper ratio 128/256),
  in_proj Linear 2048→1024; graph head pool→MLP(1024,1024,2048); atom head
  MLP([pooled_ctx, hop-RPE] → 2048).
- **Featurizer pipeline**: RIGR batch featurizer runs in DataLoader workers
  over SMILES lists (on-the-fly, no cache). Multi-fragment mols: chemprop's
  featurizer handles disconnected graphs; we FILTER n_atoms ∈ [2,100] and
  keep salts (their ego views split cleanly).

### Original draft notes (superseded by the above)

- **Encoder**: chemprop `BondMessagePassing`-compatible D-MPNN. Implement as a
  chemprop `MessagePassing` subclass in chemprop source layout (envisioned PR):
  `atom_jepa_2d/chemprop_ext/mpnn_jepa.py` mirrors chemprop's
  `BondMessagePassing` (init bond messages from atom pairs + optional
  descriptors, `message()` over directed edge_index, ReLU+dropout,
  `get_message_vectors`, MeanAggregation downstream). Pretraining code uses
  the SAME class the chemprop fine-tune path instantiates, so checkpoint →
  chemprop `MPNN` is a state_dict identity (no adapter shim).
- **Featurizer**: chemprop `MolGraph` (RDKit canonical from SMILES; atom fns
  = default chemprop 150/106 features; bond fns incl. stereo, ring).
- **Target encoder**: EMA copy (τ schedule as paper).
- **Predictor**: 3-layer D-MPNN body at width 128 (half of 256), in_proj
  256→128, graph head = pool(ctx nodes)→MLP(128,128,256), atom head =
  concat(ctx_pool_feat, atom_dist_RPE, target_atom_ctx-neighbor summary)
  →MLP(→256).
- **Atom-level 2D RPE (q_i analogue)**: per target atom: (a) shortest-path
  hop-distance to the context subgraph (BFS dist over bond graph,
  min over ctx nodes), bucketed ≤8 + "unreachable" embedding; (b) hop
  distance to the anchor c, bucketed; (c) count of context neighbors at
  radius 1..2. Concatenated with pooled context feature per graph; the
  per-atom MLP consumes [pooled_ctx, rpe_emb] (mirrors
  invariant_query_features: inner-product construction is an equivariant
  artifact — drop it, feed concatenation).

## View construction (both recipes; proxy shoot-out)

- **Recipe A (atom-JEPA-faithful)**: `masking.py` ported verbatim on the bond
  graph: anchor c ~ Unif, k ~ Unif{1,3,5,10}, ego = {i : hop(c,i) ≤ k}
  capped so complement non-empty; context graph = induced subgraph on ego,
  target = complement atoms of the FULL graph; symmetric swap.
- **Recipe B (graph-jepa)**: n_patches = ceil(N/8) (molecules are ≤ ~100
  atoms); random membership, k=1 expansion via adjacency boolean matmul
  (plain torch, dense N×N masks — fine at drug-like sizes), patch-pooled
  targets + atom targets within patches.

## Losses
L = λ_atom·L_atom + λ_sub·L_sub (both 1.0 default; ablation arms 1/0, 0/1),
MSE per feature. No VICReg (paper ships vicreg weights 0.0; EMA is the
collapse guard — same as us). RankMe + α-ReQ on pooled target-encoder
representations every 4000 steps (metrics.py ported verbatim, incl.
safe_metric wrapper).

## Data pipeline
- Corpus: `/media/jackson/pciedisk/unimol/unimol_19M.smiles` (19,152,324
  lines, canonical-ish; we re-canonicalize with RDKit and dedupe → the
  unique-SMILES file, expected ~18.9M unique: Uni-Mol's clean step already
  deduped; audit will report exact count).
- Featurization to on-disk cache (Subagent A): stream SMILES → chemprop
  MolGraph → compact per-molecule numpy arrays in a single memmap-backed
  store: atom_f64 [N,150], bond_f64 [B,151], edge_index [B,2], n_atoms,
  n_bonds + concatenated index table. Validity filter: RDKit-parseable,
  2 ≤ n_atoms ≤ 100, single fragment (keeps chemprop message passing sane),
  elements within chemprop atom feature vocabulary. Target ~18M rows,
  ~300–500 GB? NO — measure: chemprop features are float32; ~40 atoms ×
  (150+4×151+2×4) × 4B ≈ 30 KB/mol → ~540 TB? no: 18M × 30 KB = 540 GB.
  Too big for pciedisk headroom (506 GB free). Decision: **cache float16 +
  int8 quantized edge_index** → ~15 KB/mol → ~270 GB, still heavy.
  **Final decision: featurize on the fly** (RDKit + chemprop MolGraph
  ~1–3 ms/mol; 12 cores ≈ 4–10k mol/s > needed 128 mols/step × ~8 steps/s
  target). No cache. Subagent A builds the validated SMILES corpus +
  split manifest (train/valid 100k per valid.lmdb smi set) only.
  (If profiling shows featurization is the bottleneck at 24 GB GPU,
  revisit the quantized cache with a smaller element/feature set.)
- Batch size: pack more per GPU than paper's 16/GPU: D-MPNN is small;
  bs 256, lr 4.84e-4 (linear scale from 2.42e-4 @ 128, keep the
  1.364M-step sample budget = 8.9 epochs over 19M; runtime estimate
  below).

## Step budget & time
- Their budget: 1.364M steps × 128 = 175M samples ≈ 9 epochs of 19M.
- D-MPNN fwd+bwd on 256-molecule batch (≈10k atoms): estimate ~40–80 ms/step
  on RTX 6000 → 1.364M steps ≈ 15–30 h. Patient: acceptable. Subagent B
  must measure steps/s in the smoke test and set final epochs to land in
  12–36 h for the joint arm.
- Checkpoint every 500k steps (1M/4M/9M/13M/19M-sample-step grid →
  data-scale curve free).

## Fine-tune / eval integration (chemprop PR shape)
- `mpnn_jepa.py` = chemprop `MessagePassing` subclass (PR module:
  `chemprop/nn/MPNN_jepa...` naming follows their style at PR time).
- Checkpoint saved as chemprop-style Lightning state (MPNN with this MP
  loaded), so `chemprop predict/train` can consume it after a tiny
  registration patch (env/model registry).
- Driver `evaluate.py`: canonical 28 polaris + 30 MoleculeACE lists
  (rf_fingerprint:40-98), seeds 42/117/709/1701/9001, per-benchmark
  single-task fine-tune with paper H.1.4 knobs mapped to chemprop
  (Huber loss, per-task standardization, AdamW enc lr 5e-5 head ×10,
  cosine+warmup, dropout .1, 50 epochs cap, early stop on val) + the
  framework's frozen config yaml.

## Arms
1. joint objective (ego recipe winner) — full sweep
2. shuffled-label pretrain — full sweep (rigor control)
3. atom-only / substructure-only — proxies only
(no scratch control — chemprop baselines already ledgered; no 3D reference arm)

## Controls & gates
- Proxy dev set: dili, bbb-martins, herg (cls); lipophilicity-astrazeneca,
  adme-fang-solu-1 (reg); MACE CHEMBL1862_Ki, CHEMBL4005_Ki, CHEMBL234_Ki.
- Config-freeze per family into `atomjepa2d_sweep_config.yaml` with provenance.
- Mini-pretrain (100k mols, ~50k steps) for dev iteration; full runs only
  after proxy validation at ≥2 seeds.
- verify_sweep PASS before reporting; every fit appends to result_ledger.
- Audit gates: (i) canonical-SMILES corpus round-trip audit (cache → MolFromSmiles
  → MolToSmiles equality on 1k sample), (ii) hop-mask parity test vs networkx
  BFS in pytest (reference impl allowed in TESTS only, not runtime), (iii)
  steps/s + VRAM report before launch.

## Env (decided 2026-11-22, measured)
- **`chemeleon` conda env for everything** (matches benchmark framework):
  chemprop 2.3.1 (new API: `SimpleMoleculeMolGraphFeaturizer` →
  `MolGraph(.V,.E,.edge_index,.index,.rev_edge_index,.n_atoms via V.shape)`,
  `BatchMolGraph`, `nn.BondMessagePassing(d_v=72,d_e=14,d_h,depth,bias=False,
  undirected,activation)`, `nn.MeanAggregation`, `models.MPNN`),
  torch 2.14.0+cu130, rdkit 2026.03.6, polaris, sklearn.
- Measured: featurization **2101 mol/s single-core** (12 cores → on-the-fly
  featurization in DataLoader workers is ample; NO graph cache needed),
  Uni-Mol avg 27.0 atoms / 58.6 directed edges, max 324 (filter ≤ 100).
- `atomjepa` env (py3.12, torch 2.15, lmdb) kept for reading valid.lmdb only.
- lmdb installed in atomjepa env via pip.

## Paper-text reference
`reference/atom-jepa-2610.08400-fulltext.txt` — full text incl. appendices
(the 25 MB PDF is over Telegram's 20 MB cap; HTML extraction is complete).
Key tables: G.1 (pretrain hp), H.1.4 (ADMET finetune hp), 4.2 (ablations).
