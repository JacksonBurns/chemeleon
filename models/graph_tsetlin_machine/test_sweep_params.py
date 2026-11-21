# Copyright (c) 2026 Jackson Burns. MIT license.
"""Tests for the tuned-sweep plumbing (no GPU): per-benchmark parameter
resolution in run_benchmark_sweep + the hpopt config space contract."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))

from run_benchmark_sweep import merge_overrides  # noqa: E402

DEFAULTS = {"clauses": 1000, "depth": 2, "epochs": 25, "features": "rich",
            "T": 1000, "s": 1.0, "s_norm": 1.0, "n_thresholds": 16,
            "reg_mode": "rtm", "hypervector_size": None,
            "max_included_literals": None}


def test_merge_precedence():
    pm = {
        "__default__": {"features": "rich,xtra1"},
        "cls": {"clauses": 500, "epochs": 40},
        "reg": {"clauses": 1000, "n_thresholds": 24},
        "tdcommons/herg": {"epochs": 15},          # exact-beat-family
    }
    m = merge_overrides(pm, "cls", DEFAULTS, "tdcommons/herg")
    assert m["epochs"] == 15 and m["clauses"] == 500
    assert m["features"] == "rich,xtra1"
    m2 = merge_overrides(pm, "reg", DEFAULTS, "tdcommons/dili")
    assert m2["clauses"] == 1000 and m2["n_thresholds"] == 24
    assert m2["epochs"] == 25  # untouched -> CLI default
    m3 = merge_overrides({}, "cls", DEFAULTS, "x")  # empty map -> defaults
    assert m3 == DEFAULTS


def test_merge_ignores_missing_keys():
    pm = {"cls": None, "reg": {"epochs": 15}}
    m = merge_overrides(pm, "cls", DEFAULTS, "b")
    assert m == DEFAULTS


def test_feature_specs_used_by_hpopt_resolve():
    """Every preset spec in the hpopt grid must resolve in molecule_graph."""
    import molecule_graph as mg
    sys.path.insert(0, str(HERE / "scripts"))
    import hpopt
    for spec in hpopt.FEATURE_GRID:
        s = mg.resolve_features(spec)
        assert s.atom and s.raw == spec
    # the aeb6da1-era global default is a valid config
    d = hpopt.GLOBAL_DEFAULT
    assert d["features"] in hpopt.FEATURE_GRID
    assert d["clauses"] in hpopt.CLAUSES
