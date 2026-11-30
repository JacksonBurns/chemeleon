# Copyright (c) 2026 Jackson Burns. MIT license.
"""P1 JEPA-integration unit tests for GRITJEPA.

CPU, fp32, small configs for speed (d_h 64 / L 3 / H 4, predictor d_p 32
/ L 2 / H 4), full spec for construction + param count. Batch dicts come
from the REAL pipeline (``atomjepa2d.data.collate_fn`` — read-only import)
so the GRIT path is exercised on the same substrate training sees.
"""
from __future__ import annotations

import pytest
torch = pytest.importorskip("torch")
pytest.importorskip("chemprop")

from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer  # noqa: E402

from atomjepa2d.data import collate_fn                            # noqa: E402
from gritjepa2d.config import GRITConfig                          # noqa: E402
from gritjepa2d.model import (GRITJEPA, cosine_lr, ema_update,
                              linear_schedule)                    # noqa: E402

CORPUS = "/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles"


def _smiles(n=16):
    with open(CORPUS) as fh:
        return [next(fh).strip() for _ in range(n)]


def _small_cfg(**kw):
    return GRITConfig(d_h=64, layers=3, heads=4, d_p=32, pred_layers=2,
                      pred_heads=4, **kw)


def _batch_dict():
    feat = CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")
    return collate_fn(_smiles(16), p_recipe_b=0.0, mode="RIGR")


# --------------------------------------------------------------------------- #
def test_jepa_construction_and_param_count():
    """Full-spec GRITJEPA (d_h 720 / L 10 / H 10, predictor d_p 384 / L 3 /
    H 8) instantiates; online encoder param count matches the P0 number
    (58,261,690); target is an exact copy with requires_grad=False."""
    model = GRITJEPA(GRITConfig())            # defaults == approved spec
    n_enc = sum(p.numel() for p in model.encoder.parameters())
    assert n_enc == 58_261_690, n_enc
    n_tgt = sum(p.numel() for p in model.target_encoder.parameters())
    assert n_tgt == n_enc
    assert all(not p.requires_grad for p in model.target_encoder.parameters())
    assert model.predictor.cfg.d_p == 384
    assert len(model.predictor.layers) == 3
    assert model.predictor.layers[0].num_heads == 8
    # online + predictor trainable, target frozen
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    n_pred = sum(p.numel() for p in model.predictor.parameters())
    assert trainable == n_enc + n_pred
    # predictor head divisibility contract
    with pytest.raises(ValueError):
        GRITConfig(d_p=384, pred_heads=10)     # 38.4 non-integer
        GRITJEPA(GRITConfig(d_p=384, pred_heads=10))


def test_forward_backward_fp32_cpu():
    """One CPU batch fwd+bwd fp32: loss finite; grads on online encoder +
    predictor; target encoder grads are None (frozen)."""
    torch.manual_seed(0)
    model = GRITJEPA(_small_cfg())
    model.refresh_param_cache()
    batch = _batch_dict()
    loss, parts = model(batch, lambda_atom=1.0, lambda_sub=1.0)
    assert torch.isfinite(loss), loss
    assert loss.item() > 0
    assert torch.isfinite(parts["L_sub"]) and torch.isfinite(parts["L_atom"])
    assert parts["target_rep"].shape[1] == 64
    loss.backward()

    # predictor: ALL params get finite grads except the structurally-dead
    # final-layer edge stream (O_e, batch_norm1_e) — the predictor forward
    # consumes node states only (same P0 gotcha as the encoder)
    pd = model.cfg.pred_layers - 1
    pred_dead = {f"layers.{pd}.O_e.weight", f"layers.{pd}.O_e.bias",
                 f"layers.{pd}.batch_norm1_e.weight",
                 f"layers.{pd}.batch_norm1_e.bias"}
    for n, p in model.predictor.named_parameters():
        if n in pred_dead:
            continue
        assert p.grad is not None, f"predictor.{n} grad None"
        assert torch.isfinite(p.grad).all(), f"predictor.{n} grad NaN"

    # online encoder: finite grads except the structurally-dead final-layer
    # edge stream (P0 gotcha — mask per STATUS.md)
    dead = {f"layers.{model.cfg.layers - 1}.O_e.weight",
            f"layers.{model.cfg.layers - 1}.O_e.bias",
            f"layers.{model.cfg.layers - 1}.batch_norm1_e.weight",
            f"layers.{model.cfg.layers - 1}.batch_norm1_e.bias"}
    bad = [n for n, p in model.encoder.named_parameters()
           if n not in dead and (p.grad is None or not torch.isfinite(p.grad).all())]
    assert not bad, f"online encoder no/NaN grads: {bad}"

    # target encoder: frozen
    for n, p in model.target_encoder.named_parameters():
        assert p.grad is None, f"target param {n} received a grad"


