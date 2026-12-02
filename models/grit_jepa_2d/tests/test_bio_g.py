# Copyright (c) 2026 Jackson Burns. MIT license.
"""GRIT-BIO stage-2 CPU tests (queue step 8).

Covers: supervised head shapes/grads at d_h=720 (plus a tiny d_h=64
fixture for the fast loops), focal/UW PARITY vs the D-MPNN atomjepa
formulas (import both, allclose — the GRIT port re-exports the repaired
code, so parity must be bit-exact on identical inputs), memmap collate
bounded to <=5k rows, the bio2d->GRITJEPA batch-key contract, STRICT init
from the REAL GRIT stage-1 ckpt (encoder_step100000.pt, 233 MB, read-only
from ~/chemeleon-working) incl. latest.pt predictor/target load, one CPU
dry-run step of the FULL combined loss (JEPA + 10x UW-focal; grads on
encoder/predictor/head/UW, target None, structurally-dead final-layer edge
params masked), a mini-spec driver run + resume round-trip (optimizer/
scaler/RNG/step + head/UW), and ledger isolation (TM_LEDGER_DIR routes the
path-loaded grit result_ledger to tmp; the tracked runs.jsonl is untouched).

Memory discipline (peak RSS < 4 GB, mmap-only labels): real label files
are touched ONLY via np.load(mmap_mode="r") row slices; corpus tests are
row-bounded (<= 5000 lines); no test fully materializes labels_train.npy.
"""
from __future__ import annotations

import gc
import math
import os
import sys
import types
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
# the whole bio suite rides chemprop (data pipeline + atomjepa2d.train loop
# machinery): in the chemprop-free gritpar env the file skips cleanly.
pytest.importorskip("chemprop")

from gritjepa2d.config import GRITConfig                          # noqa: E402
from gritjepa2d.model import GRITJEPA                             # noqa: E402
from gritjepa2d.supervised2d_g import (SupervisedHeadG,
                                       UncertaintyWeighting,
                                       focal_loss_per_task,
                                       make_head_and_uw,
                                       _SUP_PATH)                 # noqa: E402
from gritjepa2d.train2_g import stage2_lr, build_model_from_stage1  # noqa: E402

torch.set_num_threads(4)

# --------------------------------------------------------------------------- #
# D-MPNN reference formulas (READ-ONLY): supervised2d.py is chemprop-free,
# load by file path so this parity works even in the gritpar env.
# --------------------------------------------------------------------------- #
_GRAIT = Path(__file__).resolve().parent.parent
_REF_SUP = _GRAIT.parent / "atomjepa_2d" / "atomjepa2d" / "supervised2d.py"

import importlib.util as _ilu                                    # noqa: E402
if _REF_SUP.is_file():
    _spec = _ilu.spec_from_file_location("ref_supervised2d", _REF_SUP)
    assert _spec is not None and _spec.loader is not None
    ref = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(ref)
    HAS_REF = True
else:
    ref = None
    HAS_REF = False
needs_ref = pytest.mark.skipif(not HAS_REF, reason="atomjepa reference absent")

# real GRIT stage-1 artifacts (main checkout, READ-ONLY)
_MAIN = Path("/home/jackson/chemeleon-working/models/grit_jepa_2d")
EN100 = _MAIN / "output" / "pretrain_grit_joint" / "encoder_step100000.pt"
LATEST = _MAIN / "output" / "pretrain_grit_joint" / "latest.pt"
needs_stage1 = pytest.mark.skipif(
    not (EN100.exists() and LATEST.exists()),
    reason="GRIT stage-1 artifacts not present (read-only ~/chemeleon-working)")

PCBA = Path("/media/jackson/pciedisk/pcba/bio2d")
needs_corpus = pytest.mark.skipif(
    not (PCBA / "train.smiles").is_file(), reason="PCBA corpus not on disk")


def _synthetic_labels(n, k, seed=0):
    rng = np.random.default_rng(seed)
    return rng.choice([0.0, 1.0, np.nan], size=(n, k),
                      p=[0.4, 0.4, 0.2]).astype(np.float32)


