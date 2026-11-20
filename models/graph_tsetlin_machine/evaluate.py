# Copyright (c) 2026 Jackson Burns. MIT license.
"""Graph Tsetlin Machine (GraphTM) benchmark driver.

Style-matched to models/rf_fingerprint/evaluate.py: BENCHMARK_SET env var
(polaris | moleculeace), positional OUTPUT_DIR, seeds loop, markdown results.

Molecules are encoded as hypervectorized directed labeled multigraphs via
``molecule_graph.py`` (atoms = nodes with one-hot Z/degree/H symbols, bonds =
typed directed edges) and trained with the CUDA
``MultiClassGraphTsetlinMachine`` from cair/GraphTsetlinMachine
(arXiv:2507.14874). Requires the ``graph-tm`` conda env (pycuda + nvcc;
see reference/SETUP_REPORT.md).

REGRESSION benchmarks are SKIPPED: the GraphTM reference implementation has no
regression class (roadmap item only). A regression port (Regression Tsetlin
Machine vote-sum -> GraphTM deep clauses) is future work on this branch.

Hyperparameters: paper-scale settings are huge (10k-80k clauses); we start at
a molecule-sized default (500 clauses, depth 2) and expose all of them as CLI
flags for sweeps.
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

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

BENCHMARK_SET = os.getenv("BENCHMARK_SET", "polaris")
print(f"Running benchmark set {BENCHMARK_SET}")

POLARIS_BENCHMARKS = (
    "polaris/pkis2-ret-wt-cls-v2",
    "polaris/pkis2-kit-wt-cls-v2",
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
    "CHEMBL231_Ki",
    "CHEMBL233_Ki",
    "CHEMBL234_Ki",
    "CHEMBL235_EC50",
    "CHEMBL237_Ki",
    "CHEMBL238_Ki",
    "CHEMBL239_EC50",
    "CHEMBL244_Ki",
    "CHEMBL262_Ki",
    "CHEMBL2835_Ki",
    "CHEMBL4005_Ki",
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
        "--seeds",
        type=int,
        nargs="+",
        default=[42, 117, 709, 1701, 9001],
    )
    parser.add_argument(
        "--quicktest",
        action="store_true",
        help="Only run the first 3 classification benchmarks with seed 42.",
    )
    return parser.parse_args()


def make_tm(args: argparse.Namespace):
    from GraphTsetlinMachine.tm import MultiClassGraphTsetlinMachine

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


def train_and_score(args, train_smiles, y_train, test_smiles, num_classes, seed):
    """Build graphs (train vocab shared with test via init_with) and fit.

    Unparseable training rows are dropped (SMILES/graphs/labels filtered
    together). Returns (test_scores, wall_seconds, test_keep_mask);
    test_scores is an (n_test_kept, num_classes) array of clause-vote sums
    covering exactly test_smiles[test_keep_mask] (row alignment preserved).
    """
    np.random.seed(seed)
    keep_tr = _parseable_mask(train_smiles)
    train_smiles = np.asarray(train_smiles)[keep_tr]
    y_train = np.asarray(y_train)[keep_tr]
    keep_te = _parseable_mask(test_smiles)
    test_smiles = np.asarray(test_smiles)[keep_te]

    vocab = build_symbol_vocab(train_smiles)
    train_graphs = molecules_to_graphs(
        train_smiles,
        vocab=vocab,
        hypervector_size=args.hypervector_size,
        hypervector_bits=args.hypervector_bits,
        one_hot_encoding=args.one_hot,
    )
    t0 = time.time()
    tm = make_tm(args)
    # MultiClassGraphTsetlinMachine.fit takes 1-D integer labels (tm.py:1001:
    # number_of_outputs = max(Y)+1, one-hot+T encoding done internally).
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


if __name__ == "__main__":
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = open(output_dir / "train_results.md", "w")
    output_file.write(
        f"""# Graph Tsetlin Machine Results
