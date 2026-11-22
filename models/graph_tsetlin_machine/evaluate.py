# Copyright (c) 2026 Jackson Burns. MIT license.
"""Graph Tsetlin Machine (GraphTM) benchmark driver.

Style-matched to models/rf_fingerprint/evaluate.py: BENCHMARK_SET env var
(polaris | moleculeace), positional OUTPUT_DIR, seeds loop, markdown results.

Molecules are encoded as hypervectorized directed labeled multigraphs via
``molecule_graph.py`` (atoms = nodes with one-hot Z/degree/H symbols, bonds =
typed directed edges) and trained on CUDA (arXiv:2507.14874). Requires the
``graph-tm`` conda env (pycuda + nvcc; see reference/SETUP_REPORT.md).

Two implementations, selected with ``--impl``:

* ``single``   - ``graph_tm_single.py``: self-contained CUDA GraphTM
  (embedded kernels, no GraphTsetlinMachine package dependency for the TM
  core) WITH a regression head (RegressionTsetlinMachine-style vote-sum,
  mean mapping adapted from pyTsetlinMachine). Supports both task types.
* ``reference`` - the installed cair/GraphTsetlinMachine
  ``MultiClassGraphTsetlinMachine``; classification only (its upstream has
  no regression class), regression benchmarks are skipped.

Hyperparameters: paper-scale settings are huge (10k-80k clauses); we start at
a molecule-sized default (500 clauses, depth 2) and expose all of them as CLI
flags for sweeps. Clause scale: the intermittent illegal-memory-access of
SETUP_REPORT.md 4.7 (capped runs at <=1000 clauses) is FIXED - stress gates
pass at 10,000 clauses x 3,360 graphs with compute-sanitizer clean
(models/graph_tsetlin_machine/CAPACITY_REPORT.md).
"""

import argparse
import datetime
import json
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import polaris as po
from polaris.utils.types import TargetType

from molecule_graph import build_symbol_vocab, molecules_to_graphs
import result_ledger

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

BENCHMARK_SET = os.getenv("BENCHMARK_SET", "polaris")
print(f"Running benchmark set {BENCHMARK_SET}", flush=True)

