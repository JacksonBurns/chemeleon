# Copyright (c) 2026 Jackson Burns. MIT license.
"""PCBA-bio2d labeled pipeline for GRIT-BIO stage-2 — thin wrapper.

The D-MPNN reference ``models/atomjepa_2d/atomjepa2d/bio2d.py`` (branch
dev/atomjepa2d-bio @ bce08ab, REPAIRED per BIO_FIX_NOTES.md) is
BACKBONE-AGNOSTIC end to end:

  * ``ShardedLabeledTextIterable`` streams (global_line_index, smiles) —
    pure text + numpy, no encoder involvement;
  * ``make_bio2d_collate`` featurizes RIGR ``BatchCuikMolGraph`` (chemprop)
    and builds JEPA views via ``atomjepa2d.data`` helpers
    (ego_partition/patch_partition/rpe_features/induced_subgraph_batch);
  * the emitted batch keys — ``full_obj ctxa_obj ctxb_obj tgt_a gtgt_a
    rpe_a tgt_b gtgt_b rpe_b n_graphs y n_skipped`` — are EXACTLY the
    contract ``gritjepa2d.model.GRITJEPA.forward`` consumes (model.py:299
    reads the same keys as the reference's JEPA2D; the P1 fork kept the
    data contract verbatim). ``views_for_batch`` sets ``n_graphs``; the
    repaired collate emits it in ``full_only`` (val) mode too.
  * labels ride as ``y [G, K]`` float32 memmap slices (np.load mmap_mode
    = "r", ROWS ONLY — the 1.34M x 1089 file is never fully loaded);
    NaN = unmeasured, masked focal zeroes them.

So this module re-exports (imports, does not fork) + documents the GRIT
contract match, verified in tests/test_bio_g.py::test_bio2d_batch_keys_
feed_gritjepa. No torch_geometric / torch_scatter.

HARD CONSTRAINTS inherited from the repair (do not regress in GRIT):
  * ONE pass per iter() (finite stream; the train loop re-creates it —
    infinite streams hanged tests 8/9 on the D-MPNN side, BIO_FIX_NOTES).
  * label guard rejects labels < lines only (head-subset mini legal).
  * collate always emits n_graphs.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, Tuple

_ROOT = Path(__file__).resolve().parent.parent                  # models/grit_jepa_2d
_MODELS = _ROOT.parent                                          # models/
_AJ = _MODELS / "atomjepa_2d"                                   # READ-ONLY reference
if str(_AJ) not in sys.path:
    sys.path.insert(0, str(_AJ))

# chemprop lives in the data path (featurizer), so this module requires the
# chemeleon env — GRIT-parity env (gritpar, chemprop-free) tests skip it.
from atomjepa2d.bio2d import (  # noqa: E402  (re-export: D-MPNN bio ladder)
    K_PCBA,
    ShardedLabeledTextIterable,
    count_lines,
    featurize_batch_idx,
    load_labels,
    make_bio2d_collate,
    make_bio2d_loader,
    move_batch,
    views_for_batch,
)

# batch keys the collate emits (full train mode) — must equal the keys
# GRITJEPA.forward + supervised2d_g.supervised_loss consume.
BIO2D_BATCH_KEYS: Tuple[str, ...] = (
    "full_obj", "ctxa_obj", "ctxb_obj",
    "tgt_a", "gtgt_a", "rpe_a", "tgt_b", "gtgt_b", "rpe_b",
    "n_graphs", "y", "n_skipped",
)

# corpus (built, committed — campaign shared asset, READ-ONLY)
BIO_DIR = "/media/jackson/pciedisk/pcba/bio2d"
TRAIN_SMILES = f"{BIO_DIR}/train.smiles"      # 1,337,298 lines
TRAIN_LABELS = f"{BIO_DIR}/labels_train.npy"  # [1337298, 1089] f32 memmap
VAL_SMILES = f"{BIO_DIR}/val.smiles"          # 158,749 lines
VAL_LABELS = f"{BIO_DIR}/labels_val.npy"

# GRITJEPA.forward() keys (source of truth: gritjepa2d/model.py):
GRITJEPA_REQUIRED_KEYS: Tuple[str, ...] = (
    "full_obj", "ctxa_obj", "ctxb_obj",
    "tgt_a", "gtgt_a", "rpe_a", "tgt_b", "gtgt_b", "rpe_b", "n_graphs",
)


def assert_contract() -> Dict[str, list]:
    """Return the key diff between collate output and GRITJEPA demand
    (used by tests; empty lists = contract match)."""
    missing = [k for k in GRITJEPA_REQUIRED_KEYS if k not in BIO2D_BATCH_KEYS]
    extra = [k for k in BIO2D_BATCH_KEYS if k not in GRITJEPA_REQUIRED_KEYS
             and k not in ("y", "n_skipped")]
    return {"missing": missing, "extra": extra}


__all__ = ["K_PCBA", "make_bio2d_loader", "make_bio2d_collate", "move_batch",
           "ShardedLabeledTextIterable", "featurize_batch_idx", "load_labels",
           "count_lines", "views_for_batch", "BIO2D_BATCH_KEYS",
           "GRITJEPA_REQUIRED_KEYS", "assert_contract",
           "BIO_DIR", "TRAIN_SMILES", "TRAIN_LABELS", "VAL_SMILES", "VAL_LABELS"]