# --------------------------------------------------------------------------- #
# 1. head shapes + grads at GRIT width
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("dim,heads", [(720, 10), (64, 8)])
def test_supervised_head_shapes_and_grads(dim, heads):
    torch.manual_seed(0)
    K = 1089 if dim == 720 else 16
    head = SupervisedHeadG(dim, K, pool_heads=heads)
    N, G = 37, 5
    x = torch.randn(N, dim, requires_grad=True)
    index = torch.arange(N) % G
    index = index.sort().values
    logits = head(x, index, G)
    assert logits.shape == (G, K)
    y = torch.from_numpy(_synthetic_labels(G, K))
    tl, n = focal_loss_per_task(logits, y, 2.0, 0.25)
    assert tl.shape == (K,) and n.shape == (K,)
    uw = UncertaintyWeighting(K, init=-0.5, mask_absent=True, reduction="mean")
    loss = uw(tl, n > 0)
    assert torch.isfinite(loss)
    loss.backward()
    assert head.linear.weight.grad is not None
    assert head.linear.weight.grad.shape == (K, dim)
    assert head.pool.gate.weight.grad is not None
    assert head.pool.value_proj.weight.grad is not None
    assert x.grad is not None and torch.isfinite(x.grad).all()
    assert uw.log_var.grad is not None and uw.log_var.grad.abs().sum() > 0
    # param count: pool (gate dim*heads+heads; value dim*dim) + linear dim*K+K
    n_par = sum(p.numel() for p in head.parameters())
    assert n_par == dim * heads + heads + dim * dim + dim * K + K


def test_head_linear_rows_are_1089_logistic_heads():
    """Linear(720, 1089) — the MONROE linear-probe contract on GRIT width."""
    head = SupervisedHeadG(720, 1089, pool_heads=10)
    assert head.linear.weight.shape == (1089, 720)
    assert head.pool.num_heads == 10 and head.pool.head_dim == 72


# --------------------------------------------------------------------------- #
# 2. focal / UW parity vs the atomjepa (D-MPNN) formulas — bit-exact
# --------------------------------------------------------------------------- #
@needs_ref
def test_focal_parity_vs_atomjepa_formula():
    torch.manual_seed(1)
    G, K = 9, 23
    logits = torch.randn(G, K, dtype=torch.float64) * 3
    y = torch.from_numpy(_synthetic_labels(G, K, seed=3).astype(np.float64))
    for gamma, alpha in [(2.0, 0.25), (0.0, 0.5), (2.0, None), (1.0, 0.75)]:
        a = ref.focal_loss_per_task(logits, y, gamma, alpha)
        b = focal_loss_per_task(logits, y, gamma, alpha)
        assert torch.allclose(a[0], b[0], rtol=0, atol=0)   # SAME function
        assert torch.equal(a[1], b[1])
    # NaN entries -> exactly zero gradient contribution (BIO_FIX_NOTES #4:
    # provable counts; col sums verified by the D-MPNN repair). NOTE: this
    # y matrix's col2 = [1, nan, 1, nan] has TWO labels; the reference test
    # (test_bio2d.py:116) uses a different y whose col2 has one — the
    # counts below are derived from THIS matrix, same discipline.
    lg = torch.randn(4, 3, requires_grad=True)
    yy = torch.tensor([[0.0, np.nan, 1.0], [1.0, 0.0, np.nan],
                       [np.nan, 1.0, 1.0], [0.0, 0.0, np.nan]])
    l, n = focal_loss_per_task(lg, yy, 2.0, 0.25)
    assert torch.equal(n, torch.tensor([3, 3, 2]))       # col sums of yy
    l.sum().backward()
    assert torch.isfinite(lg.grad).all()


