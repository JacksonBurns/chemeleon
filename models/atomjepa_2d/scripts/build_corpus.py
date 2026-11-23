# Copyright (c) 2026 Jackson Burns. MIT license.
"""Task 2: build the Atom-JEPA-2D pretraining corpus from the Uni-Mol 19M SMILES.

Pipeline (stages, each resumable; intermediate shards kept on disk):

  canonicalize : stream /media/jackson/pciedisk/unimol/unimol_19M.smiles with N
                 byte-range worker processes. Per line: plain RDKit
                 MolFromSmiles -> MolToSmiles (NO rdRationaleSanitizer).
                 Drop unparseable, drop n_atoms outside [2,100], drop
                 multi-fragment (a '.' in the canonical SMILES). Exclude any
                 canonical form present in the canonicalized valid set.
                 Each worker appends its survivors to its own shard file.
  merge-valid  : canonicalize + dedupe the 98,844 valid SMILES ->
                 valid_canonical.smiles, and emit the canonical valid set used
                 for exclusion.
  merge-train  : external `sort -u` over the shards -> train_canonical.smiles.
  stats        : parallel re-canonicalization pass over the final train file
                 -> atom-count stats (avg/max) + canonicalization idempotence
                 check, then write audit.json.

Usage:
    conda run -n chemeleon --no-capture-output python scripts/build_corpus.py --stage all
    (or --stage canonicalize|merge-valid|merge-train|stats)

Progress goes to models/atomjepa_2d/output/build_corpus.log (flushed), never
only to piped stdout.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from rdkit import Chem, RDLogger

RDLogger.DisableLog("rdApp.*")

RAW_TRAIN = Path("/media/jackson/pciedisk/unimol/unimol_19M.smiles")
RAW_VALID = Path("/media/jackson/pciedisk/unimol/unimol_valid_100k.smiles")
OUT_DIR = Path("/media/jackson/pciedisk/unimol/unimol_2d")
SHARD_DIR = OUT_DIR / "shards"
TRAIN_OUT = OUT_DIR / "train_canonical.smiles"
VALID_OUT = OUT_DIR / "valid_canonical.smiles"
VALID_SET_OUT = OUT_DIR / "valid_canonical_set.txt"
AUDIT_OUT = OUT_DIR / "audit.json"
LOG_PATH = Path(__file__).resolve().parent.parent / "output" / "build_corpus.log"

MIN_ATOMS, MAX_ATOMS = 2, 100
N_WORKERS = 12


# ---------------------------------------------------------------- logging ----
class Log:
    """Append-flushed progress log shared by main process and workers."""

    def __init__(self, path: Path = LOG_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = open(self.path, "a")

    def __call__(self, msg: str) -> None:
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
        print(line, flush=True)
        self._fh.write(line + "\n")
        self._fh.flush()
        os.fsync(self._fh.fileno())

    def close(self) -> None:
        self._fh.close()


# ------------------------------------------------------------ canonicalize ---
def canon_and_filter(smi: str, valid_set: frozenset[str] | None):
    """Return (kind, canonical_smiles, n_atoms).

    kind in {"parse_fail", "size", "fragment", "valid_overlap", "ok"}.
    Only "ok" carries a usable canonical string.
    """
    s = smi.strip()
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
    if valid_set is not None and can in valid_set:
        return "valid_overlap", None, n
    return "ok", can, n


def _line_ranges(path: Path, n_parts: int):
    """Split a text file into n_parts byte ranges snapped to line boundaries."""
    size = path.stat().st_size
    bounds = [0]
    with open(path, "rb") as f:
        for i in range(1, n_parts):
            target = size * i // n_parts
            f.seek(target)
            f.readline()  # discard partial line -> boundary is a real line start
            bounds.append(f.tell())
    bounds.append(size)
    return [(bounds[i], bounds[i + 1]) for i in range(n_parts)]


def _canon_worker(args) -> dict:
    shard_id, (start, end), valid_set_path, log_path = args
    log = Log(log_path)
    valid_set: frozenset[str] | None = None
    if valid_set_path and Path(valid_set_path).exists():
        valid_set = frozenset(
            line.rstrip("\n") for line in open(valid_set_path) if line.strip()
        )
    counters = {
        "raw_lines": 0, "parse_fail": 0, "drop_size": 0, "drop_fragment": 0,
        "excluded_valid": 0, "kept": 0, "sum_atoms_kept": 0, "max_atoms_kept": 0,
        "min_atoms_kept": 10**9,
    }
    SHARD_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SHARD_DIR / f"shard_{shard_id:02d}.smiles"
    t0 = time.time()
    with open(RAW_TRAIN, "rb") as fin, open(out_path, "w") as fout:
        fin.seek(start)  # _line_ranges boundaries are snapped to line starts
        pos = fin.tell()
        while pos < end:
            line = fin.readline()
            if not line:
                break
            pos = fin.tell()
            kind, can, n = canon_and_filter(line.decode("utf-8", "replace"), valid_set)
            counters["raw_lines"] += 1
            if kind == "ok":
                counters["kept"] += 1
                counters["sum_atoms_kept"] += n
                counters["max_atoms_kept"] = max(counters["max_atoms_kept"], n)
                counters["min_atoms_kept"] = min(counters["min_atoms_kept"], n)
                fout.write(can + "\n")
            elif kind == "parse_fail":
                counters["parse_fail"] += 1
            elif kind == "size":
                counters["drop_size"] += 1
            elif kind == "fragment":
                counters["drop_fragment"] += 1
            elif kind == "valid_overlap":
                counters["excluded_valid"] += 1
            if counters["raw_lines"] % 500_000 == 0:
                log(f"  shard {shard_id:02d}: {counters['raw_lines']:,} lines "
                    f"({time.time() - t0:.0f}s, {counters['raw_lines'] / (time.time() - t0):.0f} mol/s)")
                fout.flush()
    counters["shard"] = shard_id
    counters["out"] = str(out_path)
    counters["wall_s"] = round(time.time() - t0, 1)
    log(f"  shard {shard_id:02d} DONE: {json.dumps(counters)}")
    log.close()
    return counters


def stage_canonicalize(log: Log, workers: int, skip_if_done: bool = True) -> list[dict]:
    counters_path = OUT_DIR / "shard_counters.json"
    if skip_if_done and counters_path.exists() and len(list(SHARD_DIR.glob("shard_*.smiles"))) == workers:
        log(f"stage canonicalize: shards already present, reusing {counters_path}")
        return json.loads(counters_path.read_text())
    ranges = _line_ranges(RAW_TRAIN, workers)
    valid_set_path = VALID_SET_OUT if VALID_SET_OUT.exists() else None
    log(f"stage canonicalize: {workers} shards, valid_set={valid_set_path}")
    tasks = [(i, r, str(valid_set_path) if valid_set_path else None, str(LOG_PATH))
             for i, r in enumerate(ranges)]
    import multiprocessing as mp
    ctx = mp.get_context("fork")
    with ctx.Pool(workers) as pool:
        results = pool.map(_canon_worker, tasks)
    results.sort(key=lambda d: d["shard"])
    total_raw = sum(r["raw_lines"] for r in results)
    covered = (total_raw == 19_152_324)
    if not covered:
        log(f"!! canonicalize coverage FAIL: {total_raw:,} of 19,152,324 raw lines")
        raise SystemExit(f"line coverage {total_raw} != 19152324")
    counters_path.write_text(json.dumps(results, indent=2))
    log(f"stage canonicalize DONE: {total_raw:,} raw lines (coverage OK), "
        f"{sum(r['kept'] for r in results):,} kept (pre-dedupe)")
    return results


# ------------------------------------------------------------- merge-valid ---
def stage_merge_valid(log: Log, workers: int) -> dict:
    t0 = time.time()
    raw = [l.strip() for l in open(RAW_VALID) if l.strip()]
    out: list[str] = []
    n_fail = n_size = n_frag = 0
    atom_counts: list[int] = []
    for i, s in enumerate(raw):
        kind, can, n = canon_and_filter(s, None)
        if kind == "ok":
            out.append(can)
            atom_counts.append(n)
        elif kind == "parse_fail":
            n_fail += 1
        elif kind == "size":
            n_size += 1
        elif kind == "fragment":
            n_frag += 1
        if (i + 1) % 20_000 == 0:
            log(f"  merge-valid: {i+1}/{len(raw)}")
    unique = sorted(set(out))
    VALID_OUT.write_text("\n".join(unique) + "\n")
    # Full canonical valid set (all parseable, incl. fragments/oversize) for
    # train-side exclusion, so no valid molecule survives under a filter-exempt guise.
    all_canon = set()
    for s in raw:
        m = Chem.MolFromSmiles(s)
        if m is not None:
            all_canon.add(Chem.MolToSmiles(m))
    VALID_SET_OUT.write_text("\n".join(sorted(all_canon)) + "\n")
    stats = {
        "valid_raw": len(raw), "valid_parse_fail": n_fail,
        "valid_drop_size": n_size, "valid_drop_fragment": n_frag,
        "valid_final": len(unique),
        "valid_avg_atoms": round(sum(atom_counts) / max(1, len(atom_counts)), 3),
        "valid_max_atoms": max(atom_counts) if atom_counts else 0,
    }
    (OUT_DIR / "valid_stats.json").write_text(json.dumps(stats, indent=2))
    log(f"stage merge-valid DONE {json.dumps(stats)} in {time.time()-t0:.1f}s")
    return stats


# ------------------------------------------------------------- merge-train ---
def stage_merge_train(log: Log) -> dict:
    """Dedupe + sort shards with external sort -> train_canonical.smiles."""
    shards = sorted(str(p) for p in SHARD_DIR.glob("shard_*.smiles"))
    pre = sum(_count_lines(p) for p in shards)
    log(f"stage merge-train: {pre:,} pre-dedupe lines in {len(shards)} shards")
    tmp = OUT_DIR / "sorted_tmp"
    tmp.mkdir(exist_ok=True)
    env = dict(os.environ, LC_ALL="C", TMPDIR=str(tmp))
    t0 = time.time()
    cmd = ["sort", "-u", "-S", "2G", "--parallel=4", "-T", str(tmp), *shards]
    with open(TRAIN_OUT, "w") as fout:
        subprocess.run(cmd, stdout=fout, env=env, check=True)
    n_final = _count_lines(TRAIN_OUT)
    log(f"stage merge-train DONE: pre={pre:,} final={n_final:,} "
        f"dupes={pre - n_final:,} ({time.time()-t0:.1f}s)")
    return {"pre_dedupe_lines": pre, "train_final": n_final,
            "duplicates_removed": pre - n_final}


def _count_lines(path: Path) -> int:
    n = 0
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            n += chunk.count(b"\n")
    return n


# ------------------------------------------------------------------ stats ----
def _stats_worker(args) -> dict:
    (start, end), log_path = args
    log = Log(log_path)
    n = 0
    sum_atoms = 0
    max_atoms = 0
    non_canonical = 0
    fails = 0
    t0 = time.time()
    with open(TRAIN_OUT, "rb") as fin:
        fin.seek(start)  # boundaries snapped to line starts by _line_ranges
        pos = fin.tell()
        while pos < end:
            line = fin.readline()
            if not line:
                break
            pos = fin.tell()
            s = line.decode("utf-8", "replace").strip()
            m = Chem.MolFromSmiles(s)
            if m is None:
                fails += 1
                continue
            n += 1
            a = m.GetNumAtoms()
            sum_atoms += a
            max_atoms = max(max_atoms, a)
            if Chem.MolToSmiles(m) != s:
                non_canonical += 1
            if n % 500_000 == 0:
                log(f"  stats: {n:,} ({time.time()-t0:.0f}s)")
    return {"lines_ok": n, "sum_atoms": sum_atoms, "max_atoms": max_atoms,
            "non_canonical": non_canonical, "parse_fail": fails}


def stage_stats(log: Log, workers: int) -> dict:
    ranges = _line_ranges(TRAIN_OUT, workers)
    import multiprocessing as mp
    ctx = mp.get_context("fork")
    with ctx.Pool(workers) as pool:
        res = pool.map(_stats_worker, [(r, str(LOG_PATH)) for r in ranges])
    agg = {k: sum(r[k] for r in res) for k in
           ("lines_ok", "sum_atoms", "max_atoms", "non_canonical", "parse_fail")}
    agg["max_atoms"] = max(r["max_atoms"] for r in res)
    agg["avg_atoms"] = round(agg["sum_atoms"] / max(1, agg["lines_ok"]), 3)
    log(f"stage stats DONE {json.dumps(agg)}")
    return agg


# ------------------------------------------------------------------ audit ----
def write_audit(log: Log, canon_counters: list[dict], valid_stats: dict,
                merge_stats: dict, agg_stats: dict, workers: int) -> dict:
    tot = lambda k: sum(r[k] for r in canon_counters)  # noqa: E731
    train_set = set(l.rstrip("\n") for l in open(TRAIN_OUT))
    valid_set = set(l.rstrip("\n") for l in open(VALID_OUT))
    overlap = len(train_set & valid_set)
    audit = {
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "raw_corpus": str(RAW_TRAIN),
        "workers": workers,
        "raw_lines": tot("raw_lines"),
        "parse_failures": tot("parse_fail"),
        "dropped_by_size": tot("drop_size"),
        "dropped_by_fragment": tot("drop_fragment"),
        "excluded_valid_overlap": tot("excluded_valid"),
        "pre_dedupe_lines": merge_stats["pre_dedupe_lines"],
        "duplicates_removed": merge_stats["duplicates_removed"],
        "final_train_count": merge_stats["train_final"],
        "final_valid_count": valid_stats["valid_final"],
        "valid_raw_count": valid_stats["valid_raw"],
        "valid_parse_failures": valid_stats["valid_parse_fail"],
        "valid_dropped_by_size": valid_stats["valid_drop_size"],
        "valid_dropped_by_fragment": valid_stats["valid_drop_fragment"],
        "overlap_of_valid_with_train": overlap,
        "avg_atoms_final_train": agg_stats["avg_atoms"],
        "max_atoms_final_train": agg_stats["max_atoms"],
        "idempotence_recheck_non_canonical": agg_stats["non_canonical"],
        "idempotence_recheck_parse_fail": agg_stats["parse_fail"],
        "filters": {"min_atoms": MIN_ATOMS, "max_atoms": MAX_ATOMS,
                    "drop_multi_fragment": True,
                    "canonicalizer": "rdkit Chem.MolFromSmiles/MolToSmiles"},
    }
    AUDIT_OUT.write_text(json.dumps(audit, indent=2))
    log(f"audit.json: overlap={overlap} final_train={audit['final_train_count']:,} "
        f"final_valid={audit['final_valid_count']:,}")
    assert overlap == 0, f"VALID LEAK: {overlap} molecules in train"
    assert audit["raw_lines"] == 19_152_324, f"raw line count mismatch: {audit['raw_lines']}"
    return audit


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all",
                    choices=["all", "canonicalize", "merge-valid", "merge-train",
                             "stats", "audit"])
    ap.add_argument("--workers", type=int, default=N_WORKERS)
    a = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log = Log()
    log(f"=== build_corpus stage={a.stage} workers={a.workers} ===")

    valid_stats = canon_counters = merge_stats = agg_stats = None

    if a.stage in ("all", "merge-valid"):
        valid_stats = stage_merge_valid(log, a.workers)
    if a.stage in ("all", "canonicalize"):
        canon_counters = stage_canonicalize(log, a.workers)
    if a.stage in ("all", "merge-train"):
        merge_stats = stage_merge_train(log)
    if a.stage in ("all", "stats"):
        agg_stats = stage_stats(log, a.workers)
        (OUT_DIR / "stats.json").write_text(json.dumps(agg_stats, indent=2))
    if a.stage in ("all", "audit"):
        valid_stats = json.loads((OUT_DIR / "valid_stats.json").read_text())
        canon_counters = json.loads((OUT_DIR / "shard_counters.json").read_text())
        pre = sum(r["kept"] for r in canon_counters)
        final = _count_lines(TRAIN_OUT)
        merge_stats = {"pre_dedupe_lines": pre, "train_final": final,
                       "duplicates_removed": pre - final}
        agg_stats = json.loads((OUT_DIR / "stats.json").read_text())
        audit = write_audit(log, canon_counters, valid_stats, merge_stats,
                            agg_stats, a.workers)
        print(json.dumps(audit, indent=2), flush=True)
    log.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
