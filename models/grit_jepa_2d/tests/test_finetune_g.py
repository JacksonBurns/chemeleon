# Copyright (c) 2026 Jackson Burns. MIT license.
"""CPU-safe pytest for the GRIT-JEPA 2D P5 fine-tune harness.

Port of models/atomjepa_2d/tests/test_finetune.py (phase C) with the backbone
swapped: the GATE is strict state_dict identity — every ``encoder_step<N>.pt``
(a bare GRITEncoder state_dict, models/grit_jepa_2d/gritjepa2d/train.py::
save_encoder) loads into ``GRITMPNN`` with ``strict=True`` and round-trips
bit-identically, synthetic (tmp tiny spec) and REAL (encoder_step100000.pt,
READ-ONLY, in a subprocess probe for the 4 GB cgroup — established
test_bio_g pattern).

Run:  CUDA_VISIBLE_DEVICES="" conda run -n chemeleon --no-capture-output \
      python -m pytest -q tests/test_finetune_g.py -p no:cacheprovider
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

torch.set_num_threads(4)

MODELS_DIR = Path(__file__).resolve().parent.parent      # models/grit_jepa_2d
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(MODELS_DIR.parent / "atomjepa_2d"))

TRAIN_SMILES = Path("/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles")
GRIT_PRETRAIN = Path("/home/jackson/chemeleon-working/models/grit_jepa_2d/"
                     "output/pretrain_grit_joint")
EN100 = GRIT_PRETRAIN / "encoder_step100000.pt"

needs_corpus = pytest.mark.skipif(not TRAIN_SMILES.exists(),
                                  reason="corpus on the NVMe drive")
needs_en100 = pytest.mark.skipif(not EN100.exists(),
                                 reason="GRIT P3 ckpt dir not present")


def _tiny_cfg(**over):
    base = dict(d_v=52, d_e=2, d_h=32, depth=2, heads=4, dropout=0.0,
                attn_dropout=0.0, gate_dropout=0.0)
    base.update(over)
    return base


# ------------------------------------------------------- registry / class ---
def test_gritmpnn_registered_in_local_registry():
    from chemprop_ext_g import GRITMPNN, MessagePassingRegistryG
    from chemprop.nn import MessagePassing
    assert MessagePassingRegistryG["grit"] is GRITMPNN
    assert issubclass(GRITMPNN, MessagePassing)
    from gritjepa2d.grit import GRITEncoder
    assert issubclass(GRITMPNN, GRITEncoder)  # state_dict identity mechanism


def test_gritmpnn_defaults_are_spec_shape():
    from chemprop_ext_g import GRITMPNN
    mp = GRITMPNN()
    assert mp.cfg.d_v == 52 and mp.cfg.d_e == 2
    assert mp.cfg.d_h == 720
    assert mp.cfg.layers == 10
    assert mp.cfg.heads == 10
    assert mp.output_dim == 720
    assert mp.hparams["cls"] is GRITMPNN
    assert mp.hparams["depth"] == 10
    # node_enc maps RIGR atom feats -> d_h; 10 transformer blocks
    assert tuple(mp.node_enc.weight.shape) == (720, 52)
    assert len(mp.layers) == 10


def test_gritmpnn_ctor_maps_chemprop_knobs_to_gritconfig():
    from chemprop_ext_g import GRITMPNN
    mp = GRITMPNN(d_h=64, depth=3, heads=8, dropout=0.2, rrwp=False,
                  virtual_node=False)
    assert mp.cfg.d_h == 64 and mp.cfg.layers == 3 and mp.cfg.heads == 8
    assert mp.cfg.dropout == 0.2
    assert mp.cfg.rrwp is False and mp.cfg.virtual_node is False
    with pytest.raises(TypeError):
        GRITMPNN(not_a_config_field=1)


def test_gritmpnn_rejects_vd():
    from chemprop_ext_g import GRITMPNN
    from chemprop.data import BatchMolGraph
    from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer
    bmg = CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")(["CCO"])
    mp = GRITMPNN(**_tiny_cfg())
    with pytest.raises(NotImplementedError):
        mp(bmg, torch.zeros(bmg.V.shape[0], 3))


# ---------------------------------------------- state_dict identity (GATE) ---
def test_strict_state_dict_roundtrip_synthetic_grit_ckpt(tmp_path):
    """A tiny synthetic encoder_step7.pt (same save_encoder convention:
    bare GRITEncoder state_dict) loads STRICT and round-trips identically."""
    from chemprop_ext_g import GRITMPNN, load_encoder_g
    from gritjepa2d.grit import GRITEncoder
    from gritjepa2d.config import GRITConfig

    torch.manual_seed(0)
    enc = GRITEncoder(cfg=GRITConfig(d_h=64, layers=2, heads=4,
                                     gate_dropout=0.0))
    ck = tmp_path / "encoder_step7.pt"
    torch.save({k: v.cpu().clone()
                for k, v in enc.state_dict().items()}, ck)

    sd = torch.load(ck, map_location="cpu", weights_only=True)
    mp = load_encoder_g(sd, d_h=64, depth=2, heads=4)
    msd = mp.state_dict()
    assert set(msd.keys()) == set(sd.keys())
    for k in sd:
        assert torch.equal(msd[k], sd[k]), k
    mp2 = load_encoder_g(mp.state_dict(), d_h=64, depth=2, heads=4)
    assert torch.equal(mp2.node_enc.weight, mp.node_enc.weight)
    # dropout knobs are stateless: changing them keeps the key set identical
    mp3 = GRITMPNN(d_h=64, depth=2, heads=4, dropout=0.1, attn_dropout=0.1)
    assert set(mp3.state_dict().keys()) == set(sd.keys())
    mp3.load_state_dict(sd, strict=True)


@needs_en100
def test_strict_load_identity_real_encoder_step100000(tmp_path):
    """THE GATE (subprocess — 233 MB ckpt, clean process, RSS ~1.4 GB peak):
    encoder_step100000.pt loads strict=True into GRITMPNN with zero key
    remapping and re-exports bit-identically."""
    probe = tmp_path / "probe.py"
    probe.write_text(f"""