@needs_ref
def test_uw_parity_and_units():
    torch.manual_seed(2)
    K = 17
    a = ref.UncertaintyWeighting(K, init=-0.5, mask_absent=True, reduction="mean")
    b = UncertaintyWeighting(K, init=-0.5, mask_absent=True, reduction="mean")
    b.load_state_dict(a.state_dict())
    tl = torch.rand(K) + 0.1
    tl[3] = 0.0
    present = torch.ones(K, dtype=torch.bool)
    present[3] = False
    assert torch.allclose(a(tl, present), b(tl, present), rtol=0, atol=0)
    # units: weight = 1/(2 exp(s)); s=-0.5 -> 0.5*exp(0.5)
    assert torch.allclose(b.weights(), 0.5 * torch.exp(-b.log_var))
    # absent-task masking: task 3 contributes nothing
    l1 = b(tl, present)
    tl2 = tl.clone()
    tl2[3] = 1e9
    assert torch.allclose(l1, b(tl2, present), rtol=0, atol=1e-7)
    # reduction sum vs mean
    bs = UncertaintyWeighting(K, init=-0.5, mask_absent=True, reduction="sum")
    assert torch.allclose(bs(tl, present), l1 * int(present.sum()),
                          rtol=1e-6, atol=1e-6)


@needs_ref
def test_pool_parity_vs_loop_reference():
    """grit AttentionPooling == atomjepa supervised2d loop oracle at the
    same weights (the math is the verbatim MONROE pool)."""
    torch.manual_seed(3)
    dim, heads = 720, 10
    pool = SupervisedHeadG(dim, 4, pool_heads=heads).pool
    N = 41
    x = torch.randn(N, dim)
    index = torch.arange(N) % 6
    G = int(index.max()) + 1
    out = pool(x, index, G)
    ref_out = ref.attention_pool_loop_reference(x, index, G, pool.gate,
                                                pool.value_proj, heads)
    assert torch.allclose(out, ref_out, rtol=1e-5, atol=1e-5)


# --------------------------------------------------------------------------- #
# 3. LR arithmetic
# --------------------------------------------------------------------------- #
def test_stage2_lr_arithmetic():
    assert math.isclose(stage2_lr(256), 7e-5 * math.sqrt(8), rel_tol=1e-12)
    assert math.isclose(stage2_lr(256), 1.979898987322333e-04, rel_tol=1e-9)
    assert math.isclose(stage2_lr(32), 7e-5, rel_tol=1e-12)


# --------------------------------------------------------------------------- #
# 4. data contract + memmap collate (row-bounded)
# --------------------------------------------------------------------------- #
chemprop = pytest.importorskip("chemprop")


def test_bio2d_batch_keys_feed_gritjepa():
    from gritjepa2d.bio2d import assert_contract, BIO2D_BATCH_KEYS
    from gritjepa2d.model import GRITJEPA
    import inspect
    c = assert_contract()
    assert c == {"missing": [], "extra": []}
    # source-of-truth check: forward() reads batch["..."] only these keys
    src = inspect.getsource(GRITJEPA.forward)
    for k in ("full_obj", "ctxa_obj", "ctxb_obj", "tgt_a", "gtgt_a",
              "rpe_a", "tgt_b", "gtgt_b", "rpe_b", "n_graphs"):
        assert f'batch["{k}"]' in src, k
        assert k in BIO2D_BATCH_KEYS


@needs_corpus
def test_collate_real_pcba_head_bounded(tmp_path):
    """Real PCBA corpus head (<=5000 rows), labels via MEMMAP only:
    collate emits the GRIT contract keys, y rows aligned, NaN preserved."""
    from gritjepa2d.bio2d import (make_bio2d_collate, load_labels,
                                  K_PCBA, GRITJEPA_REQUIRED_KEYS)
    N = 500
    labels = load_labels(str(PCBA / "labels_train.npy"))
    assert labels.shape == (1_337_298, K_PCBA)
    with open(PCBA / "train.smiles") as fh:
        pairs = [(i, next(fh).strip()) for i in range(N)]
    collate = make_bio2d_collate(labels, full_only=False)
    batch = collate(pairs[:128])
    for k in GRITJEPA_REQUIRED_KEYS + ("y", "n_skipped"):
        assert k in batch, k
    ng = int(batch["n_graphs"])
    assert batch["y"].shape == (ng, K_PCBA)
    assert batch["full_obj"].batch.max().item() + 1 == ng
    assert batch["y"].dtype == torch.float32
    assert torch.isnan(batch["y"]).any()      # unmeasured pairs ride as NaN
    # full_only (val) path: n_graphs present (BIO_FIX_NOTES #7 regression)
    vb = make_bio2d_collate(labels, full_only=True)(pairs[:16])
    assert "n_graphs" in vb and vb["y"].shape[0] == int(vb["n_graphs"])
    assert "ctxa_obj" not in vb


