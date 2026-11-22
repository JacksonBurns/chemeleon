# Copyright (c) 2026 Jackson Burns. MIT license.
"""Two-stage GraphTM: GPU clause representation + CPU count/thermometer head.

Stage 1 = the CUDA GraphTM (``graph_tm_single.GraphTM``) trained with its
normal head (classification votes / rtm threshold banks), then FROZEN. Its
per-graph clause-firing (which clauses match the graph, i.e. fire on at
least one node — the same binary the reference ``transform`` kernel emits)
is the learned representation: ``transform_clauses(graphs)`` -> int8
[n_graphs, n_clauses].

Stage 2 = a conventional readout over the representation, trained on
features built from the firing matrix (the "counts thermometer" idea: TMs
cannot express magnitude, so per-group clause-firing COUNTS are
thermometer-encoded exactly as the pyTsetlinMachine demos binarize
continuous features with ``tools.Binarizer`` — thresholds from the TRAIN
distribution, bit k == (count >= thr_k); ``full-binary`` feeds the firing
matrix itself):

* cls task groups   = clause POSITIVES per class (weights > 0) and
  clause NEGATIVES per class (weights < 0)  -> 2*n_classes count columns;
* rtm reg task groups = per-threshold clause banks (clause l belongs to
  bank ``l // clauses_per_bank``, regression_kernels_rtm.cuh) ->
  n_thresholds count columns.

Heads (all on the same feature row):

* ``tm2``      - classic CPU pyTsetlinMachine: MultiClassTM (cls) /
  RegressionTM (reg), fit on the thermometer/full-binary bits;
* ``ridge``    - sklearn Ridge (reg) / LogisticRegression (cls);
* ``logistic`` - cls ablation (regression uses ``ridge`` under this name).

Thermometer columns come FIRST, full-binary columns LAST: a head that only
consumes the counts (the pilot default ``head_features='counts'``) takes a
contiguous prefix, which keeps CPU-TM clause search over a 10k-dim
hypervector space bounded (275-610 rows/s at that width).

Training is STAGED (fit stage 1 -> freeze -> extract -> train stage 2);
joint training is out of scope. Shuffled-label controls for stage 2 =
``shuffle_stage2=True`` (stage 1 sees the real labels; stage 2 sees a
permutation).

Usage::

    from two_stage import TwoStageGraphTM
    m = TwoStageGraphTM(dict(clauses=2000, depth=4, features="rich,gnode",
                             T=200, s=2.0, epochs=15),
                        encoding="counts-thermometer", head="tm2",
                        task="regression", bits_per_count=32)
    m.fit(train_smiles, y_train)
    m.predict(test_smiles)      # values | class labels
    m.scores(test_smiles)       # continuous scores for AUC
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(_HERE, "reference", "pyTsetlinMachine")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

ENCODINGS = ("counts-thermometer", "full-binary")
HEADS = ("tm2", "ridge", "logistic")

# TM2 budget: CPU classic TMs run ~275-610 rows/s at 10k features, so a
# TM2 fit sees at most TM2_MAX_ROWS train rows (subsampled, documented).
TM2_MAX_ROWS = 4000


def _ref_tm_cls():
    from pyTsetlinMachine.tm import MultiClassTsetlinMachine
    return MultiClassTsetlinMachine


def _ref_tm_reg():
    from pyTsetlinMachine.tm import RegressionTsetlinMachine
    return RegressionTsetlinMachine


# ---------------------------------------------------------------------------
# thermometer encoding (mirrors pyTsetlinMachine.tools.Binarizer:
# thresholds from the train distribution, bit k = (x >= thr_k))
# ---------------------------------------------------------------------------

def binarizer_thresholds(train_values, max_bits: int) -> np.ndarray:
    """Ascending thresholds from the UNIQUE train values, dropping the
    minimum (``x >= min`` is always on) and subsampling to ``max_bits`` —
    byte-for-byte the Binarizer.fit rule from the reference demos."""
    train_values = np.asarray(train_values, dtype=np.float64).ravel()
    uv = np.unique(train_values)
    if uv.size <= 1:
        return np.empty(0)
    uv = uv[1:]
    if uv.size > max_bits:
        step = 1.0 * uv.size / max_bits
        pos = 0.0
        out = []
        while int(pos) < uv.size and len(out) < max_bits:
            out.append(uv[int(pos)])
            pos += step
        uv = np.array(out)
    return uv


def thermometer_encode(counts, thresholds: list[np.ndarray]) -> np.ndarray:
    """Columnwise thermometer: count c -> bits (c >= thr_k) per column,
    concatenated (c ones + zeros up to the cap)."""
    counts = np.asarray(counts)
    blocks = []
    for j, thr in enumerate(thresholds):
        if len(thr) == 0:
            continue
        blocks.append((counts[:, j][:, None] >= thr[None, :]).astype(np.uint8))
    if not blocks:
        return np.zeros((counts.shape[0], 0), dtype=np.uint8)
    return np.concatenate(blocks, axis=1)


class ThermometerEncoder:
    """Fits per-column ascending thresholds on TRAIN counts; transforms any
    rows. Bits per column <= ``bits_per_count`` (task default cap 64)."""

    def __init__(self, bits_per_count: int = 64):
        self.bits_per_count = int(bits_per_count)
        self.thresholds_: list[np.ndarray] = []

    def fit(self, counts):
        counts = np.asarray(counts)
        self.thresholds_ = [
            binarizer_thresholds(counts[:, j], self.bits_per_count)
            for j in range(counts.shape[1])
        ]
        return self

    def transform(self, counts):
        return thermometer_encode(counts, self.thresholds_)

    @property
    def n_features(self) -> int:
        return sum(len(t) for t in self.thresholds_)


# ---------------------------------------------------------------------------
# feature building from stage-1 clause firing
# ---------------------------------------------------------------------------

def count_groups_from_firing(firing, weights, task: str, reg_mode: str,
                             n_outputs: int, cpb=None):
    """Per-group clause-firing COUNTS: (n_graphs, n_groups) + group names.

    cls: positives (weights > 0) and negatives (weights < 0) per class.
    rtm: clause bank per threshold (bank = clause // cpb, tail clamped).
    mean/median/bins: total firing per output (positives only).
    """
    firing = np.asarray(firing, dtype=np.int8)
    groups: list[str] = []
    parts: list[np.ndarray] = []
    if task == "classification":
        w = np.asarray(weights).reshape(n_outputs, firing.shape[1])
        for c in range(n_outputs):
            groups.append(f"pos_c{c}")
            parts.append(firing[:, w[c] > 0].sum(axis=1))
            groups.append(f"neg_c{c}")
            parts.append(firing[:, w[c] < 0].sum(axis=1))
    elif reg_mode == "rtm":
        C = firing.shape[1]
        cpb = int(cpb if cpb is not None else max(1, C // n_outputs))
        banks = np.minimum(np.arange(C) // cpb, n_outputs - 1)
        for j in range(n_outputs):
            sel = banks == j
            groups.append(f"bank_{j}")
            parts.append(firing[:, sel].sum(axis=1))
    else:
        w = np.asarray(weights).reshape(n_outputs, firing.shape[1])
        for j in range(n_outputs):
            groups.append(f"out_{j}")
            parts.append(firing[:, w[j] > 0].sum(axis=1))
    counts = np.stack(parts, axis=1).astype(np.int32)
    return counts, groups


def build_features(firing_train, firing_test, weights, task: str,
                   reg_mode: str, n_outputs: int, encoding: str, cpb=None,
                   bits_per_count: int = 64):
    """(X_train, X_test) uint8 bit matrices per encoding.

    counts-thermometer: thermometer(counts) bits FIRST (contiguous
    prefix), full-binary firing columns LAST. full-binary: firing only.
    """
    firing_train = np.asarray(firing_train, dtype=np.int8)
    firing_test = np.asarray(firing_test, dtype=np.int8)
    if encoding == "full-binary":
        return firing_train.astype(np.uint8), firing_test.astype(np.uint8)
    if encoding != "counts-thermometer":
        raise ValueError(f"bad encoding {encoding!r}")
    counts_tr, _ = count_groups_from_firing(
        firing_train, weights, task, reg_mode, n_outputs, cpb=cpb)
    counts_te, _ = count_groups_from_firing(
        firing_test, weights, task, reg_mode, n_outputs, cpb=cpb)
    enc = ThermometerEncoder(bits_per_count=bits_per_count).fit(counts_tr)
    therm_tr = enc.transform(counts_tr)
    therm_te = enc.transform(counts_te)
    X_tr = np.concatenate([therm_tr, firing_train], axis=1)
    X_te = np.concatenate([therm_te, firing_test], axis=1)
    return X_tr.astype(np.uint8), X_te.astype(np.uint8)


# ---------------------------------------------------------------------------
# stage-2 heads
# ---------------------------------------------------------------------------

class RidgeHead:
    """Regression: sklearn Ridge. Classification: LogisticRegression.

    ``scores`` = raw ridge prediction (reg) / P(class 1) (binary cls) /
    predict_proba (multiclass) for ranking metrics; ``predict`` = argmax."""

    def __init__(self, task, alpha=1.0, C=1.0, seed=42):
        self.task = task
        self.alpha = alpha
        self.C = C

    def fit(self, X, y):
        from sklearn.linear_model import Ridge, LogisticRegression
        X = np.asarray(X, dtype=np.float64)
        if self.task == "regression":
            self.model_ = Ridge(alpha=self.alpha)
            self.model_.fit(X, np.asarray(y, dtype=float))
        else:
            self.model_ = LogisticRegression(
                C=self.C, max_iter=3000, solver="liblinear")
            self.model_.fit(X, np.asarray(y).astype(int))
        return self

    def scores(self, X):
        X = np.asarray(X, dtype=np.float64)
        if self.task == "regression":
            return self.model_.predict(X)
        p = self.model_.predict_proba(X)
        return p[:, 1] if p.shape[1] == 2 else p

    def predict(self, X):
        X = np.asarray(X, dtype=np.float64)
        return self.model_.predict(X)


class TM2Head:
    """Classic CPU pyTsetlinMachine on the bit features (TM as stage 2).

    Rows subsample to ``max_rows`` (see TM2_MAX_ROWS). ``scores`` for cls
    = clause-firing count difference (class1 - class0) from
    ``MultiClassTsetlinMachine.transform`` — a smooth AUC score, unlike
    the argmax ``predict``."""

    def __init__(self, task, n_clauses=2000, T=600, s=2.0, epochs=60,
                 weighted_clauses=True, max_included_literals=None,
                 max_rows=TM2_MAX_ROWS, seed=42):
        self.task = task
        self.n_clauses = int(n_clauses)
        self.T = int(T)
        self.s = float(s)
        self.epochs = int(epochs)
        self.weighted_clauses = bool(weighted_clauses)
        self.max_included_literals = max_included_literals
        self.max_rows = int(max_rows)
        self.seed = int(seed)

    def _subsample(self, X, y):
        if self.max_rows and X.shape[0] > self.max_rows:
            rng = np.random.RandomState(self.seed)
            idx = np.sort(rng.choice(X.shape[0], self.max_rows, replace=False))
            return X[idx], np.asarray(y)[idx]
        return X, np.asarray(y)

    def fit(self, X, y):
        np.random.seed(self.seed)  # the C lib seeds the global RNG
        X, y = self._subsample(np.asarray(X), np.asarray(y))
        Xu = np.ascontiguousarray(X.astype(np.uint32))
        mil = self.max_included_literals
        if self.task == "regression":
            self.tm_ = _ref_tm_reg()(self.n_clauses, self.T, self.s,
                                     weighted_clauses=self.weighted_clauses,
                                     max_included_literals=mil)
            self.tm_.fit(Xu, y.astype(float), epochs=self.epochs)
        else:
            self.tm_ = _ref_tm_cls()(self.n_clauses, self.T, self.s,
                                     weighted_clauses=self.weighted_clauses,
                                     max_included_literals=mil)
            self.tm_.fit(Xu, y.astype(int), epochs=self.epochs)
        return self

    def scores(self, X):
        Xu = np.ascontiguousarray(np.asarray(X).astype(np.uint32))
        if self.task == "regression":
            return self.tm_.predict(Xu)
        tr = self.tm_.transform(Xu, inverted=False)
        nc, ncls = self.tm_.number_of_clauses, self.tm_.number_of_classes
        firing = tr.reshape(Xu.shape[0], ncls, nc)
        # signed clause weights per class (get_state: (weights, ta) list);
        # the TM vote of class i = sum of weights over FIRING clauses.
        state = self.tm_.get_state()
        votes = np.zeros((Xu.shape[0], ncls))
        for i in range(ncls):
            w = state[i][0].astype(np.int32)
            votes[:, i] = (firing[:, i, :] * w[None, :]).sum(axis=1)
        return votes[:, 1] - votes[:, 0]

    def predict(self, X):
        return self.tm_.predict(
            np.ascontiguousarray(np.asarray(X).astype(np.uint32)))


def make_head(head: str, task: str, **kw):
    if head == "tm2":
        return TM2Head(task, **kw)
    if head in ("ridge", "logistic"):
        return RidgeHead(task, **kw)
    raise ValueError(f"bad head {head!r}")


def _stage1_defaults(task: str) -> dict:
    """hpopt_best_large family defaults (2000 clauses), cls/reg resp."""
    if task == "classification":
        return dict(features="rich,xtra1,bondx", clauses=2000, depth=2,
                    T=200, s=2.0, s_norm=1.0, max_included_literals=8,
                    hypervector_size=256, epochs=15)
    return dict(features="rich,xtra1", clauses=2000, depth=3, T=200, s=1.0,
                s_norm=1.0, max_included_literals=8, hypervector_size=256,
                epochs=25, n_thresholds=16, reg_mode="rtm")


# ---------------------------------------------------------------------------
# the model
# ---------------------------------------------------------------------------

class TwoStageGraphTM:
    """Stage-1 CUDA GraphTM representation + stage-2 count/thermometer head.

    Args:
        stage1_params: GraphTM kwargs (``clauses`` -> n_clauses; depth,
            features, T, s, epochs, reg_mode, n_thresholds,
            hypervector_size, max_included_literals, ...).
        encoding: 'counts-thermometer' | 'full-binary'.
        head: 'tm2' | 'ridge' | 'logistic'.
        task: 'classification' | 'regression'.
        bits_per_count: thermometer cap per count column (default 64).
        head_features: 'counts' (thermometer prefix only — the two-stage
            thesis) | 'all' (thermometer + full-binary row).
        tm2_kwargs / ridge_kwargs: head parameters (n_clauses, T, s,
            epochs, alpha, C, max_rows, ...).
        shuffle_stage2: shuffled-label control — stage 2 sees a permutation
            of y (stage 1 untouched).
    """

    def __init__(self, stage1_params: dict | None = None,
                 encoding: str = "counts-thermometer",
                 head: str = "tm2", task: str = "classification",
                 seed: int = 42, bits_per_count: int = 64,
                 head_features: str = "counts",
                 tm2_kwargs: dict | None = None,
                 ridge_kwargs: dict | None = None,
                 shuffle_stage2: bool = False, verbose: bool = False):
        if encoding not in ENCODINGS:
            raise ValueError(f"bad encoding {encoding!r}")
        if head not in HEADS:
            raise ValueError(f"bad head {head!r}")
        if task not in ("classification", "regression"):
            raise ValueError(f"bad task {task!r}")
        if head_features not in ("counts", "all"):
            raise ValueError(f"bad head_features {head_features!r}")
        if head_features == "counts" and encoding == "full-binary":
            raise ValueError("head_features='counts' needs thermometer "
                             "counts; use encoding='counts-thermometer'")
        self.encoding = encoding
        self.head_name = head
        self.task = task
        self.seed = int(seed)
        self.bits_per_count = int(bits_per_count)
        self.head_features = head_features
        self.shuffle_stage2 = bool(shuffle_stage2)
        self.verbose = bool(verbose)
        defaults = _stage1_defaults(task)
        p = dict(defaults)
        p.update(stage1_params or {})
        self.stage1_params = p
        clauses = int(p.pop("clauses"))
        from graph_tm_single import GraphTM
        self.stage1 = GraphTM(n_clauses=clauses, task=task, seed=seed,
                              verbose=verbose, **p)
        hk = (dict(tm2_kwargs or {}) if head == "tm2"
              else dict(ridge_kwargs or {}))
        self.head = make_head(head, task, seed=seed, **hk)
        # fitted state
        self.weights_ = None
        self.train_graphs_ = None
        self.firing_train_ = None
        self.therm_width_ = 0
        self.timings: dict = {}

    # -- internals ----------------------------------------------------------

    def _log(self, msg):
        if self.verbose:
            print(f"[two_stage] {msg}", flush=True)

    def _extract(self, graphs) -> np.ndarray:
        return self.stage1.transform_clauses(graphs)

    def _fit_encoder(self, firing_train):
        cpb = (self.stage1._rtm_cpb
               if self.stage1.reg_mode == "rtm" else None)
        counts, _ = count_groups_from_firing(
            firing_train, self.weights_, self.task, self.stage1.reg_mode,
            self.stage1.number_of_outputs, cpb=cpb)
        enc = ThermometerEncoder(self.bits_per_count).fit(counts)
        self._cpb = cpb
        return enc

    def _features(self, enc, firing_train, firing_test):
        X_tr, X_te = build_features(
            firing_train, firing_test, self.weights_, self.task,
            self.stage1.reg_mode, self.stage1.number_of_outputs,
            self.encoding, cpb=self._cpb, bits_per_count=self.bits_per_count)
        fw = np.asarray(firing_train).shape[1]
        if (self.head_features == "counts"
                and self.encoding == "counts-thermometer"):
            self.therm_width_ = X_tr.shape[1] - fw
            return X_tr[:, :self.therm_width_], X_te[:, :self.therm_width_]
        self.therm_width_ = X_tr.shape[1]
        return X_tr, X_te

    def _fit_head(self, X_tr, y):
        y = np.asarray(y)
        y2 = (np.random.RandomState(self.seed).permutation(y)
              if self.shuffle_stage2 else y)
        t0 = time.time()
        self.head.fit(X_tr, y2)
        self.timings["stage2_s"] = time.time() - t0
        self._log(f"stage2 ({self.head_name},{self.encoding},"
                  f"{self.head_features}) fitted on {X_tr.shape} in "
                  f"{self.timings['stage2_s']:.1f}s shuffle={self.shuffle_stage2}")
        return self

    # -- public API ---------------------------------------------------------

    def fit(self, graphs, y, vocab=None):
        """Staged fit: stage 1 full fit -> freeze -> extract train firing ->
        fit stage 2 head on the encoded features. ``vocab`` is passed to
        stage 1 (evaluate.py driver compatibility)."""
        t0 = time.time()
        if vocab is not None:
            self.stage1.fit(graphs, y, vocab=vocab)
        else:
            self.stage1.fit(graphs, y)
        self.weights_ = self.stage1.get_weights()
        self.train_graphs_ = self.stage1._train_graphs
        self.timings["stage1_s"] = time.time() - t0
        self._log(f"stage1 fitted in {self.timings['stage1_s']:.1f}s")
        t1 = time.time()
        self.firing_train_ = self._extract(graphs)
        self.timings["extract_s"] = time.time() - t1
        enc = self._fit_encoder(self.firing_train_)
        X_tr, _ = self._features(enc, self.firing_train_,
                                 self.firing_train_[:1])
        self.therm_width_ = X_tr.shape[1]
        self._encoder_ = enc
        return self._fit_head(X_tr, y)

    def fit_precomputed(self, firing_train, y):
        """Fit ONLY stage 2 from a precomputed train-firing matrix (the
        stage-1 model must already be fitted; grid search reuses one stage-1
        fit across heads/encodings)."""
        assert self.weights_ is not None, "stage1 must be fitted first"
        self.firing_train_ = np.asarray(firing_train, dtype=np.int8)
        enc = self._fit_encoder(self.firing_train_)
        X_tr, _ = self._features(enc, self.firing_train_,
                                 self.firing_train_[:1])
        self.therm_width_ = X_tr.shape[1]
        self._encoder_ = enc
        return self._fit_head(X_tr, y)

    def transform(self, graphs) -> np.ndarray:
        """Stage-2 feature matrix for new graphs (train-fitted encoder)."""
        firing = self._extract(graphs)
        X_tr, X_te = self._features(self._encoder_, self.firing_train_, firing)
        assert X_tr.shape[1] == self.therm_width_
        return X_te

    def predict(self, graphs):
        """cls: class labels (argmax); reg: continuous values."""
        return self.head.predict(self.transform(graphs))

    def scores(self, graphs):
        """Continuous stage-2 scores for ranking metrics (AUC / value)."""
        return self.head.scores(self.transform(graphs))

    # -- evaluate.py driver aliases ----------------------------------------

    def score(self, graphs):
        """Driver-compatible score matrix: cls -> (n, 2) [neg, pos] columns
        (as_binary_probs takes scores[:,1] - scores[:,0]); reg -> (n, 1)
        stage-2 predicted values."""
        s = np.asarray(self.scores(graphs), dtype=float)
        if self.task == "regression":
            return s.reshape(-1, 1)
        return np.column_stack([np.zeros_like(s), s])

    def predict_value(self, graphs):
        """Regression: stage-2 predicted values (driver alias)."""
        return self.scores(graphs)
