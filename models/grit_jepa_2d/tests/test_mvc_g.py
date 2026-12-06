# Copyright (c) 2026 Jackson Burns. MIT license.
"""CPU tests for mvc_finetune_g.py (GRIT MVC driver).

Zero GPU (CUDA_VISIBLE_DEVICES=""), bounded memory (launch via
systemd-run --scope -p MemoryMax=12G). The real-ckpt strict-load probe
uses encoder_step500000.pt (233 MB) in a subprocess pattern mirroring
test_finetune_g.py's identity gate.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch

MODELS = Path(__file__).resolve().parent.parent          # models/grit_jepa_2d
DRIVER = MODELS / "scripts" / "mvc_finetune_g.py"
STUDY = Path.home() / "src/model-validation-central/studies/atomjepa2dbio"
CKPT500 = Path.home() / ("chemeleon-working/models/grit_jepa_2d/output/"
                         "pretrain_grit_joint/encoder_step500000.pt")


def _run(args, timeout=300):
    env = {"CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": "2",
           "MG_NUM_WORKERS": "0", "PATH": "/usr/bin:/bin:/usr/local/bin",
           "HOME": str(Path.home()),
           "PYTHONPATH": ""}
    return subprocess.run(
        [sys.executable, str(DRIVER), *args],
        capture_output=True, text=True, env=env, timeout=timeout)


# ------------------------------------------------------------------ data ---
def test_load_split_st_parity_with_bio_arm():
    """Same cell as the bio arm: identical split sizes (protocol parity)."""
    sys.path.insert(0, str(MODELS / "scripts"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("mfg", DRIVER)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    tr, va, te, tg = m.load_split(STUDY, "biogen", "st", "LOG_SOL", 0, 0)
    assert tg == ["LOG_SOL"]
    assert (len(tr), len(va), len(te)) == (1235, 266, 672)   # bio-suite r0f0


def test_load_split_mt_targets():
    sys.path.insert(0, str(MODELS / "scripts"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("mfg2", DRIVER)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    tr, va, te, tg = m.load_split(STUDY, "biogen", "mt", "metabolism", 0, 0)
    assert set(tg) == {"LOG_HLM", "LOG_RLM"}
    assert len(tr) > 0 and len(te) > 0


def test_fold_seed_protocol():
    sys.path.insert(0, str(MODELS / "scripts"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("mfg3", DRIVER)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.fold_seed(0, 0) == 0xF00D
    assert m.fold_seed(4, 4) == 0xF00D + 404
    # parity: the bio suite logged seed 61453 for r0f0 (0xF00D=61453)
    assert m.fold_seed(0, 0) == 61453


# ------------------------------------------------------------------ model ---
def test_strict_load_real_ckpt_subprocess(tmp_path):
    """THE gate: real 233 MB step500000 ckpt strict-loads into GRITMPNN
    built with the driver's overrides (dropout 0.1). Subprocess isolates
    RSS (4 GB cgroup pattern of test_finetune_g)."""
    if not CKPT500.exists():
        pytest.skip(f"no probe ckpt at {CKPT500}")
    probe = tmp_path / "probe.py"
    probe.write_text(f"""
import sys, warnings, torch
warnings.filterwarnings("ignore")
from pathlib import Path
MD = Path({str(MODELS)!r})
sys.path.insert(0, str(MD)); sys.path.insert(0, str(MD / "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location("mfg", {str(DRIVER)!r})
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
from chemprop_ext_g import GRITMPNN, GRITMPNN_DEFAULTS
ov = dict(GRITMPNN_DEFAULTS); ov["dropout"] = 0.1; ov["attn_dropout"] = 0.1
mp = GRITMPNN(**ov)
sd = torch.load({str(CKPT500)!r}, map_location="cpu", weights_only=True)
mp.load_state_dict(sd, strict=True)
assert mp.output_dim == 720
rt = GRITMPNN(**ov)
rt.load_state_dict(mp.state_dict(), strict=True)
import resource
print("OK", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6, 2))
""")
    r = subprocess.run([sys.executable, str(probe)],
                       capture_output=True, text=True,
                       env={"CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": "2",
                            "PATH": "/usr/bin:/bin:/usr/local/bin",
                            "HOME": str(Path.home())},
                       timeout=180)
    assert r.returncode == 0, r.stderr[-800:]
    out = r.stdout.strip().splitlines()[-1]
    assert out.startswith("OK")
    rss = float(out.split()[1])
    assert rss < 4.0, f"peak RSS {rss} GB exceeds 4 GB cap"


def test_build_model_st_head_dims(tmp_path):
    """n_tasks=1 -> Huber criterion, head input_dim == encoder output 720."""
    sys.path.insert(0, str(MODELS / "scripts"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("mfg4", DRIVER)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    class A:
        ckpt = str(CKPT500)
        dropout = 0.1
        hidden_dim = 256
        n_layers = 1
        huber_delta = 1.0
        kendall_init_logvar = -0.5
        encoder_lr = 5e-5
        head_lr_mult = 10.0
        weight_decay = 0.0
        warmup_epochs = 10
        final_lr = 1e-7
        init_lr = None

    from sklearn.preprocessing import StandardScaler
    sc = StandardScaler(); sc.mean_ = np.zeros(1); sc.scale_ = np.ones(1)
    sc.var_ = np.ones(1); sc.n_features_in_ = 1; sc.n_samples_seen_ = 1
    if not CKPT500.exists():
        pytest.skip("no probe ckpt")
    model = m.build_model(A(), ["LOG_SOL"], sc)
    assert model.message_passing.output_dim == 720
    n_enc = sum(p.numel() for n, p in model.named_parameters()
                if n.startswith("message_passing"))
    assert n_enc > 10_000_000          # 52M-ish backbone
    # RegressionFFN.ffn[0] is a Sequential(Linear, act) — the first Linear
    # maps the encoder width (720) to hidden (256).
    first = model.predictor.ffn[0]
    first = first[0] if isinstance(first, torch.nn.Sequential) else first
    assert first.in_features == 720


def test_mt_criterion_masked():
    """mt build path: MaskedHuberKendallLoss present, n_tasks == targets."""
    sys.path.insert(0, str(MODELS / "scripts"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("mfg5", DRIVER)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    from atomjepa_2d.chemprop_ext.datamodule import rigr_featurizer  # noqa
    import mvc_masked_loss
    crit = mvc_masked_loss.MaskedHuberKendallLoss(n_tasks=2, delta=1.0,
                                                  init_logvar=-0.5)
    names = [n for n, _ in crit.named_parameters()]
    assert any(n.endswith("log_var") for n in names), names
    lv = dict(crit.named_parameters())
    key = [n for n in names if n.endswith("log_var")][0]
    assert lv[key].numel() == 2


# ------------------------------------------------------------------ e2e ---
def test_dry_run_cli():
    r = _run(["--study-dir", str(STUDY), "--ds", "biogen", "--mode", "st",
              "--unit", "LOG_SOL", "--repeat", "0", "--fold", "0",
              "--dry-run"])
    assert r.returncode == 0, r.stderr[-500:]
    assert "train=1235" in r.stdout and "test=672" in r.stdout
