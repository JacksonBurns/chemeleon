# Copyright (c) 2026 Jackson Burns. MIT license.
"""CPU-safe tests for the Atom-JEPA-2D corpus builder (Subagent A).

Run:  conda run -n chemeleon --no-capture-output python -m pytest -q models/atomjepa_2d/tests
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

MODELS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MODELS_DIR / "scripts"))

from build_corpus import (  # noqa: E402
    MIN_ATOMS,
    MAX_ATOMS,
    canon_and_filter,
    _line_ranges,
)

RAW_VALID = Path("/media/jackson/pciedisk/unimol/unimol_valid_100k.smiles")
LMDB_VALID = Path("/media/jackson/pciedisk/unimol/valid.lmdb")
TRAIN = Path("/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles")
VALID = Path("/media/jackson/pciedisk/unimol/unimol_2d/valid_canonical.smiles")


# ---------------------------------------------------------- valid.lmdb --------
def test_lmdb_reads_3_records():
    """valid.lmdb opens and yields dicts with an `smi` field."""
    lmdb = pytest.importorskip("lmdb")
    import pickle
    assert LMDB_VALID.exists(), f"missing {LMDB_VALID}"
    env = lmdb.open(str(LMDB_VALID), subdir=False, readonly=True, lock=False,
                    readahead=False, meminit=False)
    assert env.stat()["entries"] == 98844
    got = []
    with env.begin() as txn:
        for k, v in txn.cursor():
            rec = pickle.loads(v)
            assert "smi" in rec
            got.append(str(rec["smi"]).strip())
            if len(got) >= 3:
                break
    env.close()
    assert len(got) == 3
    assert all(len(s) > 1 for s in got)


def test_extracted_valid_file_matches_count():
    assert RAW_VALID.exists(), f"missing {RAW_VALID} (run extract_valid_lmdb.py)"
    n = sum(1 for line in open(RAW_VALID) if line.strip())
    assert n == 98844


# ------------------------------------------------------- filter unit tests ----
@pytest.mark.parametrize(
    "smi,expected_kind",
    [
        ("CCO", "ok"),
        ("c1ccccc1", "ok"),
        ("C", "size"),               # 1 atom < MIN_ATOMS
        ("", "parse_fail"),
        ("   ", "parse_fail"),
        ("not_a_smiles", "parse_fail"),
        ("CC.CC", "fragment"),       # multi-fragment
        ("[Na+].[Cl-]", "fragment"),
        ("CC(=O)O.C", "fragment"),
    ],
)
def test_filter_kinds(smi, expected_kind):
    kind, can, n = canon_and_filter(smi, valid_set=frozenset())
    assert kind == expected_kind, (smi, kind)


def test_size_boundaries():
    from rdkit import Chem
    at_min = Chem.MolToSmiles(Chem.MolFromSmiles("C" * MIN_ATOMS))
    at_max = Chem.MolToSmiles(Chem.MolFromSmiles("C" * MAX_ATOMS))
    over = Chem.MolToSmiles(Chem.MolFromSmiles("C" * (MAX_ATOMS + 1)))
    assert canon_and_filter(at_min, frozenset())[0] == "ok"
    assert canon_and_filter(at_max, frozenset())[0] == "ok"
    assert canon_and_filter(over, frozenset())[0] == "size"


def test_valid_exclusion_by_canonical():
    # non-canonical input is excluded via its canonical form
    kind, can, _ = canon_and_filter("OCC", valid_set=frozenset({"CCO"}))
    assert kind == "valid_overlap"
    assert can is None


def test_atom_count_returned():
    kind, can, n = canon_and_filter("CCO", frozenset())
    assert kind == "ok"
    assert can == "CCO"
    assert n == 3


# ------------------------------------------------- canonicalization stable ----
@pytest.mark.parametrize("smi", ["CCO", "c1ccccc1C", "CC(=O)Nc1ccc(O)cc1",
                                 "C[C@H](N)C(=O)O", "CCOc1ccccc1"])
def test_canonical_idempotence(smi):
    from rdkit import Chem
    c1 = Chem.MolToSmiles(Chem.MolFromSmiles(smi))
    c2 = Chem.MolToSmiles(Chem.MolFromSmiles(c1))
    assert c1 == c2
    kind, can, _ = canon_and_filter(c1, frozenset())
    assert can == c1  # canonical survivors re-canonicalize to themselves


# -------------------------------------------------------- line ranges ---------
def test_line_ranges_partition(tmp_path):
    p = tmp_path / "x.txt"
    p.write_text("\n".join(f"smi{i}" for i in range(100)) + "\n")
    ranges = _line_ranges(p, 4)
    # reconstruct full set of lines across ranges (worker semantics)
    lines = set()
    with open(p, "rb") as f:
        for (s, e) in ranges:
            f.seek(s)
            pos = f.tell()
            while pos < e:
                ln = f.readline()
                if not ln:
                    break
                pos = f.tell()
                lines.add(ln.decode().strip())
    assert lines == {f"smi{i}" for i in range(100)}


# ------------------------------------------------------- RIGR batch shape -----
def test_rigr_batch_shape_256():
    """feat(256 real train molecules) -> BatchCuikMolGraph, d_v=52, d_e=2."""
    assert TRAIN.exists(), f"missing {TRAIN} (run build_corpus.py first)"
    from rdkit import Chem
    from chemprop import featurizers as F
    with open(TRAIN) as f:
        sample = [f.readline().strip() for _ in range(256)]
    assert len(sample) == 256
    feat = F.CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode="RIGR")
    bg = feat(sample)
    assert bg.V.shape[1] == 52, bg.V.shape
    assert bg.E.shape[1] == 2, bg.E.shape
    assert bg.V.shape[0] == sum(Chem.MolFromSmiles(s).GetNumAtoms() for s in sample)
    # 5 fields present
    for fld in ("V", "E", "edge_index", "rev_edge_index", "batch"):
        assert hasattr(bg, fld)


def test_train_valid_disjoint():
    assert TRAIN.exists() and VALID.exists()
    tr = set(l.rstrip("\n") for l in open(TRAIN))
    va = set(l.rstrip("\n") for l in open(VALID))
    assert len(tr & va) == 0, "valid leaked into train"
    assert len(tr) > 10_000_000
    assert len(va) >= 90_000
