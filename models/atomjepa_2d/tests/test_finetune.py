# Copyright (c) 2026 Jackson Burns. MIT license.
"""CPU-safe pytest for the Atom-JEPA 2D phase-C chemprop fine-tune modules.

Run:  conda run -n chemeleon --no-capture-output python -m pytest -q tests/test_finetune.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import torch

MODELS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MODELS_DIR))

SMOKE_CKPT = MODELS_DIR / "output" / "smoke_b" / "encoder_step500.pt"
TRAIN_SMILES = Path("/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles")


# ------------------------------------------------------- registry / class ---
def test_jepamp_registered_in_local_registry():
    from atomjepa_2d.chemprop_ext.mpnn_jepa import (JEPAMP,
                                                    MessagePassingRegistry)
    assert MessagePassingRegistry["jepa"] is JEPAMP
    assert hasattr(MessagePassingRegistry, "register")  # public register() API


def test_jepamp_defaults_are_rigr_chemeleon_shape():
    from atomjepa_2d.chemprop_ext.mpnn_jepa import JEPAMP
    mp = JEPAMP()
    assert mp.hparams["d_v"] == 52
    assert mp.hparams["d_e"] == 2
    assert mp.hparams["d_h"] == 2048
    assert mp.hparams["depth"] == 6
    assert mp.hparams["bias"] is False
    # W_i in_features = d_v + d_e (RIGR bond feats concatenated per direction)
    assert mp.W_i.in_features == 54
    assert mp.output_dim == 2048
    from chemprop.nn import BondMessagePassing
    assert isinstance(mp, BondMessagePassing)


def test_hstate_dict_roundtrip_strict_from_smoke_ckpt():
    from atomjepa_2d.chemprop_ext.mpnn_jepa import load_encoder
    sd = torch.load(SMOKE_CKPT, map_location="cpu", weights_only=True)
    mp = load_encoder(sd)
    # re-exported state dict must equal the file (pure encoder, no extras)
    assert set(mp.state_dict().keys()) == set(sd.keys())
    for k in sd:
        assert torch.equal(mp.state_dict()[k], sd[k]), k
    mp2 = load_encoder(mp.state_dict())
    assert torch.equal(mp2.W_h.weight, mp.W_h.weight)


def test_huber_registered_in_chemprop_loss_registry():
    from chemprop.nn.metrics import LossFunctionRegistry
    from atomjepa_2d.chemprop_ext.losses import HuberLoss  # import registers
    assert LossFunctionRegistry["huber"] is HuberLoss
    crit = HuberLoss()
    preds = torch.rand(4, 1)
    targets = torch.rand(4, 1)
    loss = crit(preds, targets)
    assert torch.isfinite(loss) and loss.ndim == 0
    ref = torch.nn.functional.huber_loss(preds, targets, delta=1.0)
    assert torch.allclose(loss, ref, atol=1e-6)


# --------------------------------------------------- datamodule integration ---
FIXTURE_SMILES = [
    "CCO", "c1ccccc1", "CC(=O)Oc1ccccc1C(=O)O", "C1CCCCC1", "c1ccc2ccccc2c1",
    "CC(N)C(=O)O", "CC(=O)NC1=CC=C(O)C=C1", "C1=CC=CC=C1N", "CCCO",
    "CC(C)C1=CC=CC=C1", "Oc1ccccc1", "CC(=O)O", "C(N)C(=O)O", "CN(C)C=O",
    "CC1=CC(=O)NC(=O)N1", "C1CCNCC1", "CC(=O)Oc1ccccc1", "c1ccncc1",
    "CC1CC(N)C(O)C(C)O1", "C(C(=O)O)N",
]


def test_rigr_cuik_dataset_yields_batch_graphs():
    from chemprop.data import (CuikmolmakerDataset, LazyMoleculeDatapoint,
                               build_dataloader)
    from atomjepa_2d.chemprop_ext.datamodule import rigr_featurizer
    ds = CuikmolmakerDataset(
        [LazyMoleculeDatapoint(s, y=np.array([float(i % 3)]))
         for i, s in enumerate(FIXTURE_SMILES)],
        rigr_featurizer())
    dl = build_dataloader(ds, batch_size=8, num_workers=0, shuffle=False)
    bmg, V_d, X_d, Y, w, lt, gt = next(iter(dl))
    assert bmg.V.shape[1] == 52          # RIGR atom features
    assert bmg.E.shape[1] == 2           # RIGR bond features
    assert bmg.edge_index.shape[0] == 2
    assert bmg.edge_index.shape[1] == bmg.E.shape[0]
    assert int(bmg.batch.max()) + 1 == 8
    assert Y.shape == (8, 1)
    assert len(bmg) == 8


def test_rigr_datamodule_integration_32_mol_corpus_fixture():
    """32-mol fixture from the real corpus through make_datasets + a model
    forward (the task-spec RIGR datamodule integration test)."""
    from atomjepa_2d.chemprop_ext.datamodule import BenchmarkSplit, make_datasets
    with open(TRAIN_SMILES) as f:
        smis = [f.readline().strip() for _ in range(32)]
    rng = np.random.RandomState(42)
    y = rng.rand(32)
    sp = BenchmarkSplit(train_smiles=np.array(smis[:20]), y_train=y[:20],
                        val_smiles=np.array(smis[20:26]), y_val=y[20:26],
                        test_smiles=np.array(smis[26:32]), y_test=None,
                        test_keep=np.ones(6, bool), is_cls=False)
    tr, va, te, scaler = make_datasets(sp, batch_size=8, num_workers=0, seed=42)
    n_seen = sum(b[3].shape[0] for b in tr)
    assert n_seen == 20
    from atomjepa_2d.chemprop_ext.mpnn_jepa import JEPAMP
    from chemprop.models import MPNN
    from chemprop.nn import MeanAggregation, RegressionFFN
    from chemprop.nn.transforms import UnscaleTransform
    mp = JEPAMP(d_v=52, d_e=2, d_h=32, depth=2, bias=False)  # tiny, CPU-fast
    head = RegressionFFN(n_tasks=1, input_dim=mp.output_dim, hidden_dim=16,
                         output_transform=UnscaleTransform.from_standard_scaler(scaler))
    model = MPNN(mp, MeanAggregation(), head)
    bmg, V_d, X_d, targets, w, lt, gt = next(iter(tr))
    out = model(bmg, V_d, X_d)
    n_graphs = int(bmg.batch.max().item()) + 1
    assert out.shape == (n_graphs, 1)
    # inverse transform: preds are in RAW label units (scaler applied)
    raw = model(bmg, V_d, X_d)
    assert np.isfinite(raw.detach().numpy()).all()


def test_carve_val_seeded():
    from atomjepa_2d.chemprop_ext.datamodule import carve_val
    a = carve_val(1000, seed=42)
    b = carve_val(1000, seed=42)
    c = carve_val(1000, seed=117)
    assert len(a) == 100
    assert sorted(a) == sorted(b)
    assert set(a) != set(c)


# ------------------------------------------------- param-group lr wiring ----
def test_param_groups_head_lr_is_10x_encoder():
    """Tiny fake: configure_optimizers must emit two AdamW groups with the
    1x / 10x lr split (paper H.1.4) — no GPU, no dataloader needed beyond a
    minimal trainer trick using a real tiny model."""
    from atomjepa_2d.chemprop_ext.datamodule import BenchmarkSplit, make_datasets
    from atomjepa_2d.chemprop_ext.finetune_model import JEPAMPNN
    from atomjepa_2d.chemprop_ext.mpnn_jepa import JEPAMP
    from atomjepa_2d.chemprop_ext.losses import HuberLoss
    from chemprop.nn import MeanAggregation, RegressionFFN
    from chemprop.nn.metrics import MAE
    from chemprop.nn.transforms import UnscaleTransform
    from lightning.pytorch import Trainer

    rng = np.random.RandomState(0)
    y = rng.rand(16)
    sp = BenchmarkSplit(train_smiles=np.array(FIXTURE_SMILES[:10]), y_train=y[:10],
                        val_smiles=np.array(FIXTURE_SMILES[10:13]), y_val=y[10:13],
                        test_smiles=np.array(FIXTURE_SMILES[13:16]), y_test=None,
                        test_keep=np.ones(3, bool), is_cls=False)
    tr, va, te, scaler = make_datasets(sp, batch_size=4, num_workers=0, seed=42)
    mp = JEPAMP(d_v=52, d_e=2, d_h=32, depth=2, bias=False)
    head = RegressionFFN(n_tasks=1, input_dim=mp.output_dim, hidden_dim=8,
                         criterion=HuberLoss(),
                         output_transform=UnscaleTransform.from_standard_scaler(scaler))
    model = JEPAMPNN(mp, MeanAggregation(), head, metrics=[MAE()],
                     encoder_lr=5e-5, head_lr_mult=10.0, warmup_epochs=2)
    trainer = Trainer(max_epochs=3, accelerator="cpu", logger=False,
                      enable_progress_bar=False, enable_checkpointing=False,
                      num_sanity_val_steps=0, limit_train_batches=2,
                      limit_val_batches=1)
    trainer.fit(model, tr, va)
    opt = trainer.optimizers[0]
    assert len(opt.param_groups) == 2
    lrs = sorted(g["lr"] for g in opt.param_groups)
    # at step 0 warmup scales both groups by the same lambda ratio
    assert abs(lrs[1] / lrs[0] - 10.0) < 1e-6
    # group 0 = encoder (contains W_i), group 1 = predictor head
    enc_names = {n for n, _ in model.message_passing.named_parameters()}
    g0_ids = {id(p) for p in opt.param_groups[0]["params"]}
    enc_ids = {id(p) for p in model.message_passing.parameters()}
    assert g0_ids == enc_ids


# ------------------------------------------------------------ ModelEMA -----
def test_model_ema_updates_and_applies():
    from atomjepa_2d.chemprop_ext.ema import ModelEMA
    from torch import nn

    m = nn.Linear(2, 1)
    with torch.no_grad():
        m.weight.fill_(1.0)
    ema = ModelEMA(decay=0.99)
    ema.on_fit_start(None, m)
    with torch.no_grad():
        m.weight.fill_(2.0)
    ema.on_train_batch_end(None, m, None)
    s = ema._shadow["weight"]
    assert torch.allclose(s, torch.full_like(s, 1.01))
    ema._apply_ema(m)
    assert torch.allclose(m.weight.detach().float(), s)
    ema._restore(m)
    assert torch.allclose(m.weight.detach(), torch.full((1, 2), 2.0))
    # checkpoint round-trip
    st = ema.state_dict()
    ema2 = ModelEMA()
    ema2.load_state_dict(st)
    assert torch.allclose(ema2._shadow["weight"], s)


def test_encoder_freeze_callback_zeroes_grads():
    from atomjepa_2d.chemprop_ext.finetune_model import EncoderFreezeCallback

    enc_param = torch.ones(2, requires_grad=True)
    enc_param.grad = torch.ones(2)

    class FakeMP(torch.nn.Module):
        def parameters(self):
            return iter([enc_param])

    class FakeTrainer:
        current_epoch = 0

    class M(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.message_passing = FakeMP()

    cb = EncoderFreezeCallback(frozen_epochs=10)
    cb.on_before_optimizer_step(FakeTrainer(), M(), None)
    assert enc_param.grad is None
    # unfrozen (epoch >= frozen_epochs): grads survive
    enc_param.grad = torch.ones(2)
    FakeTrainer.current_epoch = 10
    cb.on_before_optimizer_step(FakeTrainer(), M(), None)
    assert enc_param.grad is not None


# ------------------------------------------------------------- driver cli ---
def test_evaluate_canonical_lists_mirror_rf_fingerprint():
    import re
    rf = (MODELS_DIR.parent / "rf_fingerprint" / "evaluate.py").read_text()
    ev = (MODELS_DIR / "evaluate.py").read_text()

    def grab(text, start_marker, end_marker):
        s = text.index(start_marker)
        e = text.index(end_marker, s)
        return re.findall(r'"([^"]+)"', text[s:e])

    rf_pol = grab(rf, "polaris_benchmarks = (", "moleculeace_benchmarks = (")
    rf_mol = grab(rf, "moleculeace_benchmarks = (", "for random_seed in")
    our_pol = grab(ev, "POLARIS_BENCHMARKS = (", "MOLECULEACE_BENCHMARKS = (")
    our_mol = grab(ev, "MOLECULEACE_BENCHMARKS = (", "def parse_args")
    assert rf_pol == our_pol and len(our_pol) == 28
    assert rf_mol == our_mol and len(our_mol) == 30


def test_train_finetune_cli_defaults_are_frozen_recipe():
    from train_finetune import parse_args
    a = parse_args(["--benchmark", "tdcommons/dili"])
    assert a.encoder_lr == 5e-5
    assert a.head_lr_mult == 10.0
    assert a.warmup_epochs == 10
    assert a.frozen_encoder_epochs == 10
    assert a.max_epochs == 50
    assert a.patience == 10 and a.min_delta == 0.0
    assert a.grad_clip == 10.0
    assert a.dropout == 0.1
    assert a.ema_decay == 0.99
    assert a.val_frac == 0.10
    assert a.seed == 42 and a.impl == "pretrained"


def test_sweep_config_yaml_parses_and_families_present(tmp_path):
    import yaml
    cfg = yaml.safe_load((MODELS_DIR / "atomjepa2d_sweep_config.yaml").read_text())
    fam = cfg["families"]
    assert "provenance" in cfg
    for key in ("__default__", "cls", "reg", "molace-reg"):
        assert key in fam
    d = fam["__default__"]
    assert d["encoder_lr"] == pytest.approx(5e-5)
    assert d["head_lr_mult"] == 10.0
    assert d["ema_decay"] == 0.99


def test_merge_overrides_precedence():
    from scripts.run_finetune_sweep import merge_overrides
    pm = {"__default__": {"max_epochs": 50, "dropout": 0.1},
          "cls": {"dropout": 0.2},
          "tdcommons/dili": {"max_epochs": 30}}
    m = merge_overrides(pm, "cls", {"max_epochs": 99, "dropout": 0.0}, "tdcommons/dili")
    assert m["max_epochs"] == 30 and m["dropout"] == 0.2
