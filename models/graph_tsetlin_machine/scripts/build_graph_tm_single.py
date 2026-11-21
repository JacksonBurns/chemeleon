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

# ---------------------------------------------------------------------------
# AUTHORED IMA FIXES applied to the verbatim kernel strings (see
# models/graph_tsetlin_machine/CAPACITY_REPORT.md). Each replacement asserts
# it fired, so reference drift fails the build loudly.
#
# Fix 1 (root cause of the documented intermittent IMA): every kernel that
# loads/saves curand state does `curandState localState = state[index];
# ... state[index] = localState;` with index = blockIdx.x*blockDim.x +
# threadIdx.x, UNCONDITIONALLY. The state pool is sized by pycuda.curandom as
# SM_count*1024 slots (72*1024 = 73,728 on this Quadro RTX 6000), while the
# reference's default grid is (16*13*4,1,1)x128 = 106,496 threads. Threads
# 73,728..106,495 read/write curandState 48-byte structs past the end of the
# allocation -> intermittent illegal-memory-access (compute-sanitizer:
# "Invalid __global__ read of size 4 bytes at prepare+0x60 by thread (64,0,0)
# in block (646,0,0)"; 7186 memcheck errors at 2000 clauses x 2000 graphs in
# the reference impl). Guard every state touch with NSTATE (= # of state
# slots passed as a kernel define) and clamp the launch grid host-side so the
# guard never fires in practice (no clause coverage is lost: stride loops
# simply iterate more).
#
# Fix 2: select_clause_node's per-thread local array clause_true_node[
# MAX_NODES] overflows (stack smash -> IMA) when a TEST graph has more nodes
# than the train-set MAX_NODES define. Bound the write (extra firing nodes
# are counted into the sample domain lossily; with per-fit maxima the guard
# never fires).
#
# Fix 3: promote clause x chunk x state-bits and clause x literals address
# math to 64-bit in the kernels whose loop variable is `int`
# (calculate_messages, calculate_messages_conditional, get_ta_states,
# get_hyperliterals) so paper-scale (80k clauses x wide hypervectors) cannot
# wrap the 32-bit byte offset.
# ---------------------------------------------------------------------------
def sub(src, old, new, count):
    n = src.count(old)
    assert n == count, (n, count, old[:60])
    return src.replace(old, new)

STATE_GUARD = """            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            if (index >= NSTATE) {
                // Grid wider than the curand state pool: no RNG state for
                // this thread. Host clamps the grid so this never fires.
                return;
            }

            curandState localState = state[index];"""

for blockname in ("code_update", "code_evaluate", "code_prepare"):
    src = ns[blockname] if blockname in ("code_update",) else \
        (code_evaluate if blockname == "code_evaluate" else code_prepare)
    src = sub(
        src,
        """            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            curandState localState = state[index];""",
        STATE_GUARD,
        # code_evaluate includes the injected regression_select_updates and
        # code_prepare includes injected prepare_regression (same pattern).
        {"code_update": 2, "code_evaluate": 3, "code_prepare": 2}[blockname],
    )
    if blockname == "code_update":
        ns["code_update"] = src
    elif blockname == "code_evaluate":
        code_evaluate = src
    else:
        code_prepare = src

code_evaluate = sub(
    code_evaluate,
    """                    if (global_clause_node_output[clause*NODE_CHUNKS + node_chunk] & (1 << node_pos)) {
                        clause_true_node[clause_true_node_len] = node;
                        clause_true_node_len++;
                    }""",
    """                    if (global_clause_node_output[clause*NODE_CHUNKS + node_chunk] & (1 << node_pos)) {
                        if (clause_true_node_len < MAX_NODES) {
                            clause_true_node[clause_true_node_len] = node;
                            clause_true_node_len++;
                        }
                    }""",
    1,
)

code_evaluate = sub(
    code_evaluate,
    "                unsigned int *ta_state = &global_ta_state[clause*LA_CHUNKS*STATE_BITS];",
    "                unsigned int *ta_state = &global_ta_state[(unsigned long long)clause*LA_CHUNKS*STATE_BITS];",
    1,
)
code_evaluate = sub(
    code_evaluate,
    "                unsigned int *ta_state = &global_ta_state[clause*MESSAGE_CHUNKS*STATE_BITS];",
    "                unsigned int *ta_state = &global_ta_state[(unsigned long long)clause*MESSAGE_CHUNKS*STATE_BITS];",
    1,
)

code_clauses = sub(
    ns["code_clauses"],
    "        unsigned int *local_ta_state = &ta_state[clause * chunks * STATE_BITS];",
    "        unsigned int *local_ta_state = &ta_state[(unsigned long long)clause * chunks * STATE_BITS];",
    2,
)
code_clauses = code_clauses.replace(
    "            out[clause * literals + literal] = state;",
    "            out[(unsigned long long)clause * literals + literal] = state;",
)
code_clauses = code_clauses.replace(
    "            out[clause * literals + literal] = (local_ta_state",
    "            out[(unsigned long long)clause * literals + literal] = (local_ta_state",
)
assert code_clauses.count("(unsigned long long)clause * literals") == 2, "clause*literals cast"

# prepare()/update() clause loop vars are already unsigned long long;
# select_clause_updates/regression kernels index clause_weights[
# class*CLAUSES + clause] with int loop vars — at CLAUSES <= 100k and
# CLASSES <= 32 that product stays < 2^31 (weights are int32 elements, not
# bytes), so 32-bit math is safe there; the 64-bit casts above cover the
# byte-offset math (ta_state literals = 4-byte words, up to 80k*512*8).

ns["code_clauses"] = code_clauses


code_evaluate = sub(
    code_evaluate,
    "            unsigned int *X = &global_X[graph_index * LA_CHUNKS];",
    "            unsigned int *X = &global_X[(unsigned long long)graph_index * LA_CHUNKS];",
    1,
)
code_update = sub(
    ns["code_update"],
    "            X = &X[graph_index * LA_CHUNKS];",
    "            X = &X[(unsigned long long)graph_index * LA_CHUNKS];",
    1,
)
ns["code_update"] = code_update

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