@needs_corpus
def test_sharded_stream_finite_and_index_aligned():
    """Finite one-pass stream (BIO_FIX_NOTES #8 regression) with global
    line indices == label rows (bounded: limit 2000)."""
    from gritjepa2d.bio2d import ShardedLabeledTextIterable
    ds = ShardedLabeledTextIterable(str(PCBA / "train.smiles"), seed=42,
                                    shuffle=False, limit=2000)
    got = list(ds)
    assert len(got) == 2000
    assert [i for i, _ in got] == list(range(2000))   # line i == label row i
    # exhaustion returns (finite): a second full iteration yields the same
    assert len(list(ds)) == 2000


# --------------------------------------------------------------------------- #
# 5. STRICT init from the REAL GRIT stage-1 ckpt (read-only) + one full
#    combined-loss step (spec width d_h 720) with grad anatomy.
# --------------------------------------------------------------------------- #
@needs_stage1
def test_strict_init_and_combined_loss_real_ckpt_cpu(tmp_path):
    """CONSOLIDATED real-ckpt dry-run executed IN A SUBPROCESS (the 4 GB
    cgroup: the probe peaks ~1.8 GB anon — clean-process only; latest.pt
    1.0 GB is loaded mmap=True exactly once). Verifies:

    (a) build_model_from_stage1 — encoder_step100000.pt (bare GRITEncoder
        state_dict, 233 MB, main checkout, READ-ONLY) + latest.pt
        predictor/target STRICT; live encoder tensors bit-identical to the
        ckpt; target frozen/eval; refresh_param_cache wired.
    (b) ONE CPU dry-run step of the FULL stage-2 loss on tiny synthetic
        molecules + 8-task synthetic labels, full GRIT spec (d_h 720):
        L = 1.0*JEPA + 10.0*UW-focal finite; grads live on encoder +
        predictor + head + UW, target grads None, structurally-dead
        final-layer edge params (O_e, batch_norm1_e) masked (P0 gotcha).

    The subprocess prints one JSON verdict line; this test asserts it."""
    import json
    import subprocess
    probe = tmp_path / "probe.py"
    probe.write_text(f"""
import json, sys, gc
sys.path.insert(0, {str(_GRAIT)!r})
import numpy as np, torch
torch.set_num_threads(4)
from gritjepa2d.config import GRITConfig
from gritjepa2d.model import GRITJEPA
from gritjepa2d.train2_g import (build_model_from_stage1, stage2_lr, TextLog,
                                 STAGE1_ENCODER)
from gritjepa2d.supervised2d_g import (make_head_and_uw, focal_loss_per_task)
from gritjepa2d.bio2d import make_bio2d_collate
EN = {str(EN100)!r}; LT = {str(LATEST)!r}; TMP = {str(tmp_path)!r}
model = build_model_from_stage1(GRITConfig(), EN, LT, "cpu",
                                TextLog(TMP + "/log.txt"))
assert isinstance(model, GRITJEPA)
enc_sd = torch.load(EN, map_location="cpu", weights_only=True, mmap=True)
msd = model.encoder.state_dict()
assert set(msd.keys()) == set(enc_sd.keys())
ident = all(torch.equal(msd[k], enc_sd[k].clone()) for k in enc_sd)
del enc_sd, msd; gc.collect()
frozen = all(not p.requires_grad for p in model.target_encoder.parameters())
evaled = not model.target_encoder.training
cache_ok = (model._target_params is not None and
            len(model._target_params) == len(list(model.target_encoder.parameters())))
model.train()
K = 8
smi = ["CCO","CCN","c1ccccc1","CC(=O)O","CCCl","C(F)(F)F"]
rng = np.random.default_rng(0)
np.save(TMP + "/labels.npy", rng.choice([0.,1.,np.nan],size=(6,K),p=[.4,.4,.2]).astype(np.float32))
batch = make_bio2d_collate(np.load(TMP + "/labels.npy", mmap_mode="r"))(list(enumerate(smi)))
head, uw = make_head_and_uw(720, K, pool_heads=10, uw_init=-0.5)
head.train()
jepa_loss, parts = model(batch, lambda_atom=1.0, lambda_sub=1.0, use_atom=True, use_sub=True)
node = model.encoder(batch["full_obj"])
logits = head(node, batch["full_obj"].batch, int(batch["n_graphs"]))
tl, n = focal_loss_per_task(logits, batch["y"], 2.0, 0.25)
sup = uw(tl, n > 0)
loss = 1.0 * jepa_loss + 10.0 * sup
loss.backward()
dead = {{"layers.9.O_e.weight","layers.9.O_e.bias","layers.9.batch_norm1_e.weight","layers.9.batch_norm1_e.bias"}}
pred_dead = {{"layers.2.O_e.weight","layers.2.O_e.bias","layers.2.batch_norm1_e.weight","layers.2.batch_norm1_e.bias"}}
enc_bad = [n_ for n_, p in model.encoder.named_parameters() if n_ not in dead and (p.grad is None or not torch.isfinite(p.grad).all())]
pred_bad = [n_ for n_, p in model.predictor.named_parameters() if n_ not in pred_dead and (p.grad is None or not torch.isfinite(p.grad).all())]
head_bad = [n_ for n_, p in head.named_parameters() if p.grad is None or not torch.isfinite(p.grad).all()]
uw_ok = bool(uw.log_var.grad is not None and uw.log_var.grad.abs().sum() > 0)
tgt_none = all(p.grad is None for p in model.target_encoder.parameters())
enc_live_pos = any(p.grad is not None and p.grad.abs().sum() > 0 for p in model.encoder.parameters())
head_live_pos = any(p.grad is not None and p.grad.abs().sum() > 0 for p in head.parameters())
print(json.dumps(dict(ident=ident, frozen=frozen, evaled=evaled, cache_ok=cache_ok,
    loss_finite=bool(torch.isfinite(loss)), loss=float(loss.detach()),
    jepa=float(jepa_loss.detach()), sup=float(sup.detach()),
    enc_bad=enc_bad[:3], pred_bad=pred_bad[:3], head_bad=head_bad[:3],
    uw_ok=uw_ok, tgt_none=tgt_none, enc_live_pos=enc_live_pos,
    head_live_pos=head_live_pos)))
""")
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="4",
               MKL_NUM_THREADS="4", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, str(probe)], env=env,
                       capture_output=True, text=True, timeout=900)
    line = [l for l in r.stdout.splitlines() if l.startswith("{")]
    assert r.returncode == 0 and line, f"probe died: rc={r.returncode}\n{r.stderr[-2000:]}"
    d = json.loads(line[-1])
    assert d["ident"], "encoder tensors != ckpt after strict load"
    assert d["frozen"] and d["evaled"] and d["cache_ok"]
    assert d["loss_finite"] and 0 < d["loss"] < 1e5, d
    assert not d["enc_bad"], f"encoder no/NaN grads: {d['enc_bad']}"
    assert not d["pred_bad"], f"predictor no/NaN grads: {d['pred_bad']}"
    assert not d["head_bad"], f"head no/NaN grads: {d['head_bad']}"
    assert d["uw_ok"] and d["tgt_none"]
    assert d["enc_live_pos"] and d["head_live_pos"]


