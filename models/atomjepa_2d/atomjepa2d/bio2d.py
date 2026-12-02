# Copyright (c) 2026 Jackson Burns. MIT license.
"""PCBA-bio2d labeled data pipeline for stage-2 (Chemprop-JEPA-BIO).

Streams ``/media/jackson/pciedisk/pcba/bio2d/{train,val}.smiles`` line-aligned
with the ``labels_{train,val}.npy`` memmaps (``[N_mols, 1089]`` float32,
1.0/0.0/NaN; assay order = ``assay_ids.json``). A DataLoader worker:

  1. reads its byte-range shard of the SMILES file, tracking the GLOBAL line
     index (so index i <-> smiles line i <-> labels[i] by construction),
  2. yields ``(idx, smiles)`` pairs, block-shuffled with the same reservoir
     scheme as ``data.ShardedTextIterable``,
  3. the collate featurizes the batch (RIGR, chemprop), builds the JEPA views
     (recipe A/B via ``data.collate_fn`` machinery) and slices the label rows
     for the SURVIVING molecules (featurizer crashes drop the smile and its
     label row together — index alignment is asserted in tests).

No torch_geometric / torch_scatter. Labels ride as a plain ``y [G, K]`` tensor
key; NaN = unmeasured (masked focal loss zeroes them).
"""
from __future__ import annotations

import random
from pathlib import Path
from typing import Dict, Iterator, List, Sequence, Tuple

import numpy as np
import torch
from torch.utils.data import DataLoader, IterableDataset

from chemprop.featurizers import BatchCuikMolGraph

from atomjepa2d.data import (get_featurizer, line_ranges, ego_partition,
                             patch_partition, rpe_features, induced_subgraph_batch)

K_PCBA = 1089


def move_batch(batch: dict, device) -> dict:
    """Move a collate dict (BatchCuikMolGraph objects + tensors) to device.
    Same contract as train.py's move_batch, shared here for the bio2d loop."""
    out = {}
    for k, v in batch.items():
        if isinstance(v, BatchCuikMolGraph):
            v = BatchCuikMolGraph(V=v.V.to(device), E=v.E.to(device),
                                  edge_index=v.edge_index.to(device),
                                  rev_edge_index=v.rev_edge_index.to(device),
                                  batch=v.batch.to(device))
        elif torch.is_tensor(v):
            v = v.to(device, non_blocking=True)
        out[k] = v
    return out


def load_labels(path: str | Path) -> np.ndarray:
    """float32 memmap [N, K] (1.0/0.0/NaN) — rows aligned with the smiles file."""
    lab = np.load(str(path), mmap_mode="r")
    if lab.dtype != np.float32:
        raise ValueError(f"labels must be float32, got {lab.dtype} ({path})")
    if lab.ndim != 2:
        raise ValueError(f"labels must be 2-D [N, K], got {lab.shape} ({path})")
    return lab


def count_lines(path: str | Path) -> int:
    """Total lines in a text file (binary count of b'\\n'; ~0.3 s for 64 MB)."""
    n = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 22)
            if not chunk:
                break
            n += chunk.count(b"\n")
    return n


# --------------------------------------------------------------------------- #
def featurize_batch_idx(smiles: Sequence[str], idxs: Sequence[int],
                        mode: str = "RIGR") -> tuple[BatchCuikMolGraph, List[str], List[int], int]:
    """RIGR batch featurization that tracks index alignment on crashes.

    Fast path: whole-batch call (all survive). On failure: probe molecule by
    molecule and keep survivors, so returned (smiles, idxs) stay aligned and
    the caller can slice label rows to match. Raises only if the WHOLE batch
    fails to featurize.
    """
    feat = get_featurizer(mode)
    try:
        bmg = feat(list(smiles))
        return bmg, list(smiles), list(idxs), 0
    except Exception:
        pass
    good_smiles: List[str] = []
    good_idx: List[int] = []
    for smi, i in zip(smiles, idxs):
        try:
            feat([smi])
            good_smiles.append(smi)
            good_idx.append(int(i))
        except Exception:
            pass
    if not good_smiles:
        raise RuntimeError(f"whole collate batch failed to featurize ({len(smiles)} mols)")
    return feat(good_smiles), good_smiles, good_idx, len(smiles) - len(good_smiles)


