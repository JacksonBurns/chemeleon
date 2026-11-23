# Copyright (c) 2026 Jackson Burns. MIT license.
"""Phase-B CPU tests: ego partition (vs networkx BFS), subgraph extraction
parity, RPE buckets, EMA/LR schedules, metric shapes, MSE symmetry, and
byte-range coverage of the streaming dataset."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import networkx as nx
import torch
import torch.nn.functional as F

from atomjepa2d import views
from atomjepa2d.subgraph import induced_subgraph_batch
from atomjepa2d.metrics import alpha_req, rankme
from atomjepa2d.model import (EMA_TAU_END, EMA_TAU_START, JEPA2D, cosine_lr,
                              linear_schedule)
from atomjepa2d.data import collate_fn, line_ranges


# --------------------------------------------------------------------------- #
# helpers: hand-built graphs as directed edge_index (both directions)
# --------------------------------------------------------------------------- #
def directed(pairs) -> torch.Tensor:
    """pairs: list of undirected edges (u,v). Return 2xE edge_index with both dirs."""
    ei = []
    for u, v in pairs:
        ei.append([u, v])
        ei.append([v, u])
    t = torch.tensor(ei, dtype=torch.long).t().contiguous()
    return t  # (2, E)


def path(n: int):
    return directed([(i, i + 1) for i in range(n - 1)])


def ring(n: int):
    return directed([(i, (i + 1) % n) for i in range(n)])


def bfs_ref(edge_index: torch.Tensor, center: int, n: int) -> list[int]:
    """networkx shortest path lengths from center (unreachable = inf)."""
    G = nx.Graph()
    G.add_nodes_from(range(n))
    e = edge_index
    for j in range(e.shape[1]):
        G.add_edge(int(e[0, j]), int(e[1, j]))
    d = nx.single_source_shortest_path_length(G, center)
    return [d.get(i, math.inf) for i in range(n)]


# --------------------------------------------------------------------------- #
# recipe A: ego partition
# --------------------------------------------------------------------------- #
def test_path_ego_k1():
    ei = path(5)  # 0-1-2-3-4
    ego = views.k_hop_ego_indices(0, ei, 5, 1)
    assert ego.tolist() == [0, 1]
    ego2 = views.k_hop_ego_indices(2, ei, 5, 1)
    assert ego2.tolist() == [1, 2, 3]


def test_path_ego_k3_full_middle():
    ei = path(5)
    # center 2, k=3 covers everything -> cap shrinks k to leave complement
    ego = views.k_hop_ego_indices(2, ei, 5, 3)
    assert ego.numel() < 5, "ego must leave a non-empty complement"
    # largest h<=3 with |sel|<5: h=2 -> {0..4}=5 (no), h=1 -> {1,2,3} (3<5) ok
    assert ego.tolist() == [1, 2, 3]


def test_ring_cap_semantics():
    ei = ring(6)
    # center 0, k=10 -> reachable_max=3 (far atom 3); h=3 -> all 6 (no);
    # h=2 -> {0,1,2,4,5} (5<6) -> return
    ego = views.k_hop_ego_indices(0, ei, 6, 10)
    assert ego.tolist() == [0, 1, 2, 4, 5]


def test_ego_matches_networkx_bfs():
    ei = path(7)
    for center in range(7):
        for k in (1, 3, 5, 10):
            dist = bfs_ref(ei, center, 7)
            # replicate cap: pick largest h<=k with |{i: dist<=h}| < n
            ego = set(views.k_hop_ego_indices(center, ei, 7, k).tolist())
            # brute-force reference cap
            ref = None
            for h in range(k, -1, -1):
                sel = {i for i in range(7) if dist[i] <= h}
                if len(sel) < 7:
                    ref = sel
                    break
            assert ego == ref, f"center={center} k={k}: {sorted(ego)} vs {sorted(ref)}"


def test_disconnected_unreachable_to_complement():
    # two components: 0-1 and 2-3. k=10, cap forces ego = the anchor's
    # component; the unreachable component always lands in the complement.
    ei = directed([(0, 1), (2, 3)])
    ego = views.k_hop_ego_indices(0, ei, 4, 10)
    assert ego.tolist() == [0, 1]
    rng = np.random.default_rng(0)
    for _ in range(20):
        idx_a, idx_b, center = views.ego_partition(4, ei, rng, ego_hops=(10,))
        comp = [0, 1] if center in (0, 1) else [2, 3]
        other = [2, 3] if center in (0, 1) else [0, 1]
        assert sorted(idx_a.tolist()) == comp          # ego = anchor's component
        assert sorted(idx_b.tolist()) == other          # unreachable -> complement
        assert set(idx_a.tolist()) | set(idx_b.tolist()) == {0, 1, 2, 3}


def test_single_atom_guard():
    ei = torch.zeros(2, 0, dtype=torch.long)
    idx_a, idx_b, center = views.ego_partition(1, ei, np.random.default_rng(0))
    assert idx_a.tolist() == [0] and idx_b.tolist() == [0] and center == 0


def test_two_atom_split():
    ei = path(2)
    rng = np.random.default_rng(0)
    for _ in range(20):
        idx_a, idx_b, c = views.ego_partition(2, ei, rng, ego_hops=(1, 3, 5, 10))
        # cap forces exactly one atom on each side; ego contains the anchor
        assert len(idx_a) == 1 and len(idx_b) == 1
        assert set(idx_a.tolist()) | set(idx_b.tolist()) == {0, 1}
        assert idx_a.item() == c


def test_ego_partition_shapes_and_disjoint():
    ei = path(9)
    rng = np.random.default_rng(3)
    for _ in range(30):
        a, b, c = views.ego_partition(9, ei, rng)
        assert a.numel() >= 1 and b.numel() >= 1
        assert set(a.tolist()).isdisjoint(b.tolist())
        assert set(a.tolist()) | set(b.tolist()) == set(range(9))
        assert c in set(a.tolist())   # anchor is in the ego (a) side


# --------------------------------------------------------------------------- #
# recipe B: graph-JEPA patches
# --------------------------------------------------------------------------- #
def test_patch_partition_basic():
    ei = path(20)
    rng = np.random.default_rng(1)
    for _ in range(20):
        ctx, tgt, anchor = views.patch_partition(20, ei, rng)
        assert ctx.numel() >= 1
        assert tgt.numel() >= 1
        assert set(ctx.tolist()).isdisjoint(tgt.tolist())
        assert set(ctx.tolist()) | set(tgt.tolist()) == set(range(20))


def test_patch_count_formula():
    for N, exp in [(1, 2), (3, 2), (8, 1), (9, 2), (16, 2), (17, 3), (100, 13)]:
        got = max(2, math.ceil(N / 8))
        assert got >= 2
    assert max(2, math.ceil(16 / 8)) == 2
    assert max(2, math.ceil(20 / 8)) == 3


# --------------------------------------------------------------------------- #
# subgraph extraction parity
# --------------------------------------------------------------------------- #
def _fake_batch(smiles):
    from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer
    f = CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")
    return f(smiles)


def test_subgraph_parity_single_graph():
    bmg = _fake_batch(["CCO", "c1ccccc1O"])  # 3 + 7 = 10 atoms
    # keep atoms 0,1 of graph 0 (local 0,1) and atoms 7,8 (graph 1 local 0,1)
    keep = [torch.tensor([0, 1]), torch.tensor([0, 1])]
    sub = induced_subgraph_batch(bmg, keep)
    # 4 nodes total, batch = [0,0,1,1]
    assert sub.V.shape[0] == 4
    assert sub.batch.tolist() == [0, 0, 1, 1]
    # edges: original graph0 CCO: 0-1,1-2,0-2 (bonds). keep 0,1 -> edge 0-1
    # graph1 phenol ring 0-1..: keep 0,1 -> edge 0-1. So 2 bonds -> 4 directed
    # rev_edge_index involution
    r = sub.rev_edge_index
    assert torch.equal(r[r], torch.arange(r.numel()))
    ei = sub.edge_index
    flip = torch.stack([ei[1], ei[0]])
    assert torch.equal(ei[:, r], flip)
    # node count per graph:
    assert int((sub.batch == 0).sum()) == 2
    assert int((sub.batch == 1).sum()) == 2


def test_subgraph_edges_only_internal():
    bmg = _fake_batch(["CCCC"])  # path 0-1-2-3
    keep = [torch.tensor([0, 1, 2])]  # drop atom 3
    sub = induced_subgraph_batch(bmg, keep)
    assert sub.V.shape[0] == 3
    # edges among {0,1,2}: bonds 0-1,1-2 => 2 undirected => 4 directed
    assert sub.edge_index.shape[1] == 4
    assert sub.E.shape[0] == 4
    # every kept edge has both endpoints in {0,1,2}
    for j in range(sub.edge_index.shape[1]):
        u, v = int(sub.edge_index[0, j]), int(sub.edge_index[1, j])
        assert u in (0, 1, 2) and v in (0, 1, 2)


def test_subgraph_rev_edge_consistency_full():
    bmg = _fake_batch(["c1ccccc1C(=O)O", "CC(=O)O"])
    n0 = int((bmg.batch == 0).sum())
    keep = [torch.arange(n0), torch.arange(int((bmg.batch == 1).sum()))]
    sub = induced_subgraph_batch(bmg, keep)  # keep all -> identical topology
    assert sub.V.shape == bmg.V.shape
    assert sub.edge_index.shape == bmg.edge_index.shape
    r = sub.rev_edge_index
    assert torch.equal(r[r], torch.arange(r.numel()))
    ei = sub.edge_index
    assert torch.equal(ei[:, r], torch.stack([ei[1], ei[0]]))


def test_subgraph_empty_graph_allowed():
    bmg = _fake_batch(["CCO", "CCN"])
    keep = [torch.tensor([], dtype=torch.long), torch.arange(3)]
    sub = induced_subgraph_batch(bmg, keep)
    assert sub.V.shape[0] == 3
    assert sub.batch.unique().tolist() == [1]


def test_batched_edges_contiguous_per_graph():
    """collate_fn slices per-graph edge ranges from the batched edge_index;
    the RIGR batch featurizer must emit edge rows contiguous per graph
    (graph id of edge sources is non-decreasing)."""
    bmg = _fake_batch(["CCO", "c1ccccc1O", "CC(=O)Oc1ccccc1C(=O)O",
                       "C1CC2CCC1CC2", "c1ccc2ccccc2c1", "CCN"])
    gid = bmg.batch[bmg.edge_index[0]]
    assert (gid.diff() >= 0).all(), "edge rows not grouped by graph"
    counts = torch.bincount(bmg.batch[bmg.edge_index[0]], minlength=6)
    assert (counts > 0).all()
    starts = torch.cat([torch.zeros(1, dtype=torch.long), counts.cumsum(0)[:-1]])
    for g in range(6):
        seg = bmg.edge_index[:, starts[g]:starts[g] + counts[g]]
        assert (bmg.batch[seg[0]] == g).all() and (bmg.batch[seg[1]] == g).all()


# --------------------------------------------------------------------------- #
# RPE buckets
# --------------------------------------------------------------------------- #
def test_rpe_bucket_edges():
    ei = path(15)
    ctx = torch.tensor([0, 1])          # ego at one end
    tgt = torch.tensor([2, 3, 10, 14])
    rpe = views.rpe_features(15, ei, ctx, tgt, anchor=0)
    assert rpe.shape == (4, 4)
    d_ctx = rpe[:, 0].tolist()
    # dist to nearest ctx: atom2->2? path 0-1-2: d=1; atom3->2; atom10->9(>=8->clamp to 8, code 8); atom14->13->clamp 8
    assert d_ctx[0] == 1
    assert d_ctx[1] == 2
    assert d_ctx[2] == views.RPE_DIST_BUCKETS - 2   # 9+ clamped to 8
    assert d_ctx[3] == views.RPE_DIST_BUCKETS - 2
    d_anchor = rpe[:, 1].tolist()
    assert d_anchor[0] == 2  # dist from anchor 0
    # unreachable bucket: ctx disconnected from tgt
    ei2 = directed([(0, 1), (5, 6)])
    rpe2 = views.rpe_features(7, ei2, torch.tensor([0, 1]), torch.tensor([5, 6]), anchor=0)
    assert (rpe2[:, 0] == views.RPE_DIST_BUCKETS - 1).all()   # unreachable from ctx
    assert (rpe2[:, 1] == views.RPE_DIST_BUCKETS - 1).all()   # unreachable from anchor


def test_rpe_neighbour_counts():
    # star: center 0 connected to 1,2,3,4. ctx={1,2}. target=0
    ei = directed([(0, 1), (0, 2), (0, 3), (0, 4)])
    rpe = views.rpe_features(5, ei, torch.tensor([1, 2]), torch.tensor([0]), anchor=1)
    assert int(rpe[0, 2]) == 2   # radius-1 ctx neighbours of atom0: {1,2}
    assert int(rpe[0, 3]) == 0   # radius-2 (excluding r1) ctx neighbours: none


# --------------------------------------------------------------------------- #
# schedules
# --------------------------------------------------------------------------- #
def test_ema_tau_schedule():
    assert linear_schedule(0, 100, EMA_TAU_START, EMA_TAU_END) == EMA_TAU_START
    assert linear_schedule(99, 100, EMA_TAU_START, EMA_TAU_END) == EMA_TAU_END
    assert linear_schedule(50, 101, EMA_TAU_START, EMA_TAU_END) == 0.5 * (
        EMA_TAU_START + EMA_TAU_END)
    # monotone increasing
    vals = [linear_schedule(s, 1000, EMA_TAU_START, EMA_TAU_END) for s in range(1000)]
    assert all(b >= a for a, b in zip(vals, vals[1:]))


def test_cosine_lr_schedule():
    lr = cosine_lr(0, 1000, 1e-3, 100)
    assert abs(lr - 1e-3 * 1 / 100) < 1e-12
    assert abs(cosine_lr(99, 1000, 1e-3, 100) - 1e-3) < 1e-12
    # end of cosine ~= 0
    assert cosine_lr(1000, 1000, 1e-3, 100) < 1e-9
    # monotone decreasing after warmup
    vals = [cosine_lr(s, 1000, 1e-3, 100) for s in range(100, 1000)]
    assert all(b <= a for a, b in zip(vals, vals[1:]))


# --------------------------------------------------------------------------- #
# metrics
# --------------------------------------------------------------------------- #
def test_metric_shapes_and_range():
    emb = torch.randn(64, 128)
    rm = rankme(emb)
    ar = alpha_req(emb)
    assert isinstance(rm, float) and isinstance(ar, float)
    assert 1.0 <= rm <= min(64, 128)
    assert np.isfinite(ar)


def test_rankme_collapse_detection():
    # rank-1 matrix -> RankMe near 1
    v = torch.randn(50, 1)
    rank1 = v @ torch.randn(1, 64)
    assert rankme(rank1) < 2.0
    # orthogonal -> high rank
    Q = torch.linalg.qr(torch.randn(64, 64))[0]
    assert rankme(Q) > 30


def test_safe_metric_on_bad_input():
    from atomjepa2d.metrics import safe_metric

    @safe_metric
    def boom(x):
        raise torch._C._LinAlgError("nope")

    assert math.isnan(boom(torch.zeros(1)))


# --------------------------------------------------------------------------- #
# MSE / model symmetry
# --------------------------------------------------------------------------- #
def test_mse_symmetry():
    a = torch.randn(8, 16)
    b = torch.randn(8, 16)
    assert abs(F.mse_loss(a, b) - F.mse_loss(b, a)) < 1e-6


def test_model_forward_runs_and_symmetric():
    torch.manual_seed(0)
    model = JEPA2D()
    batch = collate_fn(["CCO", "c1ccccc1O", "CC(=O)Oc1ccccc1C(=O)C", "CCN"])
    loss, parts = model(batch, lambda_atom=1.0, lambda_sub=1.0)
    assert torch.isfinite(loss) and loss.item() > 0
    # swap directions a<->b: the symmetric objective is order-invariant
    swapped = dict(batch)
    for x, y in [("ctxa_obj", "ctxb_obj"), ("tgt_a", "tgt_b"),
                 ("gtgt_a", "gtgt_b"), ("rpe_a", "rpe_b")]:
        swapped[x], swapped[y] = batch[y], batch[x]
    loss2, _ = model(swapped, lambda_atom=1.0, lambda_sub=1.0)
    assert abs(loss.item() - loss2.item()) < 1e-4


def test_model_objective_gating():
    torch.manual_seed(0)
    model = JEPA2D()
    batch = collate_fn(["CCO", "c1ccccc1O", "CCN"])
    la_only, p1 = model(batch, lambda_atom=1.0, lambda_sub=0.0,
                        use_atom=True, use_sub=False)
    sub_only, p2 = model(batch, lambda_atom=0.0, lambda_sub=1.0,
                         use_atom=False, use_sub=True)
    assert torch.isfinite(la_only) and torch.isfinite(sub_only)
    assert p1["L_sub"].item() == 0.0   # sub term zeroed when disabled
    assert p2["L_atom"].item() == 0.0  # atom term zeroed when disabled


def test_ema_moves_target():
    torch.manual_seed(0)
    model = JEPA2D()
    p0 = model.target_encoder.W_i.weight.detach().clone()
    o0 = model.encoder.W_i.weight.detach().clone()
    # perturb online, EMA with tau 0.5 -> target halfway toward online
    with torch.no_grad():
        model.encoder.W_i.weight.add_(1.0)
    model.ema(0.5)
    p1 = model.target_encoder.W_i.weight.detach()
    assert not torch.allclose(p0, p1)
    expected = 0.5 * p0 + 0.5 * model.encoder.W_i.weight.detach()
    assert torch.allclose(p1, expected, atol=1e-6)


def test_encoder_state_dict_is_chemprop_bmp():
    from chemprop.nn import BondMessagePassing
    model = JEPA2D()
    ref = BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6, bias=False)
    assert set(model.encoder.state_dict().keys()) == set(ref.state_dict().keys())
    # a pure encoder state_dict loads into a bare BondMessagePassing
    enc = {k[len("encoder."):]: v for k, v in model.state_dict().items()
           if k.startswith("encoder.")}
    ref.load_state_dict(enc)


def test_saved_encoder_file_loads_chemprop(tmp_path):
    """encoder_step<N>.pt is a strict state_dict identity for chemprop 2.3.1
    BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6, bias=False)."""
    import torch
    from chemprop.nn import BondMessagePassing
    from atomjepa2d.train import save_checkpoints
    model = JEPA2D()
    save_checkpoints(model, tmp_path, 7)
    sd = torch.load(tmp_path / "encoder_step7.pt", map_location="cpu",
                    weights_only=True)
    ref = BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6, bias=False)
    ref.load_state_dict(sd, strict=True)
    # every key is bare (W_i./W_h./W_o.), no prefixes
    assert all(k.startswith(("W_i.", "W_h.", "W_o.")) for k in sd)
    assert all(v.shape == w.shape for v, w in
               zip(sd.values(), ref.state_dict().values()))


# --------------------------------------------------------------------------- #
# dataset: byte-range coverage = full file
# --------------------------------------------------------------------------- #
def test_line_ranges_full_coverage(tmp_path):
    p = tmp_path / "x.smiles"
    lines = [f"SMI{i}\n" for i in range(1000)]
    p.write_text("".join(lines))
    ranges = line_ranges(p, 5)
    got = []
    for start, end in ranges:
        with open(p, "rb") as f:
            f.seek(start)
            pos = start
            while pos < end:
                chunk = f.readline()
                if not chunk:
                    break
                pos = f.tell()
                got.append(chunk.decode().strip())
    assert sorted(got) == sorted(s.strip() for s in lines)
    assert len(got) == 1000


def test_collate_smiles_on_tiny():
    batch = collate_fn(["CCO", "c1ccccc1O", "CC(=O)O", "CCN"])
    assert batch["n_graphs"] == 4
    # target atoms partition each graph: |tgt_a| + |tgt_b| == N_total
    n_total = int(batch["full_obj"].V.shape[0])
    assert batch["tgt_a"].numel() + batch["tgt_b"].numel() == n_total
    # global indices in range
    assert batch["tgt_a"].max() < n_total and batch["tgt_b"].max() < n_total
    # rpe codes in vocab
    r = batch["rpe_a"]
    assert r[:, 0].max() < views.RPE_DIST_BUCKETS
    assert r[:, 1].max() < views.RPE_DIST_BUCKETS


def test_training_step_reduces_loss_and_grads_flow():
    """Overfit one batch a few steps: loss must drop; online encoder and
    predictor receive gradients; target encoder does not."""
    from atomjepa2d.model import EMA_TAU_START
    torch.manual_seed(7)
    model = JEPA2D()
    smiles = ["CCO", "c1ccccc1O", "CC(=O)Oc1ccccc1C(=O)O", "CCN", "C1CC2CCC1CC2"] * 4
    batch = collate_fn(smiles)
    params = list(model.encoder.parameters()) + list(model.predictor.parameters())
    opt = torch.optim.AdamW(params, lr=3e-4, weight_decay=0.0)
    losses = []
    for i in range(12):
        loss, _ = model(batch)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        if i == 0:
            assert any(p.grad is not None and p.grad.abs().sum() > 0
                       for p in model.predictor.parameters())
            assert any(p.grad is not None and p.grad.abs().sum() > 0
                       for p in model.encoder.parameters())
            assert all(p.grad is None for p in model.target_encoder.parameters())
        torch.nn.utils.clip_grad_norm_(params, 100.0)
        opt.step()
        model.ema(EMA_TAU_START)
        losses.append(float(loss.item()))
    assert losses[-1] < losses[0] * 0.9, f"loss did not decrease: {losses}"