POLARIS_BENCHMARKS = (
    "polaris/pkis2-ret-wt-cls-v2",
    "polaris/pkis2-ret-wt-reg-v2",
    "polaris/pkis2-kit-wt-cls-v2",
    "polaris/pkis2-kit-wt-reg-v2",
    "polaris/pkis2-egfr-wt-reg-v2",
    "polaris/adme-fang-solu-1",
    "polaris/adme-fang-rppb-1",
    "polaris/adme-fang-hppb-1",
    "polaris/adme-fang-perm-1",
    "polaris/adme-fang-rclint-1",
    "polaris/adme-fang-hclint-1",
    "tdcommons/lipophilicity-astrazeneca",
    "tdcommons/ppbr-az",
    "tdcommons/clearance-hepatocyte-az",
    "tdcommons/cyp2d6-substrate-carbonmangels",
    "tdcommons/half-life-obach",
    "tdcommons/cyp2c9-substrate-carbonmangels",
    "tdcommons/clearance-microsome-az",
    "tdcommons/dili",
    "tdcommons/bioavailability-ma",
    "tdcommons/vdss-lombardo",
    "tdcommons/cyp3a4-substrate-carbonmangels",
    "tdcommons/pgp-broccatelli",
    "tdcommons/caco2-wang",
    "tdcommons/herg",
    "tdcommons/bbb-martins",
    "tdcommons/ames",
    "tdcommons/ld50-zhu",
)
MOLECULEACE_BENCHMARKS = (
    "CHEMBL1862_Ki",
    "CHEMBL1871_Ki",
    "CHEMBL2034_Ki",
    "CHEMBL2047_EC50",
    "CHEMBL204_Ki",
    "CHEMBL2147_Ki",
    "CHEMBL214_Ki",
    "CHEMBL218_EC50",
    "CHEMBL219_Ki",
    "CHEMBL228_Ki",
    "CHEMBL231_Ki",
    "CHEMBL233_Ki",
    "CHEMBL234_Ki",
    "CHEMBL235_EC50",
    "CHEMBL236_Ki",
    "CHEMBL237_EC50",
    "CHEMBL237_Ki",
    "CHEMBL238_Ki",
    "CHEMBL239_EC50",
    "CHEMBL244_Ki",
    "CHEMBL262_Ki",
    "CHEMBL264_Ki",
    "CHEMBL2835_Ki",
    "CHEMBL287_Ki",
    "CHEMBL2971_Ki",
    "CHEMBL3979_EC50",
    "CHEMBL4005_Ki",
    "CHEMBL4203_Ki",
    "CHEMBL4616_EC50",
    "CHEMBL4792_Ki",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "output_dir",
        help="Directory to write train_results.md into.",
    )
    parser.add_argument("--clauses", type=int, default=int(os.getenv("TM_CLAUSES", 500)))
    parser.add_argument("--T", type=int, default=int(os.getenv("TM_T", 1000)))
    parser.add_argument("--s", type=float, default=float(os.getenv("TM_S", 1.0)))
    parser.add_argument("--s-norm", type=float, default=float(os.getenv("TM_S_NORM", 1.0)))
    parser.add_argument("--depth", type=int, default=int(os.getenv("TM_DEPTH", 2)))
    parser.add_argument("--epochs", type=int, default=int(os.getenv("TM_EPOCHS", 25)))
    parser.add_argument("--hypervector-size", type=int, default=128)
    parser.add_argument(
        "--hypervector-bits",
        type=int,
        default=2,
        help="k-of-n bits per symbol hypervector (reference default 2).",
    )
    parser.add_argument(
        "--one-hot",
        action="store_true",
        help="One-hot symbol hypervectors (size = #symbols) instead of random "
        "k-of-n hypervectors. Exact, collision-free; grows TA memory.",
    )
    parser.add_argument("--message-size", type=int, default=256)
    parser.add_argument("--message-bits", type=int, default=2)
    parser.add_argument("--max-included-literals", type=int, default=8)
    parser.add_argument(
        "--impl",
        choices=("single", "reference", "two-stage", "gctm"),
        default=os.getenv("TM_IMPL", "single"),
        help="'single' = self-contained graph_tm_single.py (classification + "
        "regression); 'reference' = installed cair GraphTsetlinMachine "
        "(classification only); 'two-stage' = frozen stage-1 GraphTM clause-"
        "firing representation + count/thermometer stage-2 head "
        "(two_stage.py); 'gctm' = Graph Convolutional Tsetlin Machine "
        "(gctm.py: graph -> 2D adjacency+feature grid -> CPU ConvolutionalTM"
        " + direct/readout head).",
    )
    parser.add_argument("--gctm-head", default=os.getenv("TM_GCTM_HEAD",
                                                         "readout"),
                        choices=("direct", "readout"),
                        help="gctm: head path (direct = ConvTM class-vote "
                        "margin; readout = frozen clause-firing -> "
                        "logistic/ridge, the two-stage pattern).")
    parser.add_argument("--gctm-patch", type=int, default=int(
        os.getenv("TM_GCTM_PATCH", 2)),
        help="gctm: convolution filter (patch) size, square.")
    parser.add_argument("--gctm-max-nodes", type=int, default=int(
        os.getenv("TM_GCTM_W", 64)),
        help="gctm: grid node cap W (columns); graphs wider are pruned "
        "(largest connected component + heaviest atoms, canonical).")
    parser.add_argument("--gnode", action="store_true",
                        help="gctm: append the virtual global hub node "
                        "(fully-connected node) to every grid.")
    parser.add_argument("--head", default=os.getenv("TM_HEAD", "tm2"),
                        choices=("tm2", "ridge", "logistic"),
                        help="two-stage: stage-2 head (tm2 = classic CPU "
                        "pyTsetlinMachine; ridge = sklearn Ridge/logistic).")
    parser.add_argument("--encoding", default=os.getenv("TM_ENCODING", "counts-thermometer"),
                        choices=("counts-thermometer", "full-binary"),
                        help="two-stage: feature encoding of the clause-"
                        "firing counts/vector.")
    parser.add_argument("--head-features", default="counts",
                        choices=("counts", "all"),
                        help="two-stage: thermometer counts only (counts) "
                        "or counts + full binary vector (all).")
    parser.add_argument("--bits-per-count", type=int, default=64,
                        help="two-stage: thermometer bits cap per count column.")
    parser.add_argument("--tm2-clauses", type=int, default=2000)
    parser.add_argument("--tm2-T", type=int, default=600)
    parser.add_argument("--tm2-s", type=float, default=2.0)
    parser.add_argument("--tm2-epochs", type=int, default=50)
    parser.add_argument("--tm2-max-rows", type=int, default=4000)
    parser.add_argument("--shuffle-stage2", action="store_true",
                        help="two-stage control: shuffle the labels seen by "
                        "stage 2 only (stage 1 trains on real labels).")
    parser.add_argument(
        "--seeds",
        type=int,
        nargs="+",
        default=[42, 117, 709, 1701, 9001],
        help="Seeds for the polaris set (random polaris splits benefit from "
        "several seeds).",
    )
    parser.add_argument(
        "--moleculeace-seeds",
        type=int,
        nargs="+",
        default=[42],
        help="Seeds for moleculeace (fixed official split: one seed is enough).",
    )
    parser.add_argument(
        "--benchmarks",
        type=str,
        nargs="+",
        default=None,
        help="Restrict to these benchmark names (pilot runs).",
    )
    parser.add_argument(
        "--reg-mode",
        choices=("rtm", "mean", "median", "bins"),
        default=os.getenv("TM_REG_MODE", "rtm"),
        help="Regression head: 'rtm' = faithful RegressionTsetlinMachine "
        "threshold decomposition (hinge targets (y-tau_j)^+, per-threshold "
        "clause banks, clipped vote-sum readout, quantile calibration); "
        "'mean' = legacy RTM clamped vote-sum (linear inverse scale); "
        "'median' = quantile-of-vote-multiset mapped through the training "
        "label distribution (calibrated); 'bins' = K-quantile-bin "
        "multi-output classification CDF readout.",
    )
    parser.add_argument(
        "--n-thresholds", type=int, default=int(os.getenv("TM_NTHRESH", 16)),
        help="reg_mode='rtm': number of hinge thresholds / clause banks.",
    )
    parser.add_argument(
        "--n-bins", type=int, default=int(os.getenv("TM_NBINS", 10)),
        help="reg_mode='bins': number of quantile bins (multi-output head).",
    )
    parser.add_argument(
        "--shuffle-labels",
        action="store_true",
        help="Permute training labels (seeded) before fitting: shuffled-label "
        "control. A real gain must beat this (user rule).",
    )
    parser.add_argument(
        "--mean-baseline",
        action="store_true",
        help="Fit nothing: predict the constant mean of the TRAIN labels for "
        "every test row (scoring through the polaris benchmark gives the "
        "mean-predictor baseline MAE on the hidden test split; no leakage).",
    )
    parser.add_argument(
        "--features", default=os.getenv("TM_FEATURES", "rich"),
        help="Atom/bond feature preset spec (comma-separated): 'basic' = "
        "Z/DEG/H; 'rich' adds one-hot HYB/AROM/Q/RING; 'xtra1' adds RAD/VAL/"
        "ISO/CHI; 'xtra2' adds EN/PERIOD/GROUP buckets; 'ringsz' adds "
        "ring-size membership; 'bondx' composes bond-conjugation/in-ring/"
        "aromatic/stereo into the edge-type label. Validated by "
        "molecule_graph.resolve_features.",
    )
    parser.add_argument(
        "--ensemble", type=int, default=int(os.getenv("TM_ENSEMBLE", 1)),
        help="Regression: average the (shrunk-calibrated) predictions of this "
        "many independently-seeded GraphTM fits. Seeds: 42, 1042, ... (m-1).",
    )
    parser.add_argument(
        "--quicktest",
        action="store_true",
        help="Only run the first 3 classification benchmarks with seed 42.",
    )
    parser.add_argument(
        "--sweep-tag",
        type=str,
        default=None,
        help="Suffix for the ledger source (evaluate_single:<tag>) so "
        "per-run subprocess sweeps stay attributable to their sweep.",
    )
    return parser.parse_args()


