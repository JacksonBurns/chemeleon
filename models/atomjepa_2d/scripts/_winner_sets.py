#!/usr/bin/env python3
"""Winner-set membership rows for the two Atom-JEPA-2D arms from cliffs
cell 13 (full pool) / cliffs_subset cell 15 (published pool)."""
import ast
import json
import sys

path, cell_idx = sys.argv[1], int(sys.argv[2])
nb = json.load(open(path))
txt = ""
for o in nb["cells"][cell_idx].get("outputs", []):
    if o.get("output_type") == "execute_result":
        txt = "".join(o["data"]["text/plain"])
d = ast.literal_eval(txt.replace("\n", " ").strip())
arms = ("AtomJEPA_2D", "AtomJEPA_2D_PatchB")
for arm in arms:
    inw = sorted(b for b, s in d.items() if arm in s)
    outw = sorted(b for b, s in d.items() if arm not in s)
    outright = sorted(b for b, s in d.items() if s == {arm})
    print(f"{arm}: in winner set {len(inw)}/{len(d)}; NOT in: {outw}; "
          f"outright sole winner: {outright}")