def test_target_encoder_is_eval_and_no_grad():
    torch.manual_seed(0)
    model = GRITJEPA(_small_cfg())
    assert not model.target_encoder.training
    batch = _batch_dict()
    before = [p.detach().clone() for p in model.target_encoder.parameters()]
    with torch.no_grad():
        h = model.encode_target_full(batch["full_obj"])
    assert h.shape == (batch["full_obj"].V.shape[0], 64)
    for a, b in zip(before, model.target_encoder.parameters()):
        assert torch.equal(a, b.detach())


def test_ema_update_moves_params():
    model = GRITJEPA(_small_cfg())
    model.refresh_param_cache()
    tgt_params = list(model.target_encoder.parameters())
    onl_params = list(model.encoder.parameters())
    tgt0 = [p.detach().clone() for p in tgt_params]
    # perturb online so the EMA target must move
    with torch.no_grad():
        for p in onl_params:
            p.add_(torch.randn_like(p))
    model.ema(0.9)
    n_moved = 0
    for a, onl, p in zip(tgt0, onl_params, tgt_params):
        expect = 0.9 * a + 0.1 * onl.detach()
        assert torch.allclose(p.detach(), expect, atol=1e-6), \
            "EMA update mismatch"
        if not torch.equal(a, p.detach()):
            n_moved += 1
    assert n_moved == len(tgt_params), "EMA moved only a subset of target params"
    # tau = 1.0 freezes the target exactly
    tgt1 = [p.detach().clone() for p in tgt_params]
    with torch.no_grad():
        for p in onl_params:
            p.add_(torch.randn_like(p))
    model.ema(1.0)
    for a, p in zip(tgt1, tgt_params):
        assert torch.equal(a, p.detach())


def test_ema_copies_bn_buffers():
    """GRIT has BatchNorm (the D-MPNN reference did not): the EMA must move
    the target's float running buffers (running_mean/var) with tau, and copy
    num_batches_tracked. Online encoder in TRAIN mode updates its running
    stats on forward; the frozen eval() target only changes via ema()."""
    torch.manual_seed(0)
    model = GRITJEPA(_small_cfg())
    model.refresh_param_cache()
    batch = _batch_dict()
    # one train-mode online forward -> online BN running stats move
    rb_key = "layers.0.batch_norm1_h.running_mean"
    tgt_rb = dict(model.target_encoder.named_buffers())[rb_key].clone()
    onl_rb = dict(model.encoder.named_buffers())[rb_key].clone()
    model.train()
    with torch.no_grad():
        model.encode_context(batch["ctxa_obj"])
    onl_rb2 = dict(model.encoder.named_buffers())[rb_key]
    assert not torch.allclose(onl_rb, onl_rb2), "online BN running stats did not move"
    tgt_rb_after_fwd = dict(model.target_encoder.named_buffers())[rb_key]
    assert torch.allclose(tgt_rb, tgt_rb_after_fwd), "target BN stats moved on forward"
    model.ema(0.0)          # tau=0 -> target = online, exactly
    tgt_rb2 = dict(model.target_encoder.named_buffers())[rb_key]
    assert torch.allclose(tgt_rb2, onl_rb2), "ema(0) did not copy running_mean"
    nbt_t = dict(model.target_encoder.named_buffers())["layers.0.batch_norm1_h.num_batches_tracked"]
    nbt_o = dict(model.encoder.named_buffers())["layers.0.batch_norm1_h.num_batches_tracked"]
    assert torch.equal(nbt_t, nbt_o), "num_batches_tracked not copied"