def make_tm(args: argparse.Namespace, task: str, seed: int):
    """Instantiate the selected implementation.

    ``task`` is 'classification' or 'regression' (reference impl ignores it:
    classification only, guarded by the caller).
    """
    if args.impl == "gctm":
        from gctm import GCTM
        kw = dict(task=task, seed=seed, verbose=True,
                  n_clauses=args.clauses, T=args.T, s=args.s,
                  epochs=args.epochs,
                  max_included_literals=args.max_included_literals,
                  head=getattr(args, "gctm_head", "readout"),
                  head_features=getattr(args, "head_features", "all"),
                  patch_dim=(args.gctm_patch, args.gctm_patch),
                  max_nodes=args.gctm_max_nodes,
                  gnode=bool(args.gnode))
        if task == "regression":
            kw["n_thresholds"] = args.n_thresholds
        return GCTM(**kw)
    if args.impl == "two-stage":
        from two_stage import TwoStageGraphTM
        s1 = dict(
            clauses=args.clauses, T=args.T, s=args.s, s_norm=args.s_norm,
            depth=args.depth, epochs=args.epochs,
            hypervector_size=args.hypervector_size,
            hypervector_bits=args.hypervector_bits, one_hot=args.one_hot,
            message_size=args.message_size, message_bits=args.message_bits,
            max_included_literals=args.max_included_literals,
            features=args.features,
        )
        if task == "regression":
            s1.update(reg_mode=args.reg_mode, n_thresholds=args.n_thresholds)
        tm2_kwargs = dict(n_clauses=getattr(args, "tm2_clauses", 2000),
                          T=getattr(args, "tm2_T", 600),
                          s=getattr(args, "tm2_s", 2.0),
                          epochs=getattr(args, "tm2_epochs", 50),
                          max_rows=getattr(args, "tm2_max_rows", 4000))
        return TwoStageGraphTM(
            s1, encoding=getattr(args, "encoding", "counts-thermometer"),
            head=getattr(args, "head", "tm2"), task=task, seed=seed,
            bits_per_count=getattr(args, "bits_per_count", 64),
            head_features=getattr(args, "head_features", "counts"),
            tm2_kwargs=tm2_kwargs,
            shuffle_stage2=getattr(args, "shuffle_stage2", False),
            verbose=True,
        )
    if args.impl == "single":
        from graph_tm_single import GraphTM

        return GraphTM(
            n_clauses=args.clauses,
            T=args.T,
            s=args.s,
            s_norm=args.s_norm,
            depth=args.depth,
            epochs=args.epochs,
            hypervector_size=args.hypervector_size,
            hypervector_bits=args.hypervector_bits,
            one_hot=args.one_hot,
            message_size=args.message_size,
            message_bits=args.message_bits,
            max_included_literals=args.max_included_literals,
            task=task,
            reg_mode=args.reg_mode,
            n_bins=args.n_bins,
            n_thresholds=args.n_thresholds,
            features=args.features,
            seed=seed,
            verbose=True,
        )
    from GraphTsetlinMachine.tm import MultiClassGraphTsetlinMachine

    np.random.seed(seed)  # symbol hypervectors drawn from global numpy RNG
    return MultiClassGraphTsetlinMachine(
        number_of_clauses=args.clauses,
        T=args.T,
        s=args.s,
        max_included_literals=args.max_included_literals,
        depth=args.depth,
        message_size=args.message_size,
        message_bits=args.message_bits,
        one_hot_encoding=args.one_hot,
    )


