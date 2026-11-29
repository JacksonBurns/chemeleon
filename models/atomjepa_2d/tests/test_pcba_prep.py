# Copyright (c) 2026 Jackson Burns. MIT license.
"""CPU-safe fixture tests for the PCBA strict-exclusion pass.

Run:  conda run -n pcba-prep --no-capture-output python -m pytest -q \
          models/atomjepa_2d/tests/test_pcba_prep.py
(Also passes in any env with rdkit+numpy+pandas.)

Covers: label-matrix NaN handling, canonical SMILES dedup, filter rules
(parse/size/fragment), and the STRICT exclusion logic on synthetic splits
built on top of MONROE's shard layout via pcba_strict_exclude's stages.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

pcba = pytest.importorskip("pcba_strict_exclude")
from pcba_strict_exclude import canon_smiles  # noqa: E402


# ------------------------------------------------------- canon_smiles ------
def test_canon_smiles_equivalent_forms():
    """Same molecule, different writing -> same canonical, kind ok."""
    k1, c1, n1 = canon_smiles("CCO")
    k2, c2, n2 = canon_smiles("OCC")
    assert k1 == k2 == "ok" and c1 == c2 == "CCO" and n1 == n2 == 3


def test_canon_smiles_parse_fail():
    for bad in ("", "not_a_smiles", "C1CC"):
        k, c, n = canon_smiles(bad)
        assert k == "parse_fail" and c is None


def test_canon_smiles_size_filter():
    assert canon_smiles("C")[0] == "size"                       # 1 atom < 2
    big = "C" * 101
    assert canon_smiles(big)[0] == "size"                       # 101 > 100
    ok100 = canon_smiles("C" * 100)
    assert ok100[0] == "ok" and ok100[2] == 100
    ok2 = canon_smiles("CC")
    assert ok2[0] == "ok" and ok2[2] == 2


def test_canon_smiles_fragment_filter():
    """Salts / multi-fragment canonical strings carry '.' -> dropped."""
    assert canon_smiles("CCO.CC(=O)O")[0] == "fragment"
    assert canon_smiles("CCO.Cl")[0] == "fragment"   # salt stays fragmented
    assert canon_smiles("ClCCO")[0] == "ok"          # covalent, one fragment


def test_canon_smiles_dedup_key_is_canonical():
    """Deduping by canonical form collapses tautomer-free duplicates."""
    forms = ["c1ccccc1", "C1=CC=CC=C1", "CC1=CC=CC=C1"]
    cans = {canon_smiles(s)[1] for s in forms[:2]}
    assert len(cans) == 1
    assert len({canon_smiles(s)[1] for s in forms}) == 2


# -------------------------------------------------- label NaN handling -----
def test_labels_float32_nan_semantics():
    """0.0/1.0/NaN survive parquet round-trip; NaN fails ==-predicates."""
    lab = np.array([[1.0, 0.0, np.nan], [np.nan, 1.0, 0.0]], dtype=np.float32)
    p = Path("/tmp/_pcba_lab_test.parquet")
    df = pd.DataFrame(lab, columns=["assayID-a", "assayID-b", "assayID-c"])
    df.to_parquet(p)
    back = pd.read_parquet(p).to_numpy(dtype=np.float32)
    assert np.array_equal(lab, back, equal_nan=True)
    n_pos = (back == 1.0).sum(axis=0)
    n_neg = (back == 0.0).sum(axis=0)
    n_nan = (~np.isfinite(back)).sum(axis=0)
    assert list(n_pos) == [1, 1, 0]
    assert list(n_neg) == [0, 1, 1]
    assert list(n_nan) == [1, 0, 1]
    # label density counts non-NaN / total
    assert np.isfinite(back).sum() / back.size == pytest.approx(4 / 6)
    p.unlink()


def test_labels_memmap_roundtrip(tmp_path):
    lab = np.full((7, 3), np.nan, dtype=np.float32)
    lab[0, 0] = 1.0
    lab[3, 2] = 0.0
    mm = np.lib.format.open_memmap(tmp_path / "labels_x.npy", dtype=np.float32,
                                   mode="w+", shape=lab.shape)
    mm[:] = lab
    mm.flush()
    del mm
    back = np.load(tmp_path / "labels_x.npy", mmap_mode="r")
    assert back.dtype == np.float32
    assert np.array_equal(np.asarray(back), lab, equal_nan=True)


# ----------------------------------------- strict exclusion (synthetic) ----
def _synthetic_corpus(tmp_path: Path):
    """Build a fake MONROE out-dir + benchmark dir with 2 assays, then run
    canonicalize + benchmark + emit stages against a synthetic split."""
    monroe = tmp_path / "monroe"
    for split in ("train", "val"):
        (monroe / split / "shards").mkdir(parents=True)
    # train: dup canonical (CCO/OCC), 1 benchmark-test mol (CC(=O)O -> train),
    # 1 fragment, 1 parse_fail, 1 too-small (C), 1 unique ok (Cc1ccccc1)
    train_rows = ["CCO", "OCC", "CC(=O)O", "CCO.CC(=O)O", "not_a_smiles", "C",
                  "Cc1ccccc1"]
    val_rows = ["CC(=O)O", "c1ccccc1O", "CCN"]
    assays = ["assayID-1", "assayID-2"]
    def mk(rows):
        g = len(rows)
        lab = np.full((g, 2), np.nan, dtype=np.float32)
        lab[:, 0] = [float(i % 2) for i in range(g)]
        lab[:, 1] = 1.0
        return pd.DataFrame({"SMILES": rows, "inchi": [f"INCHI{i}" for i in range(g)],
                             **{a: lab[:, j] for j, a in enumerate(assays)}})
    mk(train_rows).to_parquet(monroe / "train/shards/pcba_shard_000.parquet")
    mk(val_rows).to_parquet(monroe / "val/shards/pcba_shard_000.parquet")
    (monroe / "manifest.json").write_text(json.dumps(
        {"assay_cols": assays, "total_rows_before": len(train_rows) + len(val_rows),
         "total_unique_inchi_before": 10, "total_after_dedup": 10,
         "train_rows": len(train_rows), "val_rows": len(val_rows),
         "val_rows_from_benchmark_overlap": 1, "n_input_assays": 2,
         "n_kept_assays": 2, "n_dropped_assays": 0, "seed": 1, "val_frac": 0.10,
         "num_train_shards": 1,
         "filter_thresholds": {"min_pos_per_assay": 100, "min_neg_per_assay": 100,
                               "min_valid_per_assay": 1000}}))
    bench = tmp_path / "bench"
    bench.mkdir()
    pd.DataFrame({"smiles": ["OC=CC(=O)O", "CC(=O)O"], "benchmark": ["x", "x"]}).to_csv(
        bench / "x__test.csv", index=False)
    (bench / "test_smiles_union.txt").write_text("OC=CC(=O)O\nCC(=O)O\n")
    return monroe, bench


def test_strict_exclusion_end_to_end_synthetic(tmp_path, monkeypatch):
    monroe, bench = _synthetic_corpus(tmp_path)
    out = tmp_path / "bio2d"
    out.mkdir()
    monkeypatch.setattr(pcba, "MONROE_DIR", monroe)
    monkeypatch.setattr(pcba, "BENCH_DIR", bench)
    monkeypatch.setattr(pcba, "OUT_DIR", out)
    monkeypatch.setattr(pcba, "WORK_DIR", out / "work")
    (out / "work").mkdir()

    def log(msg):
        print(msg, flush=True)

    pcba.stage_canonicalize(out / "work", workers=1, log=log)
    pcba.stage_benchmark(out / "work", workers=1, log=log)
    audit = pcba.stage_emit(out / "work", log=log)

    train = (out / "train.smiles").read_text().splitlines()
    val = (out / "val.smiles").read_text().splitlines()
    assert "CCO" in train, "dedup keeps canonical once"
    assert train.count("CCO") == 1, "canonical dedup within split"
    assert "CC(=O)O" not in train, "STRICT: benchmark test mol dropped from train"
    assert "CC(=O)O" in val, "val KEEPS benchmark test mol"
    assert "Oc1ccccc1" in val
    assert "not_a_smiles" not in train and "C" not in train
    assert audit["excluded_as_benchmark_test_from_train"] == 1
    assert audit["train_test_smiles_overlap"] == 0
    assert audit["final_train_count"] == len(train)
    lab = np.load(out / "labels_train.npy")
    assert lab.shape == (len(train), 2)
    i = train.index("CCO")
    assert lab[i, 0] == 0.0 and np.array_equal(lab[i], [0.0, 1.0])
    # assay_ids order == manifest
    assert json.loads((out / "assay_ids.json").read_text()) == ["assayID-1", "assayID-2"]
    a = json.loads((out / "audit.json").read_text())
    assert a["assay_filter"]["kept"] == 2
    assert a["canonicalize"]["train"]["parse_fail"] == 1
    assert a["canonicalize"]["train"]["drop_fragment"] == 1
    assert a["canonicalize"]["train"]["drop_size"] == 1
    assert a["canonicalize"]["train"]["duplicates_removed"] == 1
