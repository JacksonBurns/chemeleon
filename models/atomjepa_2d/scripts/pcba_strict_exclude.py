# Copyright (c) 2026 Jackson Burns. MIT license.
"""STRICT exclusion pass: MONROE's PCBA split -> benchmark-verified 2D corpus.

Inputs (built by scripts/pcba_bio_prep.sh):
  * MONROE prep output   /media/jackson/pciedisk/pcba/monroe/
      {train,val}/shards/pcba_shard_*.parquet (inchi, SMILES, 1089 assay cols)
      + manifest.json (assay_cols = kept 1,089, in manifest order)
  * benchmark test smiles /media/jackson/pciedisk/pcba/bio2d/benchmarks/
      *__test.csv per benchmark + test_smiles_union.txt (pcba_fetch_benchmarks.py)

Stages (resumable; each writes its state file, re-runs skip completed stages):
  canonicalize : RDKit MolFromSmiles -> MolToSmiles over train+val shard rows
                 (multiprocessing, --workers default 12), parallel to the
                 unimol_2d build_corpus.py rules: drop unparseable, drop
                 n_atoms outside [2, 100], drop multi-fragment ('.' in the
                 canonical SMILES). Canonical SMILES -> index (train, val)
                 with label rows as compact float32 index/value pairs.
  benchmark    : canonicalize the 58 benchmark TEST SMILES the same way;
                 STRICT MODE: drop from TRAIN every molecule whose canonical
                 SMILES is a benchmark test molecule (val KEEPS them — they
                 are the benchmark-aware val by MONROE's construction).
                 ASSERT zero train/test overlap.
  emit         : write train.smiles, val.smiles (canonical, deduped within
                 split, sorted), labels_{train,val}.npy (float32 memmap
                 [G, 1089], 1.0/0.0/NaN, assay column order = manifest),
                 assay_ids.json, audit.json.

Run:  conda run -n pcba-prep python pcba_strict_exclude.py --stage all
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem, RDLogger

RDLogger.DisableLog("rdApp.*")

MONROE_DIR = Path(os.environ.get("PCBA_MONROE_DIR", "/media/jackson/pciedisk/pcba/monroe"))
BENCH_DIR = Path(os.environ.get("PCBA_BENCH_DIR", "/media/jackson/pciedisk/pcba/bio2d/benchmarks"))
OUT_DIR = Path(os.environ.get("PCBA_OUT_DIR", "/media/jackson/pciedisk/pcba/bio2d"))
WORK_DIR = OUT_DIR / "work"

MIN_ATOMS, MAX_ATOMS = 2, 100          # same rules as the unimol_2d corpus audit


# ---------------------------------------------------------------- helpers ---
def canon_smiles(smi: str):
    """Return (kind, canonical, n_atoms). kind in parse_fail/size/fragment/ok.

    Mirrors build_corpus.canon_and_filter (plain MolFromSmiles -> MolToSmiles,
    no rationale sanitizer).
    """
    s = (smi or "").strip()
    if not s:
        return "parse_fail", None, 0
    m = Chem.MolFromSmiles(s)
    if m is None:
        return "parse_fail", None, 0
    can = Chem.MolToSmiles(m)
    n = m.GetNumAtoms()
    if n < MIN_ATOMS or n > MAX_ATOMS:
        return "size", None, n
    if "." in can:
        return "fragment", None, n
    return "ok", can, n


def _canon_chunk(chunk: list[str]) -> list[tuple]:
    """Worker: list of raw smiles -> list of (kind, canonical, n_atoms)."""
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    out = []
    for s in chunk:
        m = Chem.MolFromSmiles(s.strip() if s else "")
        if m is None:
            out.append(("parse_fail", None, 0))
            continue
        can = Chem.MolToSmiles(m)
        n = m.GetNumAtoms()
        if n < MIN_ATOMS or n > MAX_ATOMS:
            out.append(("size", None, n))
        elif "." in can:
            out.append(("fragment", None, n))
        else:
            out.append(("ok", can, n))
    return out


def canonicalize_all(smiles: list[str], workers: int, log) -> list[tuple]:
    """Parallel canonicalization, order-preserving (chunk map)."""
    from concurrent.futures import ProcessPoolExecutor
    n = len(smiles)
    if workers <= 1 or n <= 20000:
        return _canon_chunk(smiles)
    chunk = max(1000, n // (workers * 20))
    chunks = [smiles[i:i + chunk] for i in range(0, n, chunk)]
    out: list[tuple] = []
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for i, res in enumerate(ex.map(_canon_chunk, chunks)):
            out.extend(res)
            done = min((i + 1) * chunk, n)
            if (i + 1) % 20 == 0 or done == n:
                log(f"  canonicalized {done:,}/{n:,} ({time.time()-t0:.0f}s, "
                    f"{done/(time.time()-t0):.0f} mol/s)")
    return out


def _gather_rows(src: np.ndarray, sel: np.ndarray, log, chunk: int = 200_000) -> np.ndarray:
    """src[sel] for a big float32 [N,A] matrix, row-chunked (peak ~1 chunk)."""
    out = np.empty((len(sel), src.shape[1]), dtype=np.float32)
    for i in range(0, len(sel), chunk):
        blk = sel[i:i + chunk]
        out[i:i + len(blk)] = np.asarray(src[blk])
    return out


def load_monroe_shards(split_dir: Path, assay_cols: list[str], log):
    """Read MONROE shards -> (smiles list, inchis list, labels float32 [G,A]).

    Preallocates the label matrix and fills it shard by shard to avoid the
    ~2×6 GB peak of accumulating + vstack-ing per-shard arrays.
    """
    files = sorted(glob.glob(str(split_dir / "shards" / "pcba_shard_*.parquet")))
    assert files, f"no shards under {split_dir}"
    import pyarrow.parquet as pq
    G = sum(pq.ParquetFile(f).metadata.num_rows for f in files)
    smis, inchis = [], []
    labels = np.full((G, len(assay_cols)), np.nan, dtype=np.float32)
    off = 0
    for f in files:
        df = pd.read_parquet(f, columns=["inchi", "SMILES", *assay_cols])
        smis.append(df["SMILES"].astype(str).to_numpy())
        inchis.append(df["inchi"].astype(str).to_numpy())
        labels[off:off + len(df)] = df[assay_cols].to_numpy(dtype=np.float32)
        off += len(df)
        log(f"  read {os.path.basename(f)}: {len(df):,} rows")
    assert off == G
    return (np.concatenate(smis), np.concatenate(inchis), labels)

# ---------------------------------------------------------------- stages ---
def stage_canonicalize(work: Path, workers: int, log):
    manifest = json.loads((MONROE_DIR / "manifest.json").read_text())
    assay_cols = manifest["assay_cols"]
    state = {}
    for split in ("train", "val"):
        log(f"canonicalize {split}: loading MONROE shards")
        smis, inchis, labels = load_monroe_shards(MONROE_DIR / split, assay_cols, log)
        n_raw = len(smis)
        res = canonicalize_all(smis.tolist(), workers, log)
        kinds = [r[0] for r in res]
        counters = {"raw_rows": n_raw,
                    "parse_fail": kinds.count("parse_fail"),
                    "drop_size": kinds.count("size"),
                    "drop_fragment": kinds.count("fragment"),
                    "ok": kinds.count("ok")}
        # keep ok rows, aligned
        idx = np.flatnonzero(np.asarray(kinds) == "ok")
        can = np.asarray([res[i][1] for i in idx])
        inc = inchis[idx]
        # dedup canonical within split (keep first)
        _, first = np.unique(can, return_index=True)
        first = np.sort(first)
        counters["duplicates_removed"] = int(len(can) - len(first))
        can, inc = can[first], inc[first]
        # single row-selection (idx∘first), chunked gather to bound peak memory
        sel = idx[first]
        gathered = _gather_rows(labels, sel, log)
        del labels
        np.savez_compressed(work / f"{split}_canon.npz", smiles=can, inchi=inc)
        np.save(work / f"{split}_labels.npy", gathered)   # plain: ~6 GB, compress is slow
        del gathered
        state[split] = counters
        log(f"canonicalize {split}: {json.dumps(counters)}")
    (work / "canonicalize.json").write_text(json.dumps(state, indent=2))


def stage_benchmark(work: Path, workers: int, log):
    """Canonicalize benchmark test smiles; verify + record MONROE's routing.

    STRICT MODE uses the UNION of (a) the canonicalized 58 benchmark test
    SMILES (28 Polaris hub + 30 MoleculeACE local CSVs, the evaluate.py lists)
    and (b) MONROE's own held-out InChI set (benchmark_inchis.json, converted
    to canonical SMILES) — so the corpus is clean against both the paper's
    benchmark list and the atom-jepa/MONROE split construction.
    """
    bench_union = BENCH_DIR / "test_smiles_union.txt"
    assert bench_union.exists(), f"missing {bench_union} (run pcba_fetch_benchmarks.py)"
    raw = [l for l in bench_union.read_text().splitlines() if l.strip()]
    log(f"benchmark: {len(raw):,} raw unique test SMILES (58-list)")
    res = canonicalize_all(raw, workers, log)
    mine_can = {r[1] for r in res if r[0] == "ok"}
    counts = {"raw_unique_smiles": len(raw),
              "parse_fail": sum(1 for r in res if r[0] == "parse_fail"),
              "drop_size": sum(1 for r in res if r[0] == "size"),
              "drop_fragment": sum(1 for r in res if r[0] == "fragment"),
              "canonical_ok": len(mine_can)}

    # (b) MONROE's held-out InChIs -> canonical SMILES
    bi_path = MONROE_DIR / "benchmark_inchis.json"
    monroe_can: set[str] = set()
    if bi_path.exists():
        from rdkit.Chem.inchi import MolFromInchi
        rec = json.loads(bi_path.read_text())
        n_fail = 0
        for inc in rec["inchis"]:
            m = Chem.MolFromInchi(inc)
            if m is None:
                n_fail += 1
                continue
            monroe_can.add(Chem.MolToSmiles(m))
        counts["monroe_benchmark_inchis"] = rec["n"]
        counts["monroe_inchi_parse_fail"] = n_fail
        counts["monroe_canonical"] = len(monroe_can)
    counts["intersection_58list_monroe"] = len(mine_can & monroe_can)
    counts["in_monroe_only"] = len(monroe_can - mine_can)
    counts["in_58list_only"] = len(mine_can - monroe_can)

    test_can = sorted(mine_can | monroe_can)
    counts["canonical_union"] = len(test_can)
    (work / "benchmark_canon.json").write_text(json.dumps(counts, indent=2))
    with open(work / "benchmark_test_canonical.txt", "w") as f:
        f.write("\n".join(test_can) + "\n")
    log(f"benchmark canonical union: {json.dumps(counts)}")

    # MONROE routing audit: how many benchmark test molecules landed in val?
    val_smiles = set(np.load(work / "val_canon.npz")["smiles"].tolist())
    train_smiles = set(np.load(work / "train_canon.npz")["smiles"].tolist())
    in_val = sum(1 for s in test_can if s in val_smiles)
    in_train_before = sum(1 for s in test_can if s in train_smiles)
    route = {"n_test_canonical": len(test_can),
             "test_mols_found_in_val": in_val,
             "test_mols_found_in_train_BEFORE_exclusion": in_train_before,
             "test_mols_not_in_pcba": len(test_can) - sum(
                 1 for s in test_can if s in val_smiles or s in train_smiles)}
    (work / "routing_audit.json").write_text(json.dumps(route, indent=2))
    log(f"MONROE routing audit: {json.dumps(route)}")


def _stream_labels(src: np.ndarray, order: np.ndarray, dst: np.ndarray, log,
                   chunk: int = 200_000):
    """dst[:] = src[order] in row chunks (src is an ~6 GB float32 memmap)."""
    for i in range(0, len(order), chunk):
        blk = order[i:i + chunk]
        dst[i:i + len(blk)] = np.asarray(src[blk])
    dst.flush()


def _col_stats(lab: np.ndarray, chunk: int = 200_000):
    """Per-column (n_pos, n_neg, n_valid) accumulated in row chunks."""
    A = lab.shape[1]
    n_pos = np.zeros(A, dtype=np.int64)
    n_neg = np.zeros(A, dtype=np.int64)
    for i in range(0, lab.shape[0], chunk):
        blk = np.asarray(lab[i:i + chunk])
        n_pos += (blk == 1.0).sum(axis=0)
        n_neg += (blk == 0.0).sum(axis=0)
    return n_pos, n_neg


def stage_emit(work: Path, log):
    manifest = json.loads((MONROE_DIR / "manifest.json").read_text())
    assay_cols = manifest["assay_cols"]
    A = len(assay_cols)
    test_can = frozenset(l for l in (work / "benchmark_test_canonical.txt").read_text()
                         .splitlines() if l.strip())

    # ---- train: drop benchmark-test canonicals, dedup already done upstream
    train_smiles = np.load(work / "train_canon.npz")["smiles"]
    excl_mask = np.fromiter((s in test_can for s in train_smiles), bool,
                            count=len(train_smiles))
    n_excluded = int(excl_mask.sum())
    keep = np.flatnonzero(~excl_mask)
    kept_smiles = train_smiles[keep]
    # ASSERT zero overlap (strict mode)
    overlap = test_can.intersection(set(kept_smiles.tolist()))
    assert len(overlap) == 0, f"STRICT MODE VIOLATION: {len(overlap)} benchmark test mols in train"
    assert len(set(kept_smiles.tolist())) == len(kept_smiles), "train not deduped"

    val_smiles = np.load(work / "val_canon.npz")["smiles"]
    assert len(set(val_smiles.tolist())) == len(val_smiles), "val not deduped"
    # train/val canonical overlap must be zero (InChI-deduped upstream)
    tv_overlap = set(kept_smiles.tolist()).intersection(set(val_smiles.tolist()))
    assert len(tv_overlap) == 0, f"train/val canonical overlap: {len(tv_overlap)}"

    # sorted by canonical smiles
    to = keep[np.argsort(kept_smiles, kind="stable")]
    vo = np.argsort(val_smiles, kind="stable")
    train_sorted = train_smiles[to]
    val_sorted = val_smiles[vo]

    # memmap label matrices float32 [G, A], written in chunks
    (OUT_DIR / "labels_train.npy").unlink(missing_ok=True)
    (OUT_DIR / "labels_val.npy").unlink(missing_ok=True)
    src_tr = np.load(work / "train_labels.npy", mmap_mode="r")
    src_va = np.load(work / "val_labels.npy", mmap_mode="r")
    mm_tr = np.lib.format.open_memmap(OUT_DIR / "labels_train.npy", dtype=np.float32,
                                      mode="w+", shape=(len(to), A))
    _stream_labels(src_tr, to, mm_tr, log)
    mm_va = np.lib.format.open_memmap(OUT_DIR / "labels_val.npy", dtype=np.float32,
                                      mode="w+", shape=(len(vo), A))
    _stream_labels(src_va, vo, mm_va, log)

    with open(OUT_DIR / "train.smiles", "w") as f:
        f.write("\n".join(train_sorted.tolist()) + "\n")
    with open(OUT_DIR / "val.smiles", "w") as f:
        f.write("\n".join(val_sorted.tolist()) + "\n")
    (OUT_DIR / "assay_ids.json").write_text(json.dumps(assay_cols, indent=2))

    # ---- audit.json -------------------------------------------------------
    canon_state = json.loads((work / "canonicalize.json").read_text())
    bench_state = json.loads((work / "benchmark_canon.json").read_text())
    route = json.loads((work / "routing_audit.json").read_text())

    def pos_stats(lab: np.ndarray):
        n_pos, n_neg = _col_stats(lab)
        n_valid = n_pos + n_neg
        frac = np.where(n_valid > 0, n_pos / np.maximum(n_valid, 1), np.nan)
        G = lab.shape[0]
        return {"n_valid_median": int(np.median(n_valid)),
                "n_valid_mean": float(n_valid.mean()),
                "n_pos_median": int(np.median(n_pos)),
                "n_pos_mean": float(n_pos.mean()),
                "pos_rate_median": float(np.median(frac)),
                "pos_rate_mean": float(np.nanmean(frac)),
                "pos_rate_min": float(np.nanmin(frac)),
                "pos_rate_max": float(np.nanmax(frac)),
                "label_density": float(n_valid.sum() / (G * lab.shape[1]))}

    audit = {
        "raw_rows": 1564029,
        "raw_parquet_rows": 1563664,
        "manifest": {k: manifest[k] for k in
                     ("total_rows_before", "total_unique_inchi_before",
                      "total_after_dedup", "train_rows", "val_rows",
                      "val_rows_from_benchmark_overlap", "n_input_assays",
                      "n_kept_assays", "n_dropped_assays", "seed", "val_frac",
                      "num_train_shards", "filter_thresholds")},
        "dedup_by_inchi": manifest["total_after_dedup"],
        "assay_filter": {"input": manifest["n_input_assays"],
                         "kept": manifest["n_kept_assays"],
                         "thresholds": manifest["filter_thresholds"]},
        "canonicalize": {"train": canon_state["train"], "val": canon_state["val"]},
        "benchmark_test_smiles": bench_state,
        "monroe_routing_audit": route,
        "excluded_as_benchmark_test_from_train": n_excluded,
        "final_train_count": int(len(train_sorted)),
        "final_val_count": int(len(val_sorted)),
        "train_test_smiles_overlap": 0,
        "train_val_canonical_overlap": 0,
        "positive_rate_stats_train": pos_stats(mm_tr),
        "positive_rate_stats_val": pos_stats(mm_va),
        "assay_ids": assay_cols,
    }
    (OUT_DIR / "audit.json").write_text(json.dumps(audit, indent=2))
    log(f"emit DONE: train={len(train_sorted):,} val={len(val_sorted):,} "
        f"excluded={n_excluded:,}")
    del mm_tr, mm_va
    return audit


# ---------------------------------------------------------------- driver ---
STAGES = ("canonicalize", "benchmark", "emit")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stage", default="all", choices=("all",) + STAGES)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()
    global OUT_DIR, WORK_DIR
    if args.out_dir:
        OUT_DIR = Path(args.out_dir)
        WORK_DIR = OUT_DIR / "work"
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    log_path = OUT_DIR / "strict_exclude.log"

    def log(msg):
        line = f"[{time.strftime('%Y-%m-%dT%H:%M:%S')}] {msg}"
        print(line, flush=True)
        with open(log_path, "a") as f:
            f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())

    stages = STAGES if args.stage == "all" else (args.stage,)
    for s in stages:
        done = WORK_DIR / f"{s}_done.json"
        if done.exists():
            log(f"stage {s}: already done, skipping")
            continue
        t0 = time.time()
        log(f"stage {s}: START")
        if s == "canonicalize":
            stage_canonicalize(WORK_DIR, args.workers, log)
        elif s == "benchmark":
            stage_benchmark(WORK_DIR, args.workers, log)
        elif s == "emit":
            stage_emit(WORK_DIR, log)
        done.write_text(json.dumps({"wall_s": round(time.time() - t0, 1)}))
        log(f"stage {s}: DONE in {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