def _parseable_mask(smiles: np.ndarray) -> np.ndarray:
    from rdkit import Chem

    return np.array([Chem.MolFromSmiles(s) is not None for s in smiles])


_last_tm = [None]  # most recent fitted model (single impl), for median calibration
_last_models = [None]  # regression ensemble: list of fitted GraphTM models


def train_and_score(args, train_smiles, y_train, test_smiles, seed, task="classification"):
    """Build graphs (train vocab shared with test via init_with) and fit.

    Unparseable training rows are dropped (SMILES/graphs/labels filtered
    together). Returns (scores, wall_seconds, test_keep_mask); scores is an
    (n_test_kept, n_outputs) array of clause-vote sums covering exactly
    test_smiles[test_keep_mask] (row alignment preserved).

    task='regression' is only valid with --impl single. For regression with
    --ensemble m > 1, fits m independently-seeded models (seeds seed,
    seed+1000, ...) and stores them in _last_models for prediction averaging.
    """
    keep_tr = _parseable_mask(train_smiles)
    train_smiles = np.asarray(train_smiles)[keep_tr]
    y_train = np.asarray(y_train)[keep_tr]
    keep_te = _parseable_mask(test_smiles)
    test_smiles = np.asarray(test_smiles)[keep_te]

    t0 = time.time()
    if args.impl == "gctm":
        tm = make_tm(args, task, seed)
        tm.fit(train_smiles, y_train)
        sc = tm.score(test_smiles)
        _last_tm[0] = tm
        _last_models[0] = [tm]
        return sc, time.time() - t0, keep_te
    if args.impl in ("single", "two-stage"):
        m = max(1, int(getattr(args, "ensemble", 1))) if task == "regression" \
            and args.impl == "single" else 1
        models = []
        vocab = build_symbol_vocab(train_smiles, features=getattr(args, "features", "basic"))
        scores = None
        for k in range(m):
            tm = make_tm(args, task, seed + 1000 * k)
            tm.fit(train_smiles, y_train, vocab=vocab)
            sc = tm.score(test_smiles)
            models.append(tm)
            if scores is None:
                scores = sc
        _last_tm[0] = models[-1]
        _last_models[0] = models
    else:
        vocab = build_symbol_vocab(train_smiles)
        train_graphs = molecules_to_graphs(
            train_smiles,
            vocab=vocab,
            hypervector_size=args.hypervector_size,
            hypervector_bits=args.hypervector_bits,
            one_hot_encoding=args.one_hot,
        )
        tm = make_tm(args, task, seed)
        # MultiClassGraphTsetlinMachine.fit takes 1-D integer labels
        # (tm.py:944: number_of_outputs = max(Y)+1, one-hot+T encoding inside).
        tm.fit(train_graphs, y_train.astype(np.int32), epochs=args.epochs, incremental=False)
        test_graphs = molecules_to_graphs(test_smiles, init_with=train_graphs)
        scores = tm.score(test_graphs)
    return scores, time.time() - t0, keep_te


