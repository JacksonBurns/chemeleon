# GraphTM CUDA Capacity Report — illegal-memory-access fix + scale gates

Date: 2026-11-21. Branch `dev/tsetlin` (fix commits: `0020cac`, follow-ups).
Machine: Quadro RTX 6000 (sm_75, 24 GB, 72 SMs), nvcc 12.0, pycuda, CUDA 12.
Companion to `reference/SETUP_REPORT.md` §4.7 (the documented ~1-in-13
intermittent IMA at 2000 clauses x 2000 graphs that capped us at <=1000
clauses = 1-2% of the paper's 10k-80k clause scale).

## 1. Root cause (compute-sanitizer evidence)

**Primary bug — unconditional curand state indexing with an over-wide launch
grid.** Every RNG-touching kernel does

```c
int index = blockIdx.x * blockDim.x + threadIdx.x;
curandState localState = state[index];   // no bounds check
...
state[index] = localState;
```

The state pool is allocated by `pycuda.curandom` as
`block_count (SM count) x generators_per_block (1024)` slots — **72 x 1024 =
73,728** slots x 48 bytes = 3.5 MB on this device. The upstream reference
launch config is `grid=(16*13*4,1,1)`, `block=(128,1,1)` → **106,496 threads**,
i.e. 32,768 threads (31%) index past the end of the allocation on EVERY
kernel launch (prepare, update, update_message, select_clause_node,
select_clause_updates). The out-of-bounds window is in the 3.5 MB region
just past the pool; whether it hits an unmapped page (immediate
`illegal memory access`) depends on allocator layout and what the driver
maps after it — hence *intermittent*, and *clause-count dependent* only
because bigger grids/bigger kernels change allocation adjacency and timing
(2000 clauses x 2000 graphs ≈ 1 in 13).

Sanitizer proof (CUDA 13.5 `compute-sanitizer` via pip, run on the reference
implementation at 2000 clauses, 60 graphs, 1 epoch — the documented crasher):

```
========= Invalid __global__ read of size 4 bytes
=========     at prepare+0x60
=========     by thread (64,0,0) in block (646,0,0)
=========     Access to 0x7331bd1c9c20 is out of bounds
=========     and is 222,176 bytes before the nearest allocation at 0x7331bd200000 of size 512,000 bytes
========= ERROR SUMMARY: 7186 errors
```

thread(646,0,0)·128+64 = 82,752 ≥ 73,728 slots. All 100 printed faults are
`prepare+0x60` (the `curandState localState = state[index];` load); 7,086
more were suppressed. Full log: `output/stress/sanitizer_ref_defaultgrid.log`
(`scripts/dev_repro_ref.py`, `scripts/run_sanitizer_ref.sh`).

Our single-file implementation inherited a *smaller* version of the same
class: its auto grid was `(16 * Device.count(), 1, 1)` — and
`Device.count()` is the per-device **stream multiplicity** (1 on this box),
not the SM count, so the auto grid was (16,1,1) = 2,048 threads (in bounds,
but starved: the clause x node-chunk domain at 2,000 clauses x 5 chunks =
10,000 work items ran with only 2,048 threads, 5x loop trips). Any
user/reference grid wider than 73,728 threads would fault exactly like the
reference. `scripts/dev_stress_2000.py` at 2000 clauses ran 20/20 clean
because of the small grid, and the ~1/13 crash rate of the reference at
this scale (and our observed crashes at <=1000 clauses in early dev, e.g.
the NODE_CHUNKS buffer bug) is consistent with the state-OOB + buffer-size
class below.

**Secondary bugs (fixed in the same pass):**

- `select_clause_node`: per-thread local `int clause_true_node[MAX_NODES]`
  where MAX_NODES is the *train-set* max node count, written once per
  *firing* node of the current graph. A test graph with more nodes (and
  more firing nodes) than MAX_NODES smashes the stack → IMA in
  `predict/_score` — exactly the stack in the SETUP_REPORT crash
  (`tm.py:959 predict → _score → _evaluate:620`). Bounded the write.
- 32-bit address math: `clause*LA_CHUNKS*STATE_BITS` (ta_state offset) and
  `clause*literals` (get_ta_states/get_hyperliterals out offset) exceed
  2^31 at paper scale (80k clauses x 8 chunks x 32 literal products), and
  `graph_index * LA_CHUNKS` (X base) at 800k+ graphs x chunks. Cast to
  `unsigned long long`. (At our stress scales these are latent: 10,000 x
  16 x 8 = 1.28 M elements, safe; the casts future-proof 80k clause runs.)

## 2. Fixes (all in our fragments; generated file rebuilt, md5-reproducible)

`scripts/build_graph_tm_single.py` (kernel-string transforms of the
verbatim reference source; each replacement count-asserted so upstream drift
fails the build):

1. **STATE_GUARD**: `if (index >= NSTATE) return;` before
   `curandState localState = state[index];` in all 7 RNG kernels
   (update, update_message, select_clause_node, select_clause_updates,
   regression_select_updates, prepare, prepare_regression), with
   `#define NSTATE <slots>` in the per-fit parameter block.
2. **select_clause_node bound**: `if (clause_true_node_len < MAX_NODES)`
   around the local-array write.
3. **64-bit offsets**: casts listed above.

`scripts/graph_tm_single_host/tail.py`:

4. **Grid clamp + auto sizing**: `_resolve_grid()` uses
   `MULTIPROCESSOR_COUNT x 1024 / block.x` as the hard cap (never wider
   than the state pool; user grids above it warn + clamp), and the auto
   grid now covers the clause x node-chunk domain (min 16, cap 576 blocks)
   → throughput at 2,000 clauses improved 2,270 → ~2,450 graphs/s.
5. **`self._kernel_parameters`** stored per instance → test proves
   per-model SourceModule JIT with the right `#define CLAUSES` (no
   stale-module reuse across clause counts; each GraphTM() compiles fresh
   modules and old modules die with the instance).

`scripts/graph_tm_single_host/head.py`: `rng.state_slots` attribute.

Tests: `test_capacity_stress.py` — (a) stride loop at clauses>1024
learns, (b) outlier-node predict safety (train max 7 nodes, predict a
60-80-node graph), (c) 500→2000 clause re-JIT sanity in one process,
grid clamp, 10,000-clause regression fit, + CPU source-shape guards.

## 3. Stress gate results (evidence: `output/stress/gate/`, `scripts/stress_gate.sh`)

All runs: `tdcommons/lipophilicity-astrazeneca` full TRAIN (3,360 graphs,
max 132 nodes) via `scripts/dev_stress_2000.py`, rich features, fresh
process per run. VRAM column = nvidia-smi sampled during/around the run
(the gate's `peak()` samples after each process exits, so it shows the
idle context ~1,162 MiB; true in-run peaks are in
`output/stress/vram_probe.jsonl` from `scripts/dev_vram_probe.py`, max
observed **1,353 MiB at 10,000 clauses x 3,360 graphs** on 24 GB).

| Gate | Config | Runs | Crashes | VRAM peak | Throughput |
|---|---|---|---|---|---|
| G1 | 2000 clauses x 3360 graphs x 25 ep, depth 2 cls | 20 | **0** (20/20) | 1,162 MiB | 2,441-2,462 graphs/s |
| G2 | 10000 clauses x 3360 graphs x 25 ep, depth 2 cls | 5 | **0** (5/5) | 1,162 MiB | 1,654-1,667 graphs/s |
| G3 | 4000 clauses x 3360 graphs x 25 ep, depth 2 cls | 5 | **0** (5/5) | 1,162 MiB | 2,453-2,460 graphs/s |
| G4 | 2000 clauses regression rtm (K=16 banks), 25 ep | 5 | **0** (5/5) | 1,162 MiB | 2,363-2,540 graphs/s |
| G5 | 2000 clauses depth 3, 25 ep cls | 5 | **0** (5/5) | 1,162 MiB | 1,670-1,690 graphs/s |
| G6 | memcheck 2000 clauses cls (full 25-ep run) | 1 | **0** | — | `ERROR SUMMARY: 0 errors`, `grep -c Invalid` = 0 (`g6_sanitizer.log`) |
| G7 | memcheck 2000 clauses reg rtm (K=16, full 25-ep run) | 1 | **0** | — | `ERROR SUMMARY: 0 errors` (`g7_sanitizer_reg.log`) |
| G8 | memcheck outlier-node predict repro (train max 7 nodes, test 80) | 1 | **0** | — | `ERROR SUMMARY: 0 errors` (`g8_sanitizer_outlier.log`) |
| G9 | memcheck **10000 clauses** cls (full 25-ep run) | 1 | **0** | — | `ERROR SUMMARY: 0 errors`; 25 epochs 2844 s = 29.5 graphs/s under memcheck (`g9_sanitizer_10000.log`) |

Gate totals: 42 + 2 result lines, **0 nonzero rc** (`grep -c 'rc=[^0]'` = 0);
4 sanitizer passes (G6-G9), 0 memcheck errors each.

Sanitizer note: the system `compute-sanitizer` (CUDA 12.0, Ubuntu
nvidia-cuda-toolkit) fails to inject (`Unable to find injection library
libsanitizer-collection.so` + "target terminated before first instrumented
API call" against driver 595); the CUDA-13.5 `compute-sanitizer` from pip
`nvidia-cuda-sanitizer-api` (in the graph-tm env,
`site-packages/nvidia/cu13/bin/compute-sanitizer`) works and is what produced
the reference-impl fault traces above and the G6/G7 clean passes. Memcheck
serializes launches (~15x slowdown: full run 1180 s vs 34 s).

(Gates fill in as `output/stress/gate/results.txt` completes; this file is
committed with the evidence.)

Pre-fix reference-impl behavior for contrast: 1/7 crash sweep + 1/13
documented at 2000 x 2000 (SETUP_REPORT 4.7).

## 4. Scale capacity + throughput

| clauses | depth | graphs/s (lipo 3360) | VRAM peak (in-run) | status |
|---|---|---|---|---|
| 1,000 | 2 | 1,456 (5 ep) / ~2,700 (25 ep) | 1,343 MiB | (pre-fix baseline, stable) |
| 2,000 | 2 | 2,441-2,462 (25 ep) | 1,345 MiB | 20/20 gate G1 |
| 4,000 | 2 | 2,453-2,460 (25 ep) | 1,345 MiB | 5/5 gate G3 |
| 8,000 | 2 | 1,279 (5 ep) | 1,349 MiB | probe |
| 10,000 | 2 | 1,157 (5 ep) / 1,654-1,667 (25 ep) | 1,353 MiB | 5/5 gate G2 |
| 10,000 | 3 | 863 (5 ep) | 1,359 MiB | probe |
| 2,000 | 3 | 1,670-1,690 (25 ep) | ~1.36 GB | 5/5 gate G5 |
| 2,000 reg (K=16) | 2 | 2,363-2,540 (25 ep) | 1,345 MiB | 5/5 gate G4 |

(In-run peaks from `scripts/dev_vram_probe.py` -> `output/stress/vram_probe.jsonl`;
the 5-epoch graphs/s numbers under-report steady state — JIT amortization.)

VRAM at 10k clauses is dominated by clause TA state
(CLAUSES x LA_CHUNKS x STATE_BITS x 4 B ≈ 10,000 x 16 x 8 x 4 = 5 MB — tiny)
and the per-graph buffers (clause x node-chunk output ≈ 10k x 5 x 4 = 200 KB);
total footprint stays ≈ 1.4 GB on 24 GB — the paper's 80k clauses fit with
headroom (est. ~11 GB at 80k incl. message banks; untested).

**Conclusion: the 1000-clause cap is lifted.** The sweep budget at tuned
configs (≤10 min/cell) accommodates clauses 2000-10000 for all 58 canonical
benchmarks (largest: lipo 3360+1087 graphs, pkis2 8631 train, 10k graphs at
moleculeace 3690: fit ≈ graphs x epochs / 2450 graphs/s → see
`output/hpopt2/hpopt2.log` + probe results for the per-cell caps used in
`output/tuned_params_large*.yaml`).

## 5. What remains / caveats

- The 64-bit casts in the int-loop kernels (evaluate/transform/get_*)
  are future-proofing for 80k+ clauses; the stress gates cover 10k.
- pycuda's curand pool is per-context: all models share the
  73,728-slot pool (seeded per seed via `_RNG_CACHE`); the guard makes
  an over-wide grid harmless (threads return early) instead of OOB.
- Regression K=16 banks multiply clause_weights and class_clause_update
  sizes by CLASSES=16 (products stay < 2^31 at our scales: 16 x 10,000).
- Gate runs use the lipo dataset (3,360 graphs, max 132 nodes); the
  2000-graph/132-node documented crasher config is covered by G1's shape.
- `CUDA_LAUNCH_BLOCKING` sanitizer runs serialize launches (~15x slower);
  G6/G7 use it implicitly via memcheck and complete single full runs.

## 6. Depth 4 / 5 + virtual global node (gnode) gate (2026-11-22, two-stage work)

Two-stage GraphTM needs message passing at depth >= 4 with the `gnode` hub
preset (one extra node + 2n HUB edges per graph, +1 symbol / +1 edge type).
The per-fit sizing (message TA-state lists = depth-1, clause_X buffers from
max node counts, MAX_NODES define per fit) is depth-generic, so the gate is
empirical:

- 3x `compute-sanitizer --tool memcheck` runs @ 2000 clauses x depth 4 x
  `rich,gnode` (400 graphs, 2 epochs, cls fit + transform_clauses):
  **ERROR SUMMARY: 0 errors**, RC=0 each (`output/stress_d4/san_d4_gnode_{1,2,3}.log`);
- 2x memcheck @ 2000 clauses x depth 5 x `rich,xtra1,gnode` (250 graphs):
  **0 errors** each (`output/stress_d4/san_d5_gnode_{1,2}.log`);
- full-scale unsanitized run: 2000 clauses x 3,360 graphs x depth 4 x
  `rich,gnode` fit (71.7 s, 47 graphs/s) + batched clause-firing extraction
  (6.0 s, int8 [3360, 2000], mean-fire 0.336), clean exit
  (`output/stress_d4/run_d4_gnode_full.log`).

Cost note: depth 4 runs ~50x slower than depth 2 at 2000 clauses (the
per-layer message kernels dominate: 47 graphs/s vs 2,450 graphs/s) because
the layer loop is serialized per graph. Depth 4 is used only in the
ablation grid, not as a default.
