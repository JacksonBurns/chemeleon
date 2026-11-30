# Copyright (c) 2026 Jackson Burns. MIT license.
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent.parent          # models/grit_jepa_2d
_MODELS = _HERE.parent                                   # ~/chemeleon-working/models

sys.path.insert(0, str(_HERE))                           # `gritjepa2d` importable
_OPENGT = Path.home() / "src" / "OpenGT"                 # parity reference repo
if _OPENGT.is_dir():
    sys.path.insert(0, str(_OPENGT))
_ATOMJEPA = _MODELS / "atomjepa_2d"                      # supervised2d / subgraph
if _ATOMJEPA.is_dir():
    sys.path.insert(0, str(_ATOMJEPA))