def as_binary_probs(scores: np.ndarray) -> np.ndarray:
    """GraphTM per-class vote sums -> a probability for the positive class.

    Coalesced-TM votes are unbounded integer sums over clauses; a logistic
    squash on the (class1 - class0) margin gives AP-compatible scores.
    """
    margin = scores[:, 1] - scores[:, 0]
    return 1.0 / (1.0 + np.exp(-margin / 8.0))


def params_dict(args) -> dict:
    return {
        "clauses": args.clauses,
        "T": args.T,
        "s": args.s,
        "s_norm": args.s_norm,
        "depth": args.depth,
        "epochs": args.epochs,
        "hypervector_size": args.hypervector_size,
        "hypervector_bits": args.hypervector_bits,
        "one_hot": args.one_hot,
        "message_size": args.message_size,
        "message_bits": args.message_bits,
        "max_included_literals": args.max_included_literals,
        "reg_mode": args.reg_mode,
        "n_bins": args.n_bins,
        "n_thresholds": args.n_thresholds,
        "features": args.features,
        "ensemble": args.ensemble,
        "impl_head": getattr(args, "head", None),
        "encoding": getattr(args, "encoding", None),
        "head_features": getattr(args, "head_features", None),
        "bits_per_count": getattr(args, "bits_per_count", None),
        "shuffle_stage2": getattr(args, "shuffle_stage2", False),
    }


def _run_mode(args) -> str:
    """Filename/ledger mode label: eval | shuffled (stage-1 labels) |
    shuffled_stage2 (two-stage control: stage 2 labels only) |
    mean_baseline."""
    if getattr(args, "shuffle_stage2", False):
        return "shuffled_stage2"
    if args.shuffle_labels:
        return "shuffled"
    if args.mean_baseline:
        return "mean_baseline"
    return "eval"