def views_for_batch(bmg: BatchCuikMolGraph, p_recipe_b: float = 0.0
                    ) -> Dict[str, object]:
    """BatchCuikMolGraph -> JEPA view tensors/objects (same construction as
    ``data.collate_fn``; split out so the labeled collate can share it)."""
    counts = torch.bincount(bmg.batch)
    starts = torch.cat([torch.zeros(1, dtype=torch.long), counts.cumsum(0)[:-1]])
    ng = int(counts.numel())

    keep_a: List[torch.Tensor] = []
    keep_b: List[torch.Tensor] = []
    tgt_a: List[torch.Tensor] = []
    tgt_b: List[torch.Tensor] = []
    rpe_a: List[torch.Tensor] = []
    rpe_b: List[torch.Tensor] = []

    rng = np.random.default_rng()
    ei = bmg.edge_index
    ecount = torch.bincount(bmg.batch[ei[0]], minlength=ng)
    gstart = torch.cat([torch.zeros(1, dtype=torch.long), ecount.cumsum(0)[:-1]])
    for g in range(ng):
        n_g = int(counts[g])
        lo = int(starts[g])
        es, ee = int(gstart[g]), int(gstart[g] + ecount[g])
        eg = ei[:, es:ee] - lo
        if p_recipe_b > 0 and rng.random() < p_recipe_b:
            idx_a, idx_b, anchor = patch_partition(n_g, eg, rng)
        else:
            idx_a, idx_b, anchor = ego_partition(n_g, eg, rng)
        keep_a.append(idx_a)
        keep_b.append(idx_b)
        tgt_a.append(idx_b)
        tgt_b.append(idx_a)
        rpe_a.append(rpe_features(n_g, eg, idx_a, idx_b, anchor))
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
        "ctxa_obj": ctx_a, "ctxb_obj": ctx_b,
        "tgt_a": tg_a, "gtgt_a": gt_a, "rpe_a": torch.cat(rpe_a),
        "tgt_b": tg_b, "gtgt_b": gt_b, "rpe_b": torch.cat(rpe_b),
        "n_graphs": ng,
    }


def make_bio2d_collate(labels: np.ndarray, p_recipe_b: float = 0.0,
                      mode: str = "RIGR", full_only: bool = False):
    """collate_fn factory: list[(global_idx, smiles)] -> training dict + y rows.

    ``full_only=True`` (validation): skip the JEPA views, emit only
    ``full_obj``/``y``/``n_graphs``.
    """
    def collate(pairs: List[Tuple[int, str]]) -> Dict[str, object]:
        idxs = [int(i) for i, _ in pairs]
        smiles = [s for _, s in pairs]
        bmg, good_smiles, good_idx, n_skipped = featurize_batch_idx(smiles, idxs, mode)
        y = torch.from_numpy(np.asarray(labels[good_idx]))   # [G', K] copy
        assert y.shape[0] == int(bmg.batch.max().item()) + 1, (
            f"label/row alignment broken: {y.shape[0]} label rows vs "
            f"{int(bmg.batch.max()) + 1} graph rows")
        out: Dict[str, object] = {"full_obj": bmg, "y": y,
                                  "n_skipped": n_skipped,
                                  # consumers (evaluate_supervised_2d) read
                                  # n_graphs in full_only mode too; the views
                                  # path overwrites with the same value
                                  "n_graphs": int(bmg.batch.max().item()) + 1}
        if not full_only:
            out.update(views_for_batch(bmg, p_recipe_b=p_recipe_b))
        return out
    return collate