timestamp: {datetime.datetime.now()}
clauses={args.clauses} T={args.T} s={args.s} depth={args.depth}
epochs={args.epochs} hypervector_size={args.hypervector_size}
hypervector_bits={args.hypervector_bits} one_hot={args.one_hot}
message_size={args.message_size} message_bits={args.message_bits}
max_included_literals={args.max_included_literals}
"""
    )
    performance_dict = {}
    benchmarks = POLARIS_BENCHMARKS if BENCHMARK_SET == "polaris" else MOLECULEACE_BENCHMARKS
    seeds = [42] if args.quicktest else args.seeds
    if args.quicktest:
        benchmarks = [b for b in benchmarks][:3]

    for random_seed in seeds:
        output_file.write(f"## Random Seed {random_seed}\n")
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
            else:
                df = pd.read_csv(
                    f"https://raw.githubusercontent.com/molML/MoleculeACE/7e6de0bd2968c56589c580f2a397f01c531ede26/MoleculeACE/Data/benchmark_data/{benchmark_name}.csv"
                )
                train_df, test_df = df[df["split"] == "train"], df[df["split"] == "test"]
                task_type = TargetType.REGRESSION
                targets = train_df["y"]
                train_smiles = train_df["smiles"].to_numpy()
                test_smiles = test_df["smiles"].to_numpy()

            if task_type != TargetType.CLASSIFICATION:
                output_file.write(
                    f"\n### `{benchmark_name}`\n\n_SKIPPED: regression target; "
                    "GraphTM reference has no regression class (future work)._ \n"
                )
                continue

            y_train = targets.to_numpy()
            if np.isnan(y_train.astype(float)).any():
                output_file.write(
                    f"\n### `{benchmark_name}`\n\n_SKIPPED: NaN labels in train target._ \n"
                )
                continue
            y_train = y_train.astype(int).ravel()
            num_classes = int(y_train.max()) + 1
            if num_classes != 2:
                output_file.write(
                    f"\n### `{benchmark_name}`\n\n_SKIPPED: {num_classes} classes "
                    "(driver assumes binary)._ \n"
                )
                continue

            print(f"[{benchmark_name}] train={len(train_smiles)} test={len(test_smiles)}")
            scores, secs, keep_te = train_and_score(
                args, train_smiles, y_train, test_smiles, num_classes, random_seed
            )
            pos_probs = as_binary_probs(scores)
            if not keep_te.all():
                # unparseable test rows get a neutral 0.5 so the prediction
                # vector keeps polaris's expected length/order
                predictions = np.full(len(test_smiles), 0.5)
                predictions[keep_te] = pos_probs
                print(f"[{benchmark_name}] note: {int((~keep_te).sum())} unparseable test SMILES -> 0.5")
            else:
                predictions = pos_probs

            if BENCHMARK_SET == "polaris":
                results = benchmark.evaluate(predictions > 0.5, predictions).results
                performance = results.query(
                    f"Metric == '{benchmark.main_metric.label}'"
                )["Score"].values[0]
            else:
                from sklearn.metrics import average_precision_score, roc_auc_score

                results = pd.DataFrame.from_records(
                    [
                        dict(
                            metric="overall test AP",
                            value=average_precision_score(test_df["y"], predictions),
                        ),
                        dict(
                            metric="cliff test AP",
                            value=average_precision_score(
                                test_df[test_df["cliff_mol"] == 1]["y"],
                                predictions[test_df["cliff_mol"].to_numpy() == 1],
                            )
                            if (test_df["cliff_mol"] == 1).any()
                            else np.nan,
                        ),
                        dict(
                            metric="noncliff test AP",
                            value=average_precision_score(
                                test_df[test_df["cliff_mol"] == 0]["y"],
                                predictions[test_df["cliff_mol"].to_numpy() == 0],
                            )
                            if (test_df["cliff_mol"] == 0).any()
                            else np.nan,
                        ),
                        dict(metric="test AUROC", value=roc_auc_score(test_df["y"], predictions)),
                    ],
                    index="metric",
                )
                performance = results.at["overall test AP", "value"]

            print(f"[{benchmark_name}] done in {secs:.1f}s")
            output_file.write(
                f"""
### `{benchmark_name}`

Fit time: {secs:.1f}s ({len(train_smiles)} graphs x {args.epochs} epochs)

{results.to_markdown()}

"""
            )
            performance_dict.setdefault(benchmark_name, {})[str(random_seed)] = float(performance)

        output_file.write(
            f"""
### Summary

```
results_dict = {json.dumps(performance_dict, indent=4)}
```
"""
        )
    output_file.close()
