# Copyright (c) 2026 Jackson Burns. MIT license.
"""Runtime-import hygiene gate (HARD RULE from Jackson): the gritjepa2d
package must import NOTHING from the banned list — plain torch + numpy
(+ chemprop for the data contract) only. tests/ are exempt (that is how
parity is checked)."""
from __future__ import annotations

import re
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent / "gritjepa2d"
BANNED = re.compile(
    r"\b(torch_geometric|torch_scatter|torch_sparse|torch_cluster|"
    r"opt_einsum|networkx|metis|graphgym)\b"
)
IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)")


def _runtime_files():
    return sorted(PKG.rglob("*.py"))


def test_no_banned_module_imports():
    offenders = []
    for f in _runtime_files():
        for i, line in enumerate(f.read_text().splitlines(), 1):
            m = IMPORT_RE.match(line)
            if m and BANNED.search(m.group(1)):
                offenders.append(f"{f.name}:{i}: {line.strip()}")
    assert not offenders, "banned runtime imports:\n" + "\n".join(offenders)


def test_no_banned_strings_in_import_lines():
    """Catch aliased imports too (import torch_geometric as pyg)."""
    offenders = []
    for f in _runtime_files():
        for i, line in enumerate(f.read_text().splitlines(), 1):
            s = line.strip()
            if s.startswith(("import ", "from ")) and BANNED.search(s):
                offenders.append(f"{f.name}:{i}: {s}")
    assert not offenders, "\n".join(offenders)