class ShardedLabeledTextIterable(IterableDataset):
    """(global_line_index, smiles) stream; same sharding / block-shuffle as
    ``data.ShardedTextIterable`` plus exact line-index bookkeeping.

    Each worker counts the newlines BEFORE its byte-range start once per iter
    (O(file size) read, ~0.3 s for 64 MB) so yielded indices are global file
    line numbers = label memmap row ids (the corpus builder guarantees
    1 label row per smiles line; asserted by tests).

    ONE pass per ``iter()`` (finite): ``train2.train`` re-creates the
    iterator on StopIteration, so epoch cycling is the train loop's job.
    (``data.ShardedTextIterable`` streams infinitely instead — the stage-1
    loop never relies on StopIteration; the labeled loader must, and tests
    iterate it to exhaustion.)
    """

    def __init__(self, path: str | Path, seed: int = 0,
                 shuffle_block: int = 200_000, shuffle: bool = True,
                 limit: int = 0):
        self.path = str(path)
        self.seed = int(seed)
        self.shuffle_block = int(shuffle_block)
        self.shuffle = bool(shuffle)
        self.limit = int(limit)          # cap the global index range (smoke)

    def __iter__(self) -> Iterator[Tuple[int, str]]:
        info = torch.utils.data.get_worker_info()
        nw = info.num_workers if info is not None else 1
        wid = info.id if info is not None else 0
        start, end = line_ranges(self.path, nw)[wid]
        # global line index of the first line in this worker's range
        if start == 0:
            base = 0
        else:
            with open(self.path, "rb") as f:
                base = 0
                pos = 0
                while pos < start:
                    step = min(1 << 22, start - pos)
                    chunk = f.read(step)
                    if not chunk:
                        break
                    base += chunk.count(b"\n")
                    pos += len(chunk)
        rng = random.Random(self.seed + 7919 * wid)
        with open(self.path, "rb") as f:
            f.seek(start)
            pos = start
            block: List[Tuple[int, str]] = []
            i = base
            while pos < end:
                chunk = f.readline()
                if not chunk:
                    break
                pos = f.tell()
                smi = chunk.decode("utf-8", "replace").strip()
                if not smi:
                    i += 1
                    continue
                if self.limit and i >= self.limit:
                    break
                if self.shuffle:
                    block.append((i, smi))
                    if len(block) >= self.shuffle_block:
                        rng.shuffle(block)
                        yield from block
                        block = []
                else:
                    yield (i, smi)
                i += 1
            if self.shuffle and block:
                rng.shuffle(block)
                yield from block


def make_bio2d_loader(smiles_path: str, labels_path: str, batch_size: int,
                      num_workers: int, seed: int, p_recipe_b: float = 0.0,
                      shuffle_block: int = 200_000, mode: str = "RIGR",
                      shuffle: bool = True, limit: int = 0,
                      full_only: bool = False, drop_last: bool = True
                      ) -> DataLoader:
    labels = load_labels(labels_path)
    n_lines = count_lines(smiles_path)
    if labels.shape[0] < n_lines:
        raise ValueError(f"label rows {labels.shape[0]} < smiles lines {n_lines} "
                         f"({smiles_path}): rows without labels")
    # smiles file SHORTER than the labels is legal: a head subset (mini run:
    # 100k lines of train.smiles + full labels) — line i stays label row i.
    if limit and limit > 0:
        n_lines = min(n_lines, limit)
    ds = ShardedLabeledTextIterable(smiles_path, seed=seed,
                                    shuffle_block=shuffle_block,
                                    shuffle=shuffle, limit=limit)
    collate = make_bio2d_collate(labels, p_recipe_b=p_recipe_b, mode=mode,
                                 full_only=full_only)
    kwargs: Dict[str, object] = dict(
        batch_size=batch_size, num_workers=num_workers, collate_fn=collate,
        drop_last=drop_last, persistent_workers=(num_workers > 0),
    )
    if num_workers > 0:
        kwargs["prefetch_factor"] = 4
    return DataLoader(ds, **kwargs)