def test_schedules_verbatim():
    # linear tau schedule 0.995 -> 1.0
    assert linear_schedule(0, 500, 0.995, 1.0) == 0.995
    assert linear_schedule(499, 500, 0.995, 1.0) == pytest.approx(1.0)
    assert linear_schedule(250, 501, 0.995, 1.0) == pytest.approx(0.995 + 0.5 * 0.005)
    # cosine with warmup
    assert cosine_lr(0, 1000, 1e-3, 100) == pytest.approx(1e-5)
    assert cosine_lr(99, 1000, 1e-3, 100) == pytest.approx(1e-3)
    assert cosine_lr(1000, 1000, 1e-3, 100) == pytest.approx(0.0, abs=1e-9)


def test_shuffle_targets_changes_loss():
    torch.manual_seed(0)
    model = GRITJEPA(_small_cfg())
    model.eval()      # dropout off: only the permutation should move the loss
    batch = _batch_dict()
    gen = torch.Generator().manual_seed(7)
    with torch.no_grad():
        loss_a, _ = model(batch, shuffle_targets=False)
        loss_b, _ = model(batch, shuffle_targets=True, generator=gen)
    assert torch.isfinite(loss_a) and torch.isfinite(loss_b)
    assert not torch.allclose(loss_a, loss_b, atol=1e-6), \
        f"shuffle-targets did not change the loss ({loss_a} == {loss_b})"


def test_state_dict_roundtrip_strict():
    torch.manual_seed(0)
    m1 = GRITJEPA(_small_cfg())
    m2 = GRITJEPA(_small_cfg())
    m2.load_state_dict(m1.state_dict(), strict=True)
    for a, b in zip(m1.state_dict().values(), m2.state_dict().values()):
        assert torch.equal(a, b)
    # after a load, refresh_param_cache rebinds the EMA hot lists
    m2.refresh_param_cache()
    assert [id(p) for p in m2._online_params] == \
        [id(p) for p in m2.encoder.parameters()]
    p0 = m2.target_encoder.node_enc.weight.detach().clone()
    with torch.no_grad():
        m2.encoder.node_enc.weight.add_(1.0)
    m2.ema(0.0)
    assert torch.allclose(m2.target_encoder.node_enc.weight.detach(),
                          m2.encoder.node_enc.weight.detach())


def test_encoder_contract_atom_rows_align_with_targets():
    """s_ctx rows == ctx atom rows (virtual node stripped) — the JEPA path
    indexes h_full[tgt_idx] with FULL-graph atom indices and pools ctx
    features with ctx.batch; shapes must align exactly."""
    torch.manual_seed(0)
    model = GRITJEPA(_small_cfg())
    model.eval()
    batch = _batch_dict()
    full, ctx_a = batch["full_obj"], batch["ctxa_obj"]
    with torch.no_grad():
        h_full = model.encode_target_full(full)
        s_a = model.encode_context(ctx_a)
    assert h_full.shape == (full.V.shape[0], 64)
    assert s_a.shape == (ctx_a.V.shape[0], 64)
    assert int(batch["tgt_a"].max()) < h_full.shape[0]
    g_feat = model.encoder.pool(s_a, ctx_a.batch)
    G = int(batch["n_graphs"])
    assert g_feat.shape == (G, 64)
    assert torch.isfinite(g_feat).all()


def test_train_cli_parses_arch_grit():
    from gritjepa2d.train import build_parser, apply_smoke_preset
    ap = build_parser()
    args = ap.parse_args(["--arch", "grit"])
    assert args.arch == "grit"
    assert args.dtype == "fp16"
    args = apply_smoke_preset(ap.parse_args(["--arch", "grit", "--smoke"]))
    assert args.steps == 500 and args.batch_size == 256
    assert args.ckpt_every == 250 and args.metric_every == 100
    assert args.dtype == "fp16" and args.p_recipe_b == 0.0
    assert args.ledger is True
    with pytest.raises(SystemExit):
        ap.parse_args(["--arch", "dmppn"])
