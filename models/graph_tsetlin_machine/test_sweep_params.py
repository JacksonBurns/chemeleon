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


def test_result_json_path_modes():
    """Sweep result filenames must be distinct per control mode (two-stage
    shuffled-stage2 control must not clobber the shuffled-label file)."""
    from run_benchmark_sweep import result_json_path
    d = Path("x")
    assert result_json_path(d, "polaris", "two-stage", "eval").name \
        == "results_polaris_two-stage.json"
    assert result_json_path(d, "polaris", "two-stage", "mean-baseline").name \
        == "results_polaris_two-stage_mean_baseline.json"
    assert result_json_path(d, "polaris", "two-stage", "shuffled").name \
        == "results_polaris_two-stage_shuffled.json"
    assert result_json_path(d, "polaris", "two-stage", "shuffled-stage2").name \
        == "results_polaris_two-stage_shuffled_stage2.json"


def test_run_mode_labels():
    """evaluate._run_mode: shuffled-stage2 is its own mode, distinct from the
    stage-1 shuffled-label control (per-seed filenames + ledger mode)."""
    import argparse
    import evaluate

    def A(**kw):
        base = dict(shuffle_labels=False, mean_baseline=False,
                    shuffle_stage2=False)
        base.update(kw)
        return argparse.Namespace(**base)

    assert evaluate._run_mode(A()) == "eval"
    assert evaluate._run_mode(A(shuffle_labels=True)) == "shuffled"
    assert evaluate._run_mode(A(mean_baseline=True)) == "mean_baseline"
    assert evaluate._run_mode(A(shuffle_stage2=True)) == "shuffled_stage2"
    # shuffle_stage2 wins the label when both are set (the two-stage control)
    assert evaluate._run_mode(A(shuffle_labels=True,
                                shuffle_stage2=True)) == "shuffled_stage2"


def test_twostage_config_yaml_parses():
    """The frozen config + per-suite params YAMLs load and carry the keys the
    sweep's cell_cmd consumes (head/encoding/head_features/bits_per_count)."""
    import yaml
    cfg = yaml.safe_load((HERE / "twostage_sweep_config.yaml").read_text())
    assert set(cfg) >= {"__default__", "cls", "reg", "provenance"}
    assert cfg["cls"]["head"] == "logistic"
    assert cfg["reg"]["head"] == "ridge"
    assert cfg["__default__"]["encoding"] == "full-binary"
    assert cfg["__default__"]["depth"] == 2
    for suite in ("polaris", "moleculeace"):
        pm = yaml.safe_load(
            (HERE / f"twostage_params_{suite}.yaml").read_text())
        m = merge_overrides(pm, "reg" if suite == "moleculeace" else "cls",
                            {"clauses": 2000, "depth": 2, "epochs": 25,
                             "features": "rich", "reg_mode": "rtm", "T": 1000,
                             "s": 1.0, "s_norm": 1.0, "n_thresholds": 16,
                             "hypervector_size": None,
                             "max_included_literals": None, "head": None,
                             "encoding": None, "head_features": None,
                             "bits_per_count": None},
                            "x")
        assert m["head"] in ("ridge", "logistic")
        assert m["encoding"] == "full-binary"
        assert m["head_features"] == "all"
