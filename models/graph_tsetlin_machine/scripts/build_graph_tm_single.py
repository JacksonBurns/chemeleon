#!/usr/bin/env python3
"""Assemble models/graph_tsetlin_machine/graph_tm_single.py:
host code (authored) + CUDA kernel strings (verbatim from the reference, MIT,
plus authored regression kernels injected into the evaluate/prepare blocks)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
REF = os.path.join(REPO, "models/graph_tsetlin_machine/reference/GraphTsetlinMachine/GraphTsetlinMachine")
KERN = os.path.join(REF, "kernels.py")
OUT = os.path.join(REPO, "models/graph_tsetlin_machine/graph_tm_single.py")
HOST = os.path.join(HERE, "graph_tm_single_host")

ns = {}
exec(compile(open(KERN).read(), KERN, "exec"), ns)
for k in ("code_header", "code_update", "code_evaluate", "code_prepare",
          "code_transform", "code_clauses"):
    assert k in ns, k

evm = open(os.path.join(HERE, "regression_kernels_rtm.cuh")).read()
prp = open(os.path.join(HERE, "regression_kernels_prepare.cuh")).read()

# Inject the regression kernels at the end of the extern "C" block of
# code_evaluate (regression_evaluate, regression_select_updates) and
# code_prepare (prepare_regression). The block ends with the final
# '    }' before '"""'.
def inject(block_src, fragment):
    idx = block_src.rstrip().rfind("\n    }")
    assert idx != -1, "extern C block end not found"
    return block_src[:idx] + "\n" + fragment + block_src[idx:]

code_evaluate = inject(ns["code_evaluate"], evm)
code_prepare = inject(ns["code_prepare"], prp)

# sanity: our kernels must be inside the extern "C" braces
for name, src, fn in (("evaluate", code_evaluate, "regression_select_updates"),
                      ("evaluate", code_evaluate, "regression_evaluate"),
                      ("prepare", code_prepare, "prepare_regression")):
    i = src.find(f"__global__ void {fn}")
    assert i != -1, (name, fn)
    j = src.find("\n    }", i)
    assert src.count("{", 0, i) > src.count("}", 0, i), name

HEAD = open(os.path.join(HOST, "head.py")).read()
TAIL = open(os.path.join(HOST, "tail.py")).read()

parts = [HEAD, "\n\n# ===== CUDA kernel sources (adapted verbatim from reference/kernels.py",
         " # (c) 2024-2025 Ole-Christoffer Granmo, MIT) + authored regression kernels =====\n"]
for k in ("code_header", "code_update", "code_prepare", "code_evaluate",
          "code_transform", "code_clauses"):
    v = ns[k] if k in ("code_header", "code_update", "code_transform", "code_clauses") \
        else (code_prepare if k == "code_prepare" else code_evaluate)
    assert '"""' not in v, k
    parts.append(f'{k} = """{v}"""\n')
parts.append(TAIL)

src = "".join(parts)
compile(src, OUT, "exec")
open(OUT, "w").write(src)
n = src.count("\n") + 1
print(f"wrote {OUT} ({len(src)} bytes, {n} lines)")