import sys, json, resource
sys.path.insert(0, {str(MODELS_DIR)!r})
sys.path.insert(0, {str(MODELS_DIR.parent / 'atomjepa_2d')!r})
import torch
torch.set_num_threads(4)
from chemprop_ext_g import GRITMPNN, load_encoder_g
sd = torch.load({str(EN100)!r}, map_location="cpu", weights_only=True)
mp = load_encoder_g(sd)
msd = mp.state_dict()
assert set(msd.keys()) == set(sd.keys()), (len(msd), len(sd))
ident = all(torch.equal(msd[k], sd[k]) for k in sd)
mp2 = GRITMPNN(dropout=0.1, attn_dropout=0.1)   # fine-tune dropout override
mp2.load_state_dict(sd, strict=True)            # dropout is stateless
print(json.dumps(dict(n_keys=len(sd), ident=ident,
                      out_dim=mp.output_dim,
                      peak_gb=round(resource.getrusage(
                          resource.RUSAGE_SELF).ru_maxrss / 1e6, 2))))
""")
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="4",
               MKL_NUM_THREADS="4", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, str(probe)], env=env,
                       capture_output=True, text=True, timeout=600)
    line = [l for l in r.stdout.splitlines() if l.startswith("{")]
    assert r.returncode == 0 and line, f"probe died: rc={r.returncode}\n{r.stderr[-2000:]}"
    d = json.loads(line[-1])
    assert d["n_keys"] == 332, d
    assert d["ident"], "encoder tensors != ckpt after strict load"
    assert d["out_dim"] == 720
    assert d["peak_gb"] < 4.0, f"probe RSS {d['peak_gb']} GB"


# ------------------------------------------------- huber / bce criterion ---
def test_huber_registered_in_chemprop_loss_registry():
    from chemprop.nn.metrics import LossFunctionRegistry
    from atomjepa_2d.chemprop_ext.losses import HuberLoss  # registers
    assert LossFunctionRegistry["huber"] is HuberLoss
    crit = HuberLoss()
    preds = torch.rand(4, 1)
    targets = torch.rand(4, 1)
    loss = crit(preds, targets)
    assert torch.isfinite(loss) and loss.ndim == 0
    ref = torch.nn.functional.huber_loss(preds, targets, delta=1.0)
    assert torch.allclose(loss, ref, atol=1e-6)


def test_bce_is_cls_criterion_native():
    from chemprop.nn import BinaryClassificationFFN
    head = BinaryClassificationFFN(n_tasks=1, input_dim=8)
    assert type(head.criterion).__name__ in ("BCELoss", "BCEWithLogits")


# --------------------------------------------------- datamodule (RIGR) -----
FIXTURE_SMILES = [
    "CCO", "c1ccccc1", "CC(=O)Oc1ccccc1C(=O)O", "C1CCCCC1", "c1ccc2ccccc2c1",
    "CC(N)C(=O)O", "CC(=O)NC1=CC=C(O)C=C1", "C1=CC=CC=C1N", "CCCO",
    "CC(C)C1=CC=CC=C1", "Oc1ccccc1", "CC(=O)O", "C(N)C(=O)O", "CN(C)C=O",
    "CC1=CC(=O)NC(=O)N1", "C1CCNCC1", "CC(=O)Oc1ccccc1", "c1ccncc1",
    "CC1CC(N)C(O)C(C)O1", "C(C(=O)O)N",
]


def test_rigr_datamodule_grit_forward_shapes(tmp_path):
    """32-mol corpus fixture through make_datasets + GRITMPNN -> MPNN forward:
    node feats [N, d_h], preds [G, 1] (the batch contract GRIT rides)."""
    from atomjepa_2d.chemprop_ext.datamodule import BenchmarkSplit, make_datasets
    from chemprop_ext_g import GRITMPNN
    from chemprop.models import MPNN
    from chemprop.nn import MeanAggregation, RegressionFFN
    from chemprop.nn.transforms import UnscaleTransform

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
    mp = GRITMPNN(**_tiny_cfg())
    head = RegressionFFN(n_tasks=1, input_dim=mp.output_dim, hidden_dim=16,
                         output_transform=UnscaleTransform.from_standard_scaler(scaler))
    model = MPNN(mp, MeanAggregation(), head)
    bmg, V_d, X_d, targets, w, lt, gt = next(iter(tr))
    assert bmg.V.shape[1] == 52 and bmg.E.shape[1] == 2   # RIGR dims
    node = mp(bmg)
    assert node.shape == (bmg.V.shape[0], mp.output_dim)  # [N, d_h] atom rows
    out = model(bmg, V_d, X_d)
    n_graphs = int(bmg.batch.max().item()) + 1
    assert out.shape == (n_graphs, 1)
    assert np.isfinite(out.detach().numpy()).all()


def test_carve_val_seeded():
    from atomjepa_2d.chemprop_ext.datamodule import carve_val
    a = carve_val(1000, seed=42)
    b = carve_val(1000, seed=42)
    c = carve_val(1000, seed=117)
    assert len(a) == 100
    assert sorted(a) == sorted(b)
    assert set(a) != set(c)


# ------------------------------------------------- param-group lr wiring ----
def test_param_groups_head_lr_is_10x_encoder_grit():
    """GRITMPNN under the phase-C JEPAMPNN LightningModule: two AdamW groups,
    head lr = 10x encoder lr, group 0 == message_passing params exactly."""
    from atomjepa_2d.chemprop_ext.datamodule import BenchmarkSplit, make_datasets
    from atomjepa_2d.chemprop_ext.finetune_model import JEPAMPNN
    from atomjepa_2d.chemprop_ext.losses import HuberLoss
    from chemprop_ext_g import GRITMPNN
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
    mp = GRITMPNN(**_tiny_cfg(d_h=32))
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
    assert abs(lrs[1] / lrs[0] - 10.0) < 1e-6
    g0_ids = {id(p) for p in opt.param_groups[0]["params"]}
    enc_ids = {id(p) for p in model.message_passing.parameters()}
    assert g0_ids == enc_ids


# ------------------------------------------------------------ ModelEMA -----
def test_model_ema_updates_and_applies_on_grit():
    from atomjepa_2d.chemprop_ext.ema import ModelEMA
    from chemprop_ext_g import GRITMPNN

    mp = GRITMPNN(**_tiny_cfg())
    ema = ModelEMA(decay=0.99)
    ema.on_fit_start(None, mp)
    with torch.no_grad():
        for p in mp.parameters():
            p.mul_(2.0)
    ema.on_train_batch_end(None, mp, None)
    w = mp.node_enc.weight.detach()
    s = ema._shadow["node_enc.weight"]
    # shadow = 0.99*old + 0.01*(2*old) = 1.01*old
    assert torch.allclose(s, 1.01 * (w / 2.0), atol=1e-6)
    ema._apply_ema(mp)
    assert torch.allclose(mp.node_enc.weight.detach(), s)
    ema._restore(mp)
    assert torch.allclose(mp.node_enc.weight.detach(), w)
    # checkpoint round-trip
    st = ema.state_dict()
    ema2 = ModelEMA()
    ema2.load_state_dict(st)
    assert torch.allclose(ema2._shadow["node_enc.weight"], s)


def test_encoder_freeze_callback_zeroes_grit_grads():
    from atomjepa_2d.chemprop_ext.finetune_model import EncoderFreezeCallback
    from chemprop_ext_g import GRITMPNN

    mp = GRITMPNN(**_tiny_cfg())
    mp.layers[0].O_h.weight.grad = torch.ones_like(mp.layers[0].O_h.weight)
    head_p = torch.ones(4, requires_grad=True)
    head_p.grad = torch.ones(4)

    class Head(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.p = head_p

    class M(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.message_passing = mp
            self.head = Head()

    class FT:
        current_epoch = 0

    cb = EncoderFreezeCallback(frozen_epochs=10)
    m = M()
    cb.on_before_optimizer_step(FT(), m, None)
    assert all(p.grad is None for p in mp.parameters())
    assert head_p.grad is not None      # head keeps its grads
    # unfrozen (epoch >= frozen_epochs): grads survive
    for p in mp.parameters():
        p.grad = torch.ones_like(p)
    FT.current_epoch = 10
    cb.on_before_optimizer_step(FT(), m, None)
    assert mp.layers[0].O_h.weight.grad is not None


# ------------------------------------------------------------- driver cli ---
def test_evaluate_g_canonical_lists_mirror_rf_fingerprint():
    import re
    rf = (MODELS_DIR.parent / "rf_fingerprint" / "evaluate.py").read_text()
    ev = (MODELS_DIR / "evaluate_g.py").read_text()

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


def test_train_finetune_g_cli_defaults_are_frozen_recipe():
    import train_finetune_g as tf
    a = tf.parse_args(["--benchmark", "tdcommons/dili"])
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


def test_evaluate_g_cli_defaults_match_train_finetune_g():
    import train_finetune_g as tf
    import evaluate_g as eg
    a = tf.parse_args(["--benchmark", "tdcommons/dili"])
    b = eg.parse_args([])
    for k in ("encoder_lr", "head_lr_mult", "weight_decay", "warmup_epochs",
              "frozen_encoder_epochs", "max_epochs", "patience", "min_delta",
              "grad_clip", "dropout", "ema_decay", "hidden_dim", "n_layers",
              "huber_delta", "batch_size", "val_frac"):
        assert getattr(a, k) == getattr(b, k), k
    assert b.impl == "pretrained"


def test_sweep_config_yaml_parses_and_frozen_transfer():
    """YAML parses, families present, and EVERY __default__ value equals the
    D-MPNN phase-C frozen recipe (verbatim transfer — the P5 provenance
    contract)."""
    import yaml
    cfg = yaml.safe_load((MODELS_DIR / "gritjepa2d_sweep_config.yaml").read_text())
    dmpnn = yaml.safe_load((MODELS_DIR.parent / "atomjepa_2d" /
                            "atomjepa2d_sweep_config.yaml").read_text())
    fam = cfg["families"]
    assert "provenance" in cfg
    for key in ("__default__", "cls", "reg", "molace-reg"):
        assert key in fam
    d = fam["__default__"]
    assert d["encoder_lr"] == pytest.approx(5e-5)
    assert d["head_lr_mult"] == 10.0
    assert d["ema_decay"] == 0.99
    dd = dmpnn["families"]["__default__"]
    assert d == dd, "frozen recipe drifted from the D-MPNN phase-C config"


def test_merge_overrides_precedence_sweep_g():
    sys.path.insert(0, str(MODELS_DIR / "scripts"))
    from run_finetune_sweep_g import merge_overrides, ckpt_slug
    pm = {"__default__": {"max_epochs": 50, "dropout": 0.1},
          "cls": {"dropout": 0.2},
          "tdcommons/dili": {"max_epochs": 30}}
    m = merge_overrides(pm, "cls", {"max_epochs": 99, "dropout": 0.0},
                        "tdcommons/dili")
    assert m["max_epochs"] == 30 and m["dropout"] == 0.2
    assert ckpt_slug("/x/encoder_step100000.pt") == "step100000"
    assert ckpt_slug("/x/encoder_step684000.pt") == "step684000"
    assert ckpt_slug("/x/latest.pt") == "latest"


def test_run_ckpt_axis_g_sh_dryrun(tmp_path, monkeypatch):
    """The P4 script: bash -n, ckpt auto-discovery, and a full DRY RUN
    (fake ckpt paths on disk -> sweep driver --dry-run prints the per-cell
    commands; nothing trains)."""
    sh = MODELS_DIR / "scripts" / "run_ckpt_axis_g.sh"
    r = subprocess.run(["bash", "-n", str(sh)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    fake = tmp_path / "ckpts"
    fake.mkdir()
    (fake / "encoder_step100000.pt").write_bytes(b"x")
    (fake / "encoder_step300000.pt").write_bytes(b"x")
    out = tmp_path / "axis"
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", CKPT_DIR=str(fake),
               OUTDIR=str(out), STEPS="100000 200000 300000")
    # inject --dry-run via a wrapper: sweep script forwards args, so run the
    # driver directly with the same list the script builds.
    r = subprocess.run(
        [sys.executable, str(MODELS_DIR / "scripts" / "run_finetune_sweep_g.py"),
         "--benchmark-set", "polaris", "--benchmarks", "tdcommons/dili",
         "--seeds", "42", "--impl", "pretrained",
         "--ckpts", str(fake / "encoder_step100000.pt"),
         str(fake / "encoder_step300000.pt"),
         "--out-dir", str(out), "--params-yaml",
         str(MODELS_DIR / "gritjepa2d_sweep_config.yaml"),
         "--max-epochs", "20", "--dry-run"],
        env=env, capture_output=True, text=True, timeout=600,
        cwd=str(MODELS_DIR))
    assert r.returncode == 0, r.stderr[-3000:]
    lines = [l for l in r.stdout.splitlines() if l.startswith("DRY:")]
    # 2 ckpts x 1 proxy x 1 seed = 2 DRY lines, one per ckpt sub-dir
    assert len(lines) == 2, r.stdout[-2000:]
    for slug in ("ckpt_step100000", "ckpt_step300000"):
        assert slug in "\n".join(lines)
        assert (out / slug).exists()
    # frozen family knobs appear in the command
    assert "--encoder-lr 5e-05" in lines[0]
    assert "--ema-decay 0.99" in lines[0]
    assert "--max-epochs 20" in lines[0]        # proxy fast-pass override
    assert "--frozen-encoder-epochs 10" in lines[0]


def test_per_seed_json_atomic_write(tmp_path):
    """MVC hardening: per_seed JSONs land via temp+rename — no .tmp residue,
    the final file parses."""
    import json
    import evaluate_g as eg
    ps = tmp_path / "per_seed"
    ps.mkdir()
    row = {"benchmark": "tdcommons/dili", "seed": 42, "metrics": {},
           "params": {}, "mode": "eval"}
    eg._atomic_write_json(ps / "tdcommons_dili__seed42.json", row)
    assert json.loads(
        (ps / "tdcommons_dili__seed42.json").read_text())["seed"] == 42
    assert not list(ps.glob("*.tmp*"))


def test_fit_one_end_to_end_cpu_tiny(tmp_path, monkeypatch):
    """ONE full cell through the driver: tiny-spec GRITMPNN strict-loaded
    from a synthetic encoder_step7.pt -> Lightning fit (2 epochs, patience 1)
    -> EMA -> val metrics -> per_seed JSON + ledger row. CPU, ~seconds."""
    import json
    import train_finetune_g as tf

    torch.manual_seed(0)
    from gritjepa2d.grit import GRITEncoder
    from gritjepa2d.config import GRITConfig
    enc = GRITEncoder(cfg=GRITConfig(d_h=32, layers=2, heads=4,
                                     gate_dropout=0.0))
    ck = tmp_path / "encoder_step7.pt"
    torch.save({k: v.cpu().clone()
                for k, v in enc.state_dict().items()}, ck)

    with open(TRAIN_SMILES) as f:
        smi = np.array([f.readline().strip() for _ in range(40)])
    y = np.random.RandomState(42).rand(40)

    def fake_load(name, seed):
        # benchmark_set=moleculeace -> local scoring (no polaris object needed)
        return None, (smi[:32], y[:32], smi[32:]), {
            "benchmark_set": "moleculeace", "smiles_col": "smiles",
            "target_col": "y", "is_cls": False,
            "test_y": y[32:], "cliff_mol": np.zeros(8, dtype=int)}
    monkeypatch.setattr(tf, "load_benchmark_data", fake_load)

    # ledger isolation: never append test rows to the tracked output/ledger
    monkeypatch.setenv("TM_LEDGER_DIR", str(tmp_path / "ledger"))
    import importlib
    importlib.reload(tf.result_ledger)

    args = tf.parse_args([
        "--benchmark", "tdcommons/fake", "--seed", "42",
        "--impl", "pretrained", "--ckpt", str(ck),
        "--d-h", "32", "--depth", "2", "--heads", "4",
        "--max-epochs", "2", "--warmup-epochs", "1",
        "--frozen-encoder-epochs", "1", "--patience", "1",
        "--batch-size", "4", "--num-workers", "0", "--out", str(tmp_path)])
    m = tf.fit_one(args)
    assert m["task"] == "regression"
    assert m["n_train"] + m["n_val"] == 32
    assert np.isfinite(m["val_mae"]) and m["val_mae"] >= 0
    assert m["best_val_loss"] is not None
    # main() writes the per_seed JSON atomically + ledger row
    assert tf.main(["--benchmark", "tdcommons/fake", "--seed", "42",
                    "--impl", "pretrained", "--ckpt", str(ck),
                    "--d-h", "32", "--depth", "2", "--heads", "4",
                    "--max-epochs", "1", "--warmup-epochs", "1",
                    "--frozen-encoder-epochs", "0", "--patience", "1",
                    "--batch-size", "4", "--num-workers", "0",
                    "--out", str(tmp_path), "--sweep-tag", "pytest"]) == 0
    row = json.loads((tmp_path / "per_seed" /
                      "tdcommons_fake__seed42.json").read_text())
    assert row["params"]["ckpt"] == str(ck)
    assert row["params"]["d_h"] == 720          # spec constant in params
    lr = (tmp_path / "ledger" / "runs.jsonl").read_text().strip().splitlines()
    assert json.loads(lr[-1])["extra"]["arch"] == "grit"
    # lightning ckpt for THIS cell deleted after scoring (disk discipline)
    assert not (tmp_path / "lightning_ckpts" / "tdcommons_fake__seed42").exists()
    assert not list((tmp_path / "lightning_ckpts").rglob("*.ckpt"))


def test_banned_import_stays_clean_for_new_tree():
    """The new harness files import no banned modules (the gritjepa2d/ gate
    covers the package; this covers the harness dirs)."""
    import re
    BANNED = re.compile(r"\b(torch_geometric|torch_scatter|torch_sparse|"
                        r"torch_cluster|opt_einsum|networkx|metis|graphgym)\b")
    IMP = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)")
    files = list((MODELS_DIR / "chemprop_ext_g").rglob("*.py")) + [
        MODELS_DIR / "train_finetune_g.py", MODELS_DIR / "evaluate_g.py",
        MODELS_DIR / "scripts" / "run_finetune_sweep_g.py"]
    offenders = []
    for f in files:
        for i, line in enumerate(f.read_text().splitlines(), 1):
            m = IMP.match(line)
            if m and BANNED.search(m.group(1)):
                offenders.append(f"{f.name}:{i}: {line.strip()}")
    assert not offenders, "\n".join(offenders)
