#!/usr/bin/env python3
"""Dump notebook cells (source, truncated) for inspection."""
import json
import sys

nb = json.load(open(sys.argv[1]))
lim = int(sys.argv[2]) if len(sys.argv) > 2 else 2600
for i, c in enumerate(nb["cells"]):
    src = "".join(c["source"])
    print(f"===== CELL {i} ({c['cell_type']}) =====")
    print(src[:lim])