# --------------------------------------------------------------------------- #
# 6. driver: mini-spec end-to-end (train2_g.train) + resume round-trip
# --------------------------------------------------------------------------- #
def _mini_stage1(tmp_path, d_h=64):
    """Synthetic mini-spec GRIT stage-1 pair: encoder_step7.pt (bare
    GRITEncoder state_dict) + latest.pt (online/target/predictor/step).
    Spec MUST match the driver args below (strict load)."""
    cfg = GRITConfig(d_h=d_h, layers=3, heads=4, d_p=32, pred_layers=3,
                     pred_heads=4)
    m = GRITJEPA(cfg)
    enc = {k: v.clone() for k, v in m.encoder.state_dict().items()}
    torch.save(enc, tmp_path / "encoder_step7.pt")
    torch.save({"online": m.encoder.state_dict(),
                "target": m.target_encoder.state_dict(),
                "predictor": m.predictor.state_dict(),
                "optimizer": None, "scaler": None, "step": 7,
                "cfg": {}, "n_skipped": 0, "n_samples": 0},
               tmp_path / "latest.pt")
    return cfg, str(tmp_path / "encoder_step7.pt"), str(tmp_path / "latest.pt")


DRY_SMILES = ["CCO", "CCN", "c1ccccc1", "CC(=O)O", "CCCl", "C(F)(F)F",
              "CC=O", "CC#N", "CS", "CCBr", "CI", "CCF", "C=O", "CCCO",
              "CCCC", "CCF"]


