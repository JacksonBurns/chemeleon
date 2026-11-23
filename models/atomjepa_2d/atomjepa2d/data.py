# Copyright (c) 2026 Jackson Burns. MIT license.
"""Data pipeline: stream a SMILES file, featurize (RIGR batch featurizer),
build views (recipe A / recipe B), collate into a training dict.

* ``ShardedTextIterable`` — IterableDataset over a text file of SMILES,
  byte-range sharded across DataLoader workers (boundaries snapped to line
  starts), block-shuffled with a per-(epoch, worker) seed using a reservoir
  of ``shuffle_block`` lines.
* ``collate_fn`` — list[str] -> BatchCuikMolGraph (RIGR, in-worker) ->
  per-graph views on CPU -> dict of tensors + subgraph objects. RIGR/RDKit
  crashes on a molecule are counted and skipped (never crash the stream).

Runtime imports: torch, numpy, rdkit, chemprop only (no torch_geometric /
networkx / torch_scatter).
"""
from __future__ import annotations

import random
from pathlib import Path
from typing import Dict, Iterator, List

import numpy as np
import torch
from torch.utils.data import IterableDataset

from chemprop.featurizers import CuikmolmakerMolGraphFeaturizer, BatchCuikMolGraph

from atomjepa2d.subgraph import induced_subgraph_batch
from atomjepa2d.views import ego_partition, patch_partition, rpe_features

MIN_ATOMS, MAX_ATOMS = 2, 100

_FEAT_CACHE: Dict[str, CuikmolmakerMolGraphFeaturizer] = {}


def get_featurizer(mode: str = "RIGR") -> CuikmolmakerMolGraphFeaturizer:
    """Lazy per-process featurizer singleton (DataLoader workers fork)."""
    if mode not in _FEAT_CACHE:
        _FEAT_CACHE[mode] = CuikmolmakerMolGraphFeaturizer(atom_featurizer_mode=mode)
    return _FEAT_CACHE[mode]


def line_ranges(path: Path | str, n_parts: int) -> List[tuple[int, int]]:
    """Split a text file into n_parts byte ranges snapped to line starts
    (same convention as the phase-A corpus scripts)."""
    path = Path(path)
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


class ShardedTextIterable(IterableDataset):
    """Infinite stream of SMILES lines from a file, byte-range sharded across
    DataLoader workers; block-shuffled per epoch (a reservoir of
    `shuffle_block` lines is fully shuffled with a seeded PRNG before being
    yielded)."""

    def __init__(self, path: Path | str, seed: int = 0, shuffle_block: int = 200_000,
                 shuffle: bool = True):
        self.path = str(path)
        self.seed = int(seed)
        self.shuffle_block = int(shuffle_block)
        self.shuffle = bool(shuffle)

    def __iter__(self) -> Iterator[str]:
        info = torch.utils.data.get_worker_info()
        wid = info.id if info is not None else 0
        nw = info.num_workers if info is not None else 1
        start, end = line_ranges(self.path, nw)[wid]
        epoch = 0
        while True:
            rng = random.Random(self.seed + 1000 * epoch + 7919 * wid)
            with open(self.path, "rb") as f:
                f.seek(start)
                pos = start
                block: List[str] = []
                while pos < end:
                    chunk = f.readline()
                    if not chunk:
                        break
                    pos = f.tell()
                    smi = chunk.decode("utf-8", "replace").strip()
                    if not smi:
                        continue
                    if self.shuffle:
                        block.append(smi)
                        if len(block) >= self.shuffle_block:
                            rng.shuffle(block)
                            yield from block
                            block = []
                    else:
                        yield smi
                if self.shuffle and block:
                    rng.shuffle(block)
                    yield from block
            epoch += 1


def featurize_batch(smiles: List[str], mode: str = "RIGR"
                    ) -> tuple[BatchCuikMolGraph, int]:
    """Featurize a list of SMILES with the RIGR batch featurizer. The fast
    path is the whole-batch call; on a crash, molecules are probed one-by-one
    (per-graph call — supported) and the survivors re-batched. Returns
    (batch, n_skipped). Raises only if the ENTIRE batch fails.
    """
    feat = get_featurizer(mode)
    try:
        return feat(smiles), 0
    except Exception:
        pass
    good: List[str] = []
    n_skipped = 0
    for smi in smiles:
        try:
            feat([smi])
            good.append(smi)
        except Exception:
            n_skipped += 1
    if not good:
        raise RuntimeError(f"whole collate batch failed to featurize ({len(smiles)} mols)")
    return feat(good), n_skipped