def write_per_seed_json(output_dir: Path, args, benchmark_name: str, seed: int,
                        task: str, metrics: dict) -> None:
    """In single-(benchmark,seed) subprocess mode, dump the full metric dict
    to <output_dir>/per_seed/<benchmark>__seed<seed>.json so the sweep dir
    carries per-seed JSONs, not just the main-metric aggregate."""
    if not (args.benchmarks and len(args.benchmarks) == 1):
        return
    ps = output_dir / "per_seed"
    ps.mkdir(parents=True, exist_ok=True)
    slug = benchmark_name.replace("/", "_")
    mode = _run_mode(args)
    suffix = "" if mode == "eval" else f"__{mode}"
    row = {"benchmark": benchmark_name, "seed": seed, "task": task,
           "mode": mode, "sweep_tag": args.sweep_tag,
           "benchmark_set": BENCHMARK_SET, "params": params_dict(args),
           "metrics": metrics}
    with open(ps / f"{slug}__seed{seed}{suffix}.json", "w") as f:
        json.dump(row, f, indent=2)


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    single_cell = bool(args.benchmarks) and len(args.benchmarks) == 1
    # control/baseline single-cell sweeps write to their own md + json files
    # so they never clobber the main eval results of the same directory.
    mode = _run_mode(args)
    md_name = ("train_results.md" if mode == "eval"
               else f"train_results_{mode}.md")
    _md: dict = {"f": None}
    md_mode = "a" if single_cell else "w"
    _md["f"] = open(output_dir / md_name, md_mode)

    def wline(*a):
        print(*a, file=_md["f"], flush=True)
        print(*a, flush=True)


    wline(
        f"""# Graph Tsetlin Machine Results ({args.impl} impl)
timestamp: {datetime.datetime.now()}
impl={args.impl} clauses={args.clauses} T={args.T} s={args.s} s_norm={args.s_norm} depth={args.depth}
epochs={args.epochs} hypervector_size={args.hypervector_size}
hypervector_bits={args.hypervector_bits} one_hot={args.one_hot}
message_size={args.message_size} message_bits={args.message_bits}
max_included_literals={args.max_included_literals}
"""
    )
    performance_dict = {}
    benchmarks = list(POLARIS_BENCHMARKS if BENCHMARK_SET == "polaris" else MOLECULEACE_BENCHMARKS)
    if args.benchmarks:
        benchmarks = [b for b in benchmarks if b in args.benchmarks] + [
            b for b in args.benchmarks if b not in benchmarks
        ]
    seeds = args.seeds if BENCHMARK_SET == "polaris" else args.moleculeace_seeds
    if args.quicktest:
        benchmarks = [b for b in benchmarks][:3]
        seeds = [42]

    for random_seed in seeds:
        wline(f"## Random Seed {random_seed}\n")
        for benchmark_name in benchmarks:
            if BENCHMARK_SET == "polaris":
                benchmark = po.load_benchmark(benchmark_name)
                smiles_col = list(benchmark.input_cols)[0]
                target_cols = list(benchmark.target_cols)
                train, test = benchmark.get_train_test_split()
                train_df, test_df = train.as_dataframe(), test.as_dataframe()
                task_type = benchmark.target_types[target_cols[0]]
                targets = train_df[target_cols[0]]
                train_smiles = train_df[smiles_col].to_numpy()
                test_smiles = test_df[smiles_col].to_numpy()
                # polaris hides the test labels; scoring goes through
                # benchmark.evaluate() below (y_test = None -> manual metrics skip)
                y_test = (test_df[target_cols[0]].to_numpy()
                          if target_cols[0] in test_df.columns else None)
            else:
                df = pd.read_csv(
                    f"https://raw.githubusercontent.com/molML/MoleculeACE/7e6de0bd2968c56589c580f2a397f01c531ede26/MoleculeACE/Data/benchmark_data/{benchmark_name}.csv"
                )
                train_df, test_df = df[df["split"] == "train"], df[df["split"] == "test"]
                task_type = TargetType.REGRESSION
                targets = train_df["y"]
                train_smiles = train_df["smiles"].to_numpy()
                test_smiles = test_df["smiles"].to_numpy()
                y_test = test_df["y"].to_numpy()

            is_cls = task_type == TargetType.CLASSIFICATION
            task = "classification" if is_cls else "regression"

            if not is_cls and args.impl == "reference":
                wline(
                    f"\n### `{benchmark_name}`\n\n_SKIPPED: regression target; "
                    "the reference GraphTM has no regression class (use --impl single)._ \n"
                )
                continue

            y_raw = targets.to_numpy()
            if np.isnan(y_raw.astype(float)).any():
                wline(
                    f"\n### `{benchmark_name}`\n\n_SKIPPED: NaN labels in train target._ \n"
                )
                continue

            if is_cls:
                y_train = y_raw.astype(int).ravel()
                num_classes = int(y_train.max()) + 1
                if num_classes != 2:
                    wline(
                        f"\n### `{benchmark_name}`\n\n_SKIPPED: {num_classes} classes "
                        "(driver assumes binary)._ \n"
                    )
                    continue
            else:
                y_train = y_raw.astype(float).ravel()

            print(f"[{benchmark_name}] {task} train={len(train_smiles)} test={len(test_smiles)}",
                  flush=True)
            if args.shuffle_labels:
                y_train = np.random.RandomState(random_seed).permutation(y_train)

            if args.mean_baseline and not is_cls:
                # constant mean-of-TRAIN-labels predictor: the mean-predictor
                # baseline gate (no fitting, no test-label access)
                keep_tr = _parseable_mask(train_smiles)
                mean_pred = float(np.mean(np.asarray(y_train)[keep_tr]))
                y_tr_clean = np.asarray(y_train)[keep_tr]
                metrics = {}
                if y_test is not None:
                    y_te = np.asarray(y_test, dtype=float)[_parseable_mask(test_smiles)]
                    metrics = dict(
                        mae=float(np.abs(mean_pred - y_te).mean()),
                        rmse=float(np.sqrt(np.mean((mean_pred - y_te) ** 2))),
                        mae_mean_baseline=0.0,
                    )
                    med_pred = float(np.median(y_tr_clean))
                    metrics["mae_median_constant"] = float(np.abs(med_pred - y_te).mean())
                    performance = metrics["mae"]
                    results = pd.Series(metrics, name="score").to_frame()
                    results.index.name = "metric"
                else:
                    predictions = np.full(len(test_smiles), mean_pred)
                    results = benchmark.evaluate(predictions).results
                    performance = float(
                        results.query(f"Metric == '{benchmark.main_metric.label}'")["Score"].values[0]
                    )
                    for _, row in results.iterrows():
                        metrics[str(row["Metric"])] = float(row["Score"])
                    # median-of-train constant (MAE-optimal constant predictor)
                    med_pred = float(np.median(y_tr_clean))
                    mres = benchmark.evaluate(np.full(len(test_smiles), med_pred)).results
                    metrics["mae_median_constant"] = float(
                        mres.query(f"Metric == '{benchmark.main_metric.label}'")["Score"].values[0]
                    )
                wline(f"\n### `{benchmark_name}`\n\n_MEAN BASELINE (constant {mean_pred:.4f})_\n\n{results.to_markdown()}\n")
                performance_dict.setdefault(benchmark_name, {})[str(random_seed)] = float(performance)
                write_per_seed_json(
                    output_dir, args, benchmark_name, random_seed, task,
                    {**metrics, "wall_s": 0.0, "n_train": int(len(y_tr_clean))},
                )
                result_ledger.record(
                    source=("regfix_baseline" + (f":{args.sweep_tag}" if args.sweep_tag else "")),
                    benchmark=benchmark_name,
                    seed=random_seed,
                    params={**params_dict(args), "task": task, "mean_baseline": True},
                    metrics={**metrics, "wall_s": 0.0, "n_train": int(len(y_tr_clean))},
                    extra={"benchmark_set": BENCHMARK_SET, "impl": args.impl},
                )
                continue

            scores, secs, keep_te = train_and_score(
                args, train_smiles, y_train, test_smiles, random_seed, task
            )

            metrics = {}
            if is_cls:
                pos_probs = as_binary_probs(scores)
                if not keep_te.all():
                    # unparseable test rows get a neutral 0.5 so the prediction
                    # vector keeps polaris's expected length/order
                    predictions = np.full(len(test_smiles), 0.5)
                    predictions[keep_te] = pos_probs
                    wline(f"[{benchmark_name}] note: {int((~keep_te).sum())} "
                          "unparseable test SMILES -> 0.5")
                else:
                    predictions = pos_probs

                if BENCHMARK_SET == "polaris":
                    results = benchmark.evaluate(predictions > 0.5, predictions).results
                    performance = float(
                        results.query(f"Metric == '{benchmark.main_metric.label}'")["Score"].values[0]
                    )
                    metrics[benchmark.main_metric.label] = performance
                    for _, row in results.iterrows():
                        metrics[str(row["Metric"])] = float(row["Score"])
                    wline(f"\n### `{benchmark_name}` polaris table\n\n{results.to_markdown()}\n")
                else:
                    from sklearn.metrics import average_precision_score, roc_auc_score

                    y_test_bin = test_df["y"].to_numpy().astype(int)
                    metrics = dict(
                        pr_auc=float(average_precision_score(y_test_bin, predictions)),
                        auc=float(roc_auc_score(y_test_bin, predictions)),
                    )
                    if (test_df["cliff_mol"] == 1).any():
                        m = (test_df["cliff_mol"] == 1).to_numpy()
                        metrics["cliff_pr_auc"] = float(
                            average_precision_score(y_test_bin[m], predictions[m])
                        )
                    if (test_df["cliff_mol"] == 0).any():
                        m = (test_df["cliff_mol"] == 0).to_numpy()
                        metrics["noncliff_pr_auc"] = float(
                            average_precision_score(y_test_bin[m], predictions[m])
                        )
                    performance = metrics["pr_auc"]
                results = pd.Series(metrics, name="score").to_frame()
                results.index.name = "metric"
            else:
                # regression: single impl predicts in label space via score->value
                keep_tr = _parseable_mask(train_smiles)
                y_tr_clean = np.asarray(y_train)[keep_tr]
                if getattr(args, "reg_mode", "rtm") in ("rtm", "median", "bins") and _last_models[0] is not None:
                    preds = [np.asarray(tm.predict_value(test_smiles[keep_te]))
                             for tm in _last_models[0]]
                    predictions = np.mean(preds, axis=0)
                    mean_pred = float(np.mean(y_tr_clean))
                else:
                    tm_pred = np.clip(scores[:, 0], 0, args.T)
                    lo, hi = float(y_tr_clean.min()), float(y_tr_clean.max())
                    predictions = lo + tm_pred * (hi - lo) / float(args.T)
                    mean_pred = float(np.mean(y_tr_clean))
                if y_test is not None:  # moleculeace-style local labels
                    y_te = np.asarray(y_test, dtype=float)[keep_te]
                    metrics["mae"] = float(np.abs(predictions - y_te).mean())
                    metrics["rmse"] = float(np.sqrt(np.mean((predictions - y_te) ** 2)))
                    metrics["mae_mean_baseline"] = float(np.abs(mean_pred - y_te).mean())
                    from scipy.stats import spearmanr
                    metrics["spearman"] = float(spearmanr(predictions, y_te).statistic)
                    # MoleculeACE suite convention: split the test set on the
                    # cliff_mol flag (activity cliffs) and report RMSE overall
                    # / cliff / noncliff (analysis/moleculeace_results parser).
                    if BENCHMARK_SET == "moleculeace" and "cliff_mol" in test_df.columns:
                        cm = test_df["cliff_mol"].to_numpy()[keep_te]
                        for tag_, mask_ in (("cliff", cm == 1), ("noncliff", cm == 0)):
                            if mask_.any():
                                e = predictions[mask_] - y_te[mask_]
                                metrics[f"{tag_}_rmse"] = float(np.sqrt(np.mean(e ** 2)))
                    performance = metrics["mae"]
                    results = pd.Series(metrics, name="score").to_frame()
                    results.index.name = "metric"
                else:
                    # polaris hidden test set: score through benchmark.evaluate
                    if not keep_te.all():
                        full = np.full(len(test_smiles), mean_pred)
                        full[keep_te] = predictions
                        predictions = full
                    results = benchmark.evaluate(predictions).results
                    performance = float(
                        results.query(f"Metric == '{benchmark.main_metric.label}'")["Score"].values[0]
                    )
                    for _, row in results.iterrows():
                        metrics[str(row["Metric"])] = float(row["Score"])
                    metrics["mae_mean_baseline"] = None

            wline(
                f"""
### `{benchmark_name}`

Fit time: {secs:.1f}s ({len(train_smiles)} graphs x {args.epochs} epochs) task={task}

{results.to_markdown()}

"""
            )
            performance_dict.setdefault(benchmark_name, {})[str(random_seed)] = float(performance)
            write_per_seed_json(
                output_dir, args, benchmark_name, random_seed, task,
                {**metrics, "wall_s": round(secs, 2),
                 "n_train": int(len(np.asarray(train_smiles)[_parseable_mask(train_smiles)]))},
            )
            result_ledger.record(
                source=f"evaluate_{args.impl}"
                + (f":{args.sweep_tag}" if args.sweep_tag else ""),
                benchmark=benchmark_name,
                seed=random_seed,
                params={**params_dict(args), "task": task},
                metrics={**metrics, "wall_s": round(secs, 2),
                         "n_train": int(len(np.asarray(train_smiles)[_parseable_mask(train_smiles)]))},
                extra={"benchmark_set": BENCHMARK_SET, "impl": args.impl,
                       "mode": mode},
            )

    suffix = "" if mode == "eval" else f"_{mode}"
    out_json = output_dir / f"results_{BENCHMARK_SET}_{args.impl}{suffix}.json"
    # Per-run JSON for subprocess-driven sweeps (one benchmark, one seed):
    # merge into the aggregate results file rather than clobbering it.
    if args.benchmarks and len(args.benchmarks) == 1:
        merged: dict = {}
        if out_json.exists():
            try:
                merged = json.loads(out_json.read_text())
            except json.JSONDecodeError:
                merged = {}
        merged.update(
            {"benchmark_set": BENCHMARK_SET, "impl": args.impl,
             "params": params_dict(args)}
        )
        res = merged.setdefault("results", {})
        res.setdefault(benchmarks[0], {}).update(
            performance_dict.get(benchmarks[0], {})
        )
    else:
        merged = {
            "benchmark_set": BENCHMARK_SET, "impl": args.impl,
            "params": params_dict(args), "results": performance_dict,
        }
    with open(out_json, "w") as f:
        json.dump(merged, f, indent=2)
    wline(f"\nmetrics JSON written to {out_json}")
    _md["f"].close()


if __name__ == "__main__":
    main()