def _dry_corpus(tmp_path, n, k, seed=0):
    rng = np.random.default_rng(seed)
    y = rng.choice([0.0, 1.0, np.nan], size=(n, k),
                   p=[0.4, 0.4, 0.2]).astype(np.float32)
    lab = tmp_path / f"labels_{seed}_{n}.npy"
    np.save(lab, y)
    smi = tmp_path / f"smi_{seed}_{n}.smiles"
    smi.write_text("\n".join(DRY_SMILES[:n]) + "\n")
    return str(smi), str(lab)


def _driver_args(smi, lab, vsmi, vlab, out, enc, state, steps=100, seed=42):
    return types.SimpleNamespace(
        data=smi, labels=lab, val_data=vsmi, val_labels=vlab,
        val_limit=8, val_batch_size=4, val_workers=0, eval_every=0,
        no_val=True, smiles_limit=len(DRY_SMILES[:8]), outdir=str(out),
        run_name="dryrun", steps=steps, batch_size=4, lr=0.0,
        encoder_lr_scale=1.0, predictor_warmup_steps=1, num_tasks=8,
        sup_weight=10.0, pool_heads=8, num_workers=0, seed=seed,
        dtype="fp32", p_recipe_b=0.0, encoder_ckpt=enc, state_ckpt=state,
        d_h=64, layers=3, heads=4, d_p=32, pred_layers=3, pred_heads=4,
        shuffle_targets=False, ckpt_every=100, metric_every=50,
        resume=False, ledger=True, ledger_source="dev",
        ledger_benchmark="pcba_bio2d/grit_stage2_test", mini=False)


