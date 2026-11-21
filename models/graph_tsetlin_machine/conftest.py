# Copyright (c) 2026 Jackson Burns. MIT license.
"""Shared pytest setup for the graph_tsetlin_machine test suite."""
import sys
from pathlib import Path

import pytest

MOD_DIR = Path(__file__).resolve().parent
if str(MOD_DIR) not in sys.path:
    sys.path.insert(0, str(MOD_DIR))


def pytest_configure(config):
    config.addinivalue_line("markers", "gpu: requires a CUDA device (pycuda)")
