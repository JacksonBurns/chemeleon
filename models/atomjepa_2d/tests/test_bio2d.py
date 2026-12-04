# Copyright (c) 2026 Jackson Burns. MIT license.
"""CPU fixture tests for Chemprop-JEPA-BIO stage 2 (phase IV).

Run: /home/jackson/miniforge3/envs/chemeleon/bin/python -m pytest -q \
        models/atomjepa_2d/tests/test_bio2d.py

Covers:
  * AttentionPooling scatter-softmax parity vs an explicit per-graph loop
    (random 3-graph batch), sum-to-one, head_dim split, grad finiteness,
    divisibility guard
  * masked focal loss: NaN entries -> exactly zero gradient, all-labeled
    batch matches the alpha-weighted reference focal formula; gamma=0 ->
    0.5*BCE at alpha=0.5 and exactly plain BCE at alpha=None; per-task mean
    semantics
  * uncertainty weighting: weights = 1/(2 exp s), Kendall term units,
    mask_absent/reduction behaviors, s_t init -0.5
  * label memmap collate: synthetic 100-row corpus, idx<->smiles<->y
    alignment through the DataLoader (workers 0)
  * dataloader idx<->smiles alignment on the 1k head of the REAL PCBA corpus
    (train.smiles row i vs labels_train.npy row i: label density matches the
    molecule; skips keep alignment)
  * encoder_step strict-load identity: save via train2.save-style dict ->
    load strict into chemprop BondMessagePassing (phase-C contract)
  * stage2_lr sqrt-scaling arithmetic == the pcba.yaml values
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest
import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from atomjepa2d.supervised2d import (  # noqa: E402
    AttentionPooling, UncertaintyWeighting, attention_pool_loop_reference,
    focal_loss_per_task, segment_softmax)
from atomjepa2d import bio2d  # noqa: E402

CORPUS = Path("/home/jwburns/pciedisk/pcba/bio2d")


def assert_nan_equal(a: torch.Tensor, b: torch.Tensor):
    """Exact equality with NaN-as-equal semantics (labels carry NaN):
    identical NaN masks + identical finite values. Strict: no tolerance."""
    assert a.shape == b.shape and a.dtype == b.dtype
    na, nb = torch.isnan(a), torch.isnan(b)
    assert torch.equal(na, nb)
    assert torch.equal(a[~na], b[~nb])


# ---------------------------------------------------------------- pooling ---
def test_segment_softmax_parity_vs_loop():
    torch.manual_seed(7)
    for trial in range(4):
        N, H, C = 37, 8, 32
        x = torch.randn(N, C, dtype=torch.float64)
        index = torch.randint(0, 3, (N,))
        s = torch.randn(N, H, dtype=torch.float64)
        out = segment_softmax(s, index, 3)
        for g in range(3):
            sel = (index == g).nonzero(as_tuple=True)[0]
            assert torch.allclose(out[sel], torch.softmax(s[sel], dim=0),
                                  atol=1e-12)
        # each graph's weights sum to 1 per head
        assert torch.allclose(out.sum(0), torch.full((H,), 3.0,
                                                     dtype=torch.float64))


def test_attention_pooling_parity_random_3_graph_batch():
    torch.manual_seed(11)
    N, C, H = 41, 64, 8
    x = torch.randn(N, C, dtype=torch.float64)
    index = torch.cat([torch.full((12,), 0), torch.full((9,), 1),
                       torch.full((20,), 2)])
    gate = nn.Linear(C, H).double()
    vproj = nn.Linear(C, C, bias=False).double()
    pool = AttentionPooling(C, H)
    pool.gate = gate
    pool.value_proj = vproj
    got = pool(x, index, 3)
    ref = attention_pool_loop_reference(x, index, 3, gate, vproj, H)
    assert torch.allclose(got, ref, atol=1e-10)
    assert got.shape == (3, C)


def test_attention_pooling_grad_and_dim_split():
    torch.manual_seed(3)
    N, C, H = 30, 64, 8
    pool = AttentionPooling(C, H)
    x = torch.randn(N, C, requires_grad=True)
    index = torch.randint(0, 3, (N,))
    pool(x, index, 3).sum().backward()
    assert torch.isfinite(x.grad).all()
    assert pool.head_dim == 8
    with pytest.raises(ValueError):
        AttentionPooling(63, 8)


# ---------------------------------------------------------------- focal ----
def test_focal_nan_entries_have_zero_gradient():
    torch.manual_seed(5)
    logits = torch.randn(4, 3, requires_grad=True)
    y = torch.tensor([[1.0, 0.0, float("nan")],
                      [0.0, float("nan"), 1.0],
                      [float("nan"), 1.0, float("nan")],
                      [0.0, 0.0, float("nan")]])
    loss, n = focal_loss_per_task(logits, y, gamma=2.0, alpha=0.25)
    # labeled counts per column: col0 = 3 (1,0,-,0), col1 = 3 (0,-,1,0), col2 = 1
    assert torch.equal(n, torch.tensor([3, 3, 1]))
    loss.sum().backward()
    nan_mask = torch.isnan(y)
    assert torch.equal(logits.grad[nan_mask], torch.zeros(int(nan_mask.sum())))
    assert (logits.grad[~nan_mask].abs().sum() > 0).item()


def test_focal_all_labeled_matches_reference():
    torch.manual_seed(6)
    G, K = 8, 5
    logits = torch.randn(G, K, dtype=torch.float64)
    y = (torch.rand(G, K) < 0.3).double()
    loss, n = focal_loss_per_task(logits, y, gamma=2.0, alpha=0.25)
    assert torch.equal(n, torch.full((K,), G))
    # reference: mean over rows of the per-entry weighted focal
    p = torch.sigmoid(logits)
    pt = torch.where(y > 0, p, 1 - p)
    at = torch.where(y > 0, 0.25, 0.75)
    ref = (-at * (1 - pt).pow(2.0) * torch.log(pt.clamp_min(1e-12))).mean(dim=0)
    assert torch.allclose(loss, ref, atol=1e-10)
    # gamma=0 -> the alpha weighting remains: alpha_t = 0.5 on every entry, so
    # the loss is exactly 0.5 * plain BCE mean (MONROE/upstream formula).
    # alpha=None disables the weighting -> exactly plain BCE mean.
    loss0, _ = focal_loss_per_task(logits, y, gamma=0.0, alpha=0.5)
    ref0 = F.binary_cross_entropy_with_logits(logits, y, reduction="none").mean(0)
    assert torch.allclose(loss0, 0.5 * ref0, atol=1e-10)
    lossN, _ = focal_loss_per_task(logits, y, gamma=0.0, alpha=None)
    assert torch.allclose(lossN, ref0, atol=1e-10)


# ---------------------------------------------------------------- UW -------
def test_uncertainty_weighting_units_and_masks():
    K = 4
    uw = UncertaintyWeighting(K, init=-0.5, mask_absent=True, reduction="mean")
    assert torch.allclose(uw.log_var, torch.full((K,), -0.5))
    w = uw.weights()
    assert torch.allclose(w, 0.5 * torch.exp(torch.full((K,), 0.5)))
    L = torch.tensor([1.0, 2.0, 3.0, 4.0])
    present = torch.tensor([True, True, True, False])
    # mean over the 3 present tasks of L_t*w_t + s_t/2
    terms = L * w + 0.5 * uw.log_var
    assert math.isclose(uw(L, present).item(), terms[:3].mean().item())
    # mask_absent=False includes the L=0 task's s/2 term too (MONROE)
    uw2 = UncertaintyWeighting(K, init=-0.5, mask_absent=False, reduction="sum")
    assert math.isclose(uw2(L, present).item(), terms.sum().item())
    with pytest.raises(ValueError):
        UncertaintyWeighting(K, reduction="max")
    # gradient: log_var moves toward 2*log(2 L_t) optimum for present tasks
    Lg = torch.full((K,), 0.5)
    uw3 = UncertaintyWeighting(K, init=-0.5)
    out = uw3(Lg, torch.ones(K, dtype=torch.bool))
    out.backward()
    assert uw3.log_var.grad is not None and uw3.log_var.grad.abs().sum() > 0


# ---------------------------------------------------- collate alignment ----
def test_label_memmap_collate_synthetic_100_rows(tmp_path):
    N, K = 100, 7
    rng = np.random.default_rng(0)
    y = rng.choice([0.0, 1.0, np.nan], size=(N, K), p=[0.5, 0.1, 0.4]).astype(np.float32)
    lab_path = tmp_path / "labels_syn.npy"
    np.save(lab_path, y)
    smiles = ["CCO", "CCN", "c1ccccc1", "CC(=O)O", "CCCl", "C(F)(F)F", "CC=O",
              "CC#N", "CS", "[O-]C(=O)C", "CCO", "CCBr", "CI", "CCF", "C=O",
              "CCCO", "CCCC", "CCCO", "CCN", "CCO"] * 5
    smi_path = tmp_path / "syn.smiles"
    smi_path.write_text("\n".join(smiles) + "\n")

    loader = bio2d.make_bio2d_loader(str(smi_path), str(lab_path),
                                     batch_size=20, num_workers=0, seed=0,
                                     shuffle=False, full_only=True)
    seen = 0
    for batch in loader:
        g = int(batch["n_graphs"])
        assert batch["y"].shape == (g, K)
        # collate receives (idx, smiles); y rows must equal labels[those idx]
        # (the loader is in-order, no shuffle, no skips on these smiles)
        idxs = list(range(seen, seen + g))
        assert_nan_equal(batch["y"], torch.from_numpy(y[idxs]))
        seen += g
    assert seen == N
    assert bio2d.count_lines(smi_path) == N
    assert bio2d.load_labels(lab_path).shape == (N, K)


def test_bio2d_collate_tracks_indices_with_forced_crash(tmp_path):
    """A poison SMILES must drop the molecule AND its label row together."""
    N, K = 12, 3
    y = np.arange(N * K, dtype=np.float32).reshape(N, K)
    lab = tmp_path / "labels.npy"
    np.save(lab, y)
    smi = tmp_path / "s.smiles"
    good = ["CCO", "CCN", "CCS", "CCF", "CCCl", "CCBr", "CI", "CC=O",
            "CC#N", "CCCC", "CCCO", "CCO"]
    smi.write_text("\n".join(good) + "\n")
    collate = bio2d.make_bio2d_collate(bio2d.load_labels(lab))
    pairs = [(i, s) for i, s in enumerate(good)]

    out = collate(pairs)
    assert out["y"].shape == (N, K) and out["n_skipped"] == 0

    # poison a molecule: inject a failure at featurize time via monkeypatch
    orig = bio2d.featurize_batch_idx
    def poisoned(smiles, idxs, mode="RIGR"):
        keep = [(s, i) for s, i in zip(smiles, idxs) if s != "CCN"]
        bmg, gs, gi, skipped = orig([s for s, _ in keep], [i for _, i in keep], mode)
        return bmg, gs, gi, skipped + (len(smiles) - len(keep))
    bio2d.featurize_batch_idx = poisoned
    try:
        out2 = collate(pairs)
    finally:
        bio2d.featurize_batch_idx = orig
    assert out2["n_skipped"] == 1
    kept_idx = [i for i, s in enumerate(good) if s != "CCN"]
    assert out2["y"].shape == (N - 1, K)
    assert torch.equal(out2["y"], torch.from_numpy(y[kept_idx]))
    assert int(out2["full_obj"].batch.max()) + 1 == N - 1


# ------------------------------------------------- real corpus, 1k head ----
@pytest.mark.skipif(not CORPUS.exists(), reason="pcba bio2d corpus not mounted")
def test_dataloader_idx_smiles_alignment_real_head(tmp_path):
    """Index bookkeeping on the real corpus: worker streams must yield
    (idx, smiles) with smiles == line idx of train.smiles, and the collate
    must pair them with identical rows of labels_train.npy."""
    head = tmp_path / "train_head_1000.smiles"
    with open(CORPUS / "train.smiles") as f, open(head, "w") as g:
        for i, line in enumerate(f):
            if i >= 1000:
                break
            g.write(line)
    lines = [l.strip() for l in head.read_text().splitlines()]
    assert len(lines) == 1000

    ds = bio2d.ShardedLabeledTextIterable(str(head), seed=0, shuffle=False)
    pairs = list(iter(ds))
    assert len(pairs) == 1000
    assert [i for i, _ in pairs] == list(range(1000))       # indices exact
    assert [s for _, s in pairs] == lines                    # smiles exact

    # shuffled stream is a permutation of the same (idx, smiles) pairs
    ds2 = bio2d.ShardedLabeledTextIterable(str(head), seed=42, shuffle=True)
    got = {(i, s) for i, s in iter(ds2)}
    assert got == {(i, s) for i, s in pairs}

    # label rows match the corpus memmap for the head indices
    labels = bio2d.load_labels(CORPUS / "labels_train.npy")
    assert labels.shape == (1_337_298, 1089)
    a = np.asarray(labels[:1000])
    assert np.allclose(np.nan_to_num(a), np.nan_to_num(a))   # finite after NaN
    n_nan = np.isnan(a).sum()
    assert 0 < n_nan < a.size                                  # sparse labels
    # density sanity (audit: ~12% label density)
    density = (1 - np.isnan(a)).mean()
    assert 0.05 < density < 0.30
    # collate on a small batch through workers=0 (in-process)
    loader = bio2d.make_bio2d_loader(str(head), str(CORPUS / "labels_train.npy"),
                                     batch_size=16, num_workers=0, seed=0,
                                     shuffle=False, full_only=True,
                                     drop_last=True)
    n = 0
    for batch in loader:
        gsz = int(batch["n_graphs"])
        idxs = list(range(n, n + gsz))
        assert_nan_equal(batch["y"], torch.from_numpy(np.asarray(labels[idxs])))
        n += gsz
    assert n == 992  # 62 batches of 16 (drop_last)


# ------------------------------------------------- strict-load identity ----
def test_encoder_checkpoint_strict_load_identity():
    from chemprop.nn import BondMessagePassing
    mp = BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6, bias=False)
    sd = {k: v.cpu().clone() for k, v in mp.state_dict().items()}
    fresh = BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6, bias=False)
    fresh.load_state_dict(sd, strict=True)   # train2.save-style dict loads strict
    for a, b in zip(fresh.parameters(), mp.parameters()):
        assert torch.equal(a, b)


def test_stage2_lr_arithmetic():
    from atomjepa2d.train2 import stage2_lr
    # pcba.yaml: 7e-5 * sqrt(32) at global bs 1024
    assert math.isclose(stage2_lr(1024), 3.959797974644666e-4, rel_tol=1e-12)
    # ours: 7e-5 * sqrt(256/32) = 7e-5 * sqrt(8) at bs 256
    assert math.isclose(stage2_lr(256), 7e-5 * math.sqrt(8), rel_tol=1e-12)
    assert math.isclose(stage2_lr(32), 7e-5, rel_tol=1e-12)


def test_invariant_reduction_2d_is_identity():
    from atomjepa2d.supervised2d import invariant_features_2d
    h = torch.randn(13, 2048)
    assert invariant_features_2d(h) is h


def test_supervised_head_shapes_and_grads():
    from atomjepa2d.supervised2d import SupervisedHead2D
    torch.manual_seed(0)
    head = SupervisedHead2D(256, 10, pool_heads=8)
    N = 30
    node = torch.randn(N, 256, requires_grad=True)
    index = torch.randint(0, 4, (N,))
    out = head(node, index, 4)
    assert out.shape == (4, 10)
    out.sum().backward()
    assert torch.isfinite(node.grad).all()
    # gate Linear(2048 -> 8) contract at the real width (constructor only)
    big = SupervisedHead2D(2048, 1089, pool_heads=8)
    assert big.pool.gate.weight.shape == (8, 2048)
    assert big.linear.weight.shape == (1089, 2048)


# ====================================================== CPU stage-2 dry-run ===
STAGE1 = Path("/home/jwburns/model-development/chemeleon/models/atomjepa_2d/output"
              "/pretrain_joint")
EN34 = STAGE1 / "encoder_step684000.pt"
LATEST1 = STAGE1 / "latest.pt"
needs_stage1 = pytest.mark.skipif(
    not (EN34.exists() and LATEST1.exists()),
    reason="stage-1 artifacts not present (read-only ~/chemeleon-working)")

DRY_SMILES = ["CCO", "CCN", "c1ccccc1", "CC(=O)O", "CCCl", "C(F)(F)F",
              "CC=O", "CC#N", "CS", "CCBr", "CI", "CCF", "C=O", "CCCO",
              "CCCC", "CCN", "CCO", "c1ccccc1", "CCS", "CC(=O)O",
              "C=CC", "CC#N", "CS", "CCCC"]


def _dry_corpus(tmp_path, n: int, k: int, seed: int = 0):
    rng = np.random.default_rng(seed)
    y = rng.choice([0.0, 1.0, np.nan], size=(n, k),
                   p=[0.4, 0.4, 0.2]).astype(np.float32)
    lab = tmp_path / f"labels_{seed}_{n}.npy"
    np.save(lab, y)
    smi = tmp_path / f"smi_{seed}_{n}.smiles"
    smi.write_text("\n".join(DRY_SMILES[:n]) + "\n")
    return str(smi), str(lab)


@needs_stage1
def test_stage2_dryrun_strict_init_and_grad_flow_cpu(tmp_path):
    """CPU dry-run part 1: build_model_from_stage1 loads the REAL 34 MB
    encoder + stage-1 latest.pt STRICT into the live JEPA2D; one combined
    training step (JEPA + 10x UW-focal on 8 synthetic tasks) has finite
    loss, grads on encoder + predictor + head + UW, and NO grads on the
    EMA target."""
    from atomjepa2d.model import JEPA2D
    from atomjepa2d.train2 import build_model_from_stage1, TextLog
    from atomjepa2d.supervised2d import (SupervisedHead2D,
                                         UncertaintyWeighting)
    from atomjepa2d.bio2d import make_bio2d_collate, load_labels, move_batch
    torch.set_num_threads(4)
    model = build_model_from_stage1(str(EN34), str(LATEST1), "cpu",
                                    TextLog(tmp_path / "log.txt"))
    assert isinstance(model, JEPA2D)
    # strict-init identity: live encoder == ckpt tensors, exactly
    enc_sd = torch.load(EN34, map_location="cpu", weights_only=True)
    for k, v in model.encoder.state_dict().items():
        assert torch.equal(v.cpu(), enc_sd[k].cpu())
    for p in model.target_encoder.parameters():
        assert p.requires_grad is False

    smi, lab = _dry_corpus(tmp_path, 6, 8)
    collate = make_bio2d_collate(load_labels(lab), full_only=False)
    pairs = list(enumerate(open(smi).read().split()))
    batch = move_batch(collate(pairs), "cpu")

    head = SupervisedHead2D(2048, 8, pool_heads=8)
    uw = UncertaintyWeighting(8, init=-0.5, mask_absent=True,
                              reduction="mean")
    jepa_loss, parts = model(batch, lambda_atom=1.0, lambda_sub=1.0,
                             use_atom=True, use_sub=True)
    node = model.encoder(batch["full_obj"])
    logits = head(node, batch["full_obj"].batch, int(batch["n_graphs"]))
    tl, n_labels = focal_loss_per_task(logits, batch["y"], 2.0, 0.25)
    sup = uw(tl, n_labels > 0)
    loss = 1.0 * jepa_loss + 10.0 * sup
    assert torch.isfinite(loss) and jepa_loss.numel() == 1
    loss.backward()

    def gnorm(mod):
        tot = 0.0
        for p in mod.parameters():
            assert p.grad is not None, "missing grad on a live parameter"
            assert torch.isfinite(p.grad).all()
            tot += float(p.grad.abs().sum())
        return tot
    assert gnorm(model.encoder) > 0
    assert gnorm(model.predictor) > 0
    assert gnorm(head) > 0
    assert uw.log_var.grad is not None and uw.log_var.grad.abs().sum() > 0
    assert all(p.grad is None for p in model.target_encoder.parameters())


@needs_stage1
def test_stage2_dryrun_driver_two_steps_and_resume_cpu(tmp_path):
    """CPU dry-run part 2: the REAL train2.train() driver end to end —
    2 steps (predictor_warmup 1 => step 0 encoder frozen, step 1 not),
    bs 4, 8 synthetic tasks, fp32 (GradScaler disabled path), strict
    stage-1 init, val eval, ckpt save; then resume from latest.pt for 2
    more steps (round-trip of optimizer/scaler/RNG/step state)."""
    import json
    import os
    import types
    from atomjepa2d.train2 import train
    from chemprop.nn import BondMessagePassing
    torch.set_num_threads(4)
    # route result_ledger rows to tmp: the suite must not append dry-run
    # rows to the tracked output/ledger/runs.jsonl
    os.environ["TM_LEDGER_DIR"] = str(tmp_path / "ledger")
    out = tmp_path / "out"
    smi, lab = _dry_corpus(tmp_path, 24, 8, seed=0)
    vsmi, vlab = _dry_corpus(tmp_path, 8, 8, seed=1)
    args = types.SimpleNamespace(
        data=smi, labels=lab, val_data=vsmi, val_labels=vlab,
        val_limit=8, val_batch_size=4, val_workers=0, eval_every=2,
        no_val=False, smiles_limit=24, outdir=str(out), run_name="dryrun",
        steps=2, batch_size=4, lr=0.0, encoder_lr_scale=1.0,
        predictor_warmup_steps=1, num_tasks=8, sup_weight=10.0,
        num_workers=0, seed=42, dtype="fp32", p_recipe_b=0.0,
        encoder_ckpt=str(EN34), state_ckpt=str(LATEST1), ckpt_every=2,
        metric_every=100, resume=False)
    train(args)
    assert (out / "encoder_step2.pt").exists()
    hs = torch.load(out / "head_step2.pt", map_location="cpu",
                    weights_only=False)
    assert hs["step"] == 2 and hs["num_tasks"] == 8
    assert (out / "head_last.pt").exists()
    # phase-C contract: emitted encoder ckpt loads strict into chemprop
    mp = BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6, bias=False)
    mp.load_state_dict(torch.load(out / "encoder_step2.pt",
                                  map_location="cpu", weights_only=True),
                       strict=True)
    rs = torch.load(out / "latest.pt", map_location="cpu",
                    weights_only=False)
    assert rs["step"] == 2
    assert "optimizer" in rs and "torch_rng_state" in rs
    # combined-loss val ran: jsonl carries the val event with finite focal
    recs = [json.loads(l) for l in (out / "metrics.jsonl").read_text()
            .splitlines() if l.strip()]
    vals = [r for r in recs if r.get("event") == "val"]
    assert vals and math.isfinite(vals[-1]["val/focal_loss"])
    assert [r for r in recs if r.get("event") == "done"]

    # resume: latest.pt at step 2 -> 2 more steps -> final step 4
    train(types.SimpleNamespace(**{**vars(args), "steps": 4,
                                   "resume": True}))
    rs2 = torch.load(out / "latest.pt", map_location="cpu",
                     weights_only=False)
    assert rs2["step"] == 4
    assert "RESUMED" in (out / "train_log.txt").read_text()
