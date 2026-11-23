# Copyright (c) 2026 Jackson Burns. MIT license.
import sys
from pathlib import Path

# make `atomjepa2d` importable when running `pytest tests/` from the module dir
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