def test_driver_steps_and_resume_roundtrip_cpu(tmp_path):
    """Real train2_g.train() end to end on mini spec: 100 steps bs 4
    (step 0 encoder frozen via predictor_warmup=1, live from 1), fp32 ->
    the DISABLED-GradScaler CPU path (latent-bug-2 regression), ckpt save
    at 100 (encoder_step100 + head_step100 + head_last + latest); then
    RESUME for 100 more steps -> step 200 (round-trip of
    optimizer/scaler/RNG/step + head/UW strict). LOG_EVERY=100 gives one
    metrics.jsonl step row per run."""
    import json
    import os
    from gritjepa2d.train2_g import train
    torch.set_num_threads(4)
    # ledger isolation: route rows to tmp; tracked ledger must not move
    ledger_dir = tmp_path / "ledger"
    os.environ["TM_LEDGER_DIR"] = str(ledger_dir)
    tracked = _GRAIT / "output" / "ledger" / "runs.jsonl"
    before = tracked.stat().st_size if tracked.exists() else 0

    _cfg, enc, state = _mini_stage1(tmp_path)
    smi, lab = _dry_corpus(tmp_path, 8, 8, seed=0)
    vsmi, vlab = _dry_corpus(tmp_path, 8, 8, seed=1)
    out = tmp_path / "out"
    args = _driver_args(smi, lab, vsmi, vlab, out, enc, state, steps=100)
    args.predictor_warmup_steps = 30     # steps 0-29 frozen; LOG_EVERY=100
    train(args)

    assert (out / "encoder_step100.pt").exists()
    hs = torch.load(out / "head_step100.pt", map_location="cpu",
                    weights_only=False)
    assert hs["step"] == 100 and hs["num_tasks"] == 8 and hs["dim"] == 64
    assert (out / "head_last.pt").exists()
    st = torch.load(out / "latest.pt", map_location="cpu", weights_only=False)
    assert st["step"] == 100
    assert "supervised_head" in st and "uw" in st
    recs = [json.loads(l) for l in open(out / "metrics.jsonl") if l.strip()]
    step_recs = [r for r in recs if "loss" in r]
    assert step_recs and all(math.isfinite(r["loss"]) for r in step_recs)
    assert step_recs[0]["n_inf_skips"] == 0
    assert "jepa_loss" in step_recs[0] and "sup_loss" in step_recs[0]
    # mini-spec ckpt loads strict into a fresh GRITJEPA encoder (identity
    # contract for the P3 resume path)
    fresh = GRITJEPA(GRITConfig(d_h=64, layers=3, heads=4, d_p=32,
                                pred_layers=3, pred_heads=4))
    fresh.encoder.load_state_dict(torch.load(out / "encoder_step100.pt",
                                             map_location="cpu",
                                             weights_only=True),
                                  strict=True)
    del fresh

    # resume: 100 more steps from step 100 -> final step 200, head/UW reload
    # strict (round-trip of optimizer/scaler/RNG/step + head/UW)
    args2 = _driver_args(smi, lab, vsmi, vlab, out, enc, state, steps=200)
    args2.resume = True
    args2.ledger = False
    train(args2)
    st2 = torch.load(out / "latest.pt", map_location="cpu", weights_only=False)
    assert st2["step"] == 200
    assert (out / "encoder_step200.pt").exists()
    head2, uw2 = make_head_and_uw(64, 8, pool_heads=8)
    head2.load_state_dict(st2["supervised_head"], strict=True)
    uw2.load_state_dict(st2["uw"], strict=True)
    assert (out / "train_log.txt").read_text().count("RESUMED") == 1
    del st, st2, head2, uw2

    # ledger isolation: tmp got a row; tracked file unchanged
    rows = [json.loads(l) for l in open(ledger_dir / "runs.jsonl")]
    assert rows and rows[-1]["extra"]["section"] == "pretrain_bio"
    after = tracked.stat().st_size if tracked.exists() else 0
    assert after == before, "driver wrote the TRACKED grit ledger"
    # ... and NEVER the atomjepa_2d reference ledger
    aj_ledger = (_GRAIT.parent / "atomjepa_2d" / "output" / "ledger"
                 / "runs.jsonl")
    if aj_ledger.exists():
        text = aj_ledger.read_text()
        assert "grit_stage2_test" not in text


def test_textlog_reexport_from_reference():
    from gritjepa2d.train2_g import TextLog
    log = TextLog(Path("/tmp") / "gritbio_log_check.txt")
    log("hello")
    assert "hello" in (Path("/tmp") / "gritbio_log_check.txt").read_text()


# --------------------------------------------------------------------------- #
# 7. shuffle-targets passthrough in the parser
# --------------------------------------------------------------------------- #
def test_parser_flags():
    from gritjepa2d.train2_g import build_parser, apply_mini_preset
    ap = build_parser()
    a = ap.parse_args(["--shuffle-targets", "--resume",
                       "--encoder-ckpt", "x.pt", "--smiles-limit", "100"])
    assert a.shuffle_targets and a.resume and a.encoder_ckpt == "x.pt"
    assert a.layers == 10 and a.d_h == 720          # spec defaults
    assert ap.parse_args(["--layers", "3"]).layers == 3   # mini-spec knob
    m = apply_mini_preset(ap.parse_args(["--mini"]))
    assert m.steps == 5000 and m.smiles_limit == 100_000 and m.ledger
    assert not ap.parse_args([]).shuffle_targets