def collate_fn(smiles: List[str], p_recipe_b: float = 0.0, mode: str = "RIGR"
               ) -> Dict[str, object]:
    """list[str] -> RIGR batch -> views (CPU) -> training dict.

    Keys:
      full_obj / ctxa_obj / ctxb_obj : BatchCuikMolGraph (CPU)
      tgt_a, gtgt_a, rpe_a : target atoms of direction a (ctx = ego,
                             targets = complement) as GLOBAL atom indices,
                             their graph ids, RPE integer codes
      tgt_b, gtgt_b, rpe_b : direction b (ctx = complement, targets = ego)
      n_graphs, n_skipped
    """
    bmg, n_skipped = featurize_batch(list(smiles), mode)
    counts = torch.bincount(bmg.batch)
    starts = torch.cat([torch.zeros(1, dtype=torch.long), counts.cumsum(0)[:-1]])
    ng = int(counts.numel())

    keep_a: List[torch.Tensor] = []   # ego ctx (local ids)
    keep_b: List[torch.Tensor] = []   # complement ctx (local ids)
    tgt_a: List[torch.Tensor] = []    # complement atoms (targets for ego ctx)
    tgt_b: List[torch.Tensor] = []    # ego atoms (targets for complement ctx)
    rpe_a: List[torch.Tensor] = []
    rpe_b: List[torch.Tensor] = []

    rng = np.random.default_rng()
    ei = bmg.edge_index
    # chemprop's batched edge rows are contiguous per graph (batch is
    # non-decreasing along atoms; rev pairs + edge insertion order keep
    # edges of graph g in rows [gstart[g], gstart[g]+ecount[g])).
    ecount = torch.bincount(bmg.batch[ei[0]], minlength=ng)
    gstart = torch.cat([torch.zeros(1, dtype=torch.long), ecount.cumsum(0)[:-1]])
    for g in range(ng):
        n_g = int(counts[g])
        lo = int(starts[g])
        es, ee = int(gstart[g]), int(gstart[g] + ecount[g])
        eg = ei[:, es:ee] - lo  # local directed edges of graph g
        if p_recipe_b > 0 and rng.random() < p_recipe_b:
            idx_a, idx_b, anchor = patch_partition(n_g, eg, rng)
        else:
            idx_a, idx_b, anchor = ego_partition(n_g, eg, rng)
        keep_a.append(idx_a)
        keep_b.append(idx_b)
        tgt_a.append(idx_b)
        tgt_b.append(idx_a)
        # RPE for direction a (ctx=ego, targets=complement):
        rpe_a.append(rpe_features(n_g, eg, idx_a, idx_b, anchor))
        # direction b (ctx=complement, targets=ego). anchor dist for an ego
        # atom keeps the same code path (c in ego -> dist 0 for the anchor).
        rpe_b.append(rpe_features(n_g, eg, idx_b, idx_a, anchor))

    ctx_a = induced_subgraph_batch(bmg, keep_a)
    ctx_b = induced_subgraph_batch(bmg, keep_b)

    def flat_global(idxs: List[torch.Tensor]) -> tuple[torch.Tensor, torch.Tensor]:
        cat = torch.cat([t + int(starts[g]) for g, t in enumerate(idxs)])
        gid = torch.cat([torch.full((t.numel(),), g, dtype=torch.long)
                         for g, t in enumerate(idxs)])
        return cat, gid

    tg_a, gt_a = flat_global(tgt_a)
    tg_b, gt_b = flat_global(tgt_b)

    return {
        "full_obj": bmg,
        "ctxa_obj": ctx_a,
        "ctxb_obj": ctx_b,
        "tgt_a": tg_a, "gtgt_a": gt_a, "rpe_a": torch.cat(rpe_a),
        "tgt_b": tg_b, "gtgt_b": gt_b, "rpe_b": torch.cat(rpe_b),
        "n_graphs": ng,
        "n_skipped": n_skipped,
    }


def make_loader(path: str, batch_size: int, num_workers: int, seed: int,
                p_recipe_b: float = 0.0, shuffle_block: int = 200_000,
                mode: str = "RIGR", shuffle: bool = True) -> torch.utils.data.DataLoader:
    ds = ShardedTextIterable(path, seed=seed, shuffle_block=shuffle_block,
                             shuffle=shuffle)

    def collate(smis: List[str]) -> Dict[str, object]:
        return collate_fn(smis, p_recipe_b=p_recipe_b, mode=mode)

    kwargs: Dict[str, object] = dict(
        batch_size=batch_size, num_workers=num_workers, collate_fn=collate,
        drop_last=False, persistent_workers=(num_workers > 0),
    )
    if num_workers > 0:
        kwargs["prefetch_factor"] = 4
    return torch.utils.data.DataLoader(ds, **kwargs)
