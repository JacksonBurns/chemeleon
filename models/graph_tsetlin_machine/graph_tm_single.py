# Copyright (c) 2026 Jackson Burns. MIT license.
"""Self-contained Graph Tsetlin Machine (GraphTM) - CUDA, single file.

Implements the graph Tsetlin machine of arXiv:2507.14874 ("A Tsetlin Machine
for Logical Learning and Reasoning With Graphs", Granmo et al.) as ONE
dependency-light module: the CUDA kernels below are embedded verbatim/adapted
from cair/GraphTsetlinMachine (c6129e1, (c) 2024-2025 Ole-Christoffer Granmo,
MIT) and compiled at runtime with ``pycuda.compiler.SourceModule`` (JIT).
There is NO import of the installed ``GraphTsetlinMachine`` package for the
TM core - only the CPU graph *encoder* semantics are reused, and those are
re-implemented here via ``molecule_graph.molecules_to_graphs``.

Two heads share the same deep-clause message-passing core:

* ``task='classification'`` - per-class clause weights, vote sums per class
  (reference ``MultiClassGraphTsetlinMachine`` semantics, tm.py:943-959).
* ``task='regression'``     - a single set of positive clause weights summed
  into one vote sum, clamped to T, and scaled back to label space
  ``y = min_y + (T_y/(max_y-min_y)) * T``. Update rule adapted from
  pyTsetlinMachine ``RegressionTsetlinMachine`` (ConvolutionalTsetlinMachine.c
  ``tm_update_regression``/``sum_up_class_votes_regression``): clauses with a
  positive prediction error receive Type II feedback (decrement weight, Type
  II clause TA feedback), clauses with a negative error receive Type I
  feedback (increment weight, Type I clause TA feedback on the selected true
  node), each clause sampled with probability (error/T)**2.

Graph inputs to ``fit``/``predict`` may be given as (any mix):
  * native ``GraphTsetlinMachine.graphs.Graphs`` objects (reference format),
  * lists of :class:`molecule_graph.PlainGraph`,
  * lists of JSON-able graph dicts (``molecules_to_graph_json`` format),
  * lists of SMILES strings (encoded with ``molecule_graph``).

Stability notes (see models/graph_tsetlin_machine/CAPACITY_REPORT.md): the
intermittent CUDA illegal-memory-access of reference/SETUP_REPORT.md 4.7 is
FIXED (curand state-pool guard + grid clamp + bounded select_clause_node
local array + 64-bit offset casts). Clause counts scale to >= 10,000
(20/20 + 5/5 + 5/5 stress gates, compute-sanitizer clean). The fit loop
launches ~8 kernels per graph (sample-by-sample, as upstream) and is NOT
parallel across graphs - run exactly one GPU job at a time.

Usage::

    from graph_tm_single import GraphTM
    tm = GraphTM(n_clauses=500, T=1000, s=1.0, depth=2, epochs=25, task='classification', seed=42)
    tm.fit(train_smiles, y_train, vocab=vocab)      # or graphs built by molecule_graph.py
    tm.predict(test_smiles)                          # class labels (init_with train vocab)

Kernel sources in this file:
"""

import sys
import time
import pickle
import warnings
from pathlib import Path

import numpy as np

_MOD_DIR = str(Path(__file__).resolve().parent)
if _MOD_DIR not in sys.path:  # `import molecule_graph` works from any cwd
    sys.path.insert(0, _MOD_DIR)

# Import of this module must work on machines without a GPU: pycuda.autoinit
# (which grabs a CUDA context) is imported lazily inside _require_cuda().
try:  # pragma: no cover - exercised only where CUDA exists
    import pycuda.driver as _cuda_probe
    import pycuda.autoinit  # noqa: F401  (initialises the device context)
    import pycuda.curandom as curandom
    from pycuda.gpuarray import to_gpu as _to_gpu
    CUDA_OK = True
except Exception as _e:  # ImportError, LogicError (no device), ...
    CUDA_OK = False
    _CUDA_IMPORT_ERROR = _e


def _require_cuda():
    if not CUDA_OK:
        raise RuntimeError(
            "graph_tm_single needs CUDA (pycuda + a GPU). Import failed: "
            f"{type(_CUDA_IMPORT_ERROR).__name__}: {_CUDA_IMPORT_ERROR}"
        )


def _gpusafe_repr(self):
    cls = type(self).__name__
    return (f"<{cls} n_clauses={self.number_of_clauses} T={self.T} s={self.s} "
            f"depth={self.depth} task={self.task!r} epochs={self.epochs} "
            f"trained={getattr(self, 'initialized', False)}>")


# GPU RNG: per-thread curand states. Seeded via numpy RandomState (the same
# mechanism as upstream's module-level `curandom.XORWOWRandomNumberGenerator()`).
def _make_curand_state(seed):
    _require_cuda()

    def seed_getter(n):
        rs = np.random.RandomState(seed & 0x7FFFFFFF)
        return _to_gpu(rs.randint(-(2**31), 2**31 - 1, size=n).astype(np.int32))

    rng = curandom.XORWOWRandomNumberGenerator(seed_getter=seed_getter)
    # Number of curandState slots in the pool (block_count x
    # generators_per_block = SM_count x 1024). Kernels must never launch
    # more threads than this: state[index] is indexed unconditionally.
    rng.state_slots = int(rng.block_count * rng.generators_per_block)
    return rng



# ===== CUDA kernel sources (adapted verbatim from reference/kernels.py # (c) 2024-2025 Ole-Christoffer Granmo, MIT) + authored regression kernels =====
code_header = """
    #include <curand_kernel.h>
    
    #define INT_SIZE 32

    #define LA_CHUNKS (((LITERALS-1)/INT_SIZE + 1))
    #define CLAUSE_CHUNKS ((CLAUSES-1)/INT_SIZE + 1)

    #define MESSAGE_LITERALS (MESSAGE_SIZE*2)
    #define MESSAGE_CHUNKS (((MESSAGE_LITERALS-1)/INT_SIZE + 1))

    #define NODE_CHUNKS ((MAX_NODES-1)/INT_SIZE + 1)

    #if (LITERALS % 32 != 0)
    #define FILTER (~(0xffffffff << (LITERALS % INT_SIZE)))
    #else
    #define FILTER 0xffffffff
    #endif

    #if (MESSAGE_LITERALS % 32 != 0)
    #define MESSAGE_FILTER (~(0xffffffff << (MESSAGE_LITERALS % INT_SIZE)))
    #else
    #define MESSAGE_FILTER 0xffffffff
    #endif
"""
code_update = """
    extern "C"
    {

        // Increment the states of each of those 32 Tsetlin Automata flagged in the active bit vector.
        __device__ inline void inc(unsigned int *ta_state, int chunk, unsigned int active)
        {
            unsigned int carry, carry_next;
            int id = chunk*STATE_BITS;
            carry = active;
            for (int b = 0; b < STATE_BITS; ++b) {
                if (carry == 0)
                    break;

                carry_next = ta_state[id + b] & carry; // Sets carry bits (overflow) passing on to next bit
                ta_state[id + b] = ta_state[id + b] ^ carry; // Performs increments with XOR
                carry = carry_next;
            }

            if (carry > 0) {
                for (int b = 0; b < STATE_BITS; ++b) {
                    ta_state[id + b] |= carry;
                }
            }   
        }

        // Decrement the states of each of those 32 Tsetlin Automata flagged in the active bit vector.
        __device__ inline void dec(unsigned int *ta_state, int chunk, unsigned int active)
        {
            unsigned int carry, carry_next;
            int id = chunk*STATE_BITS;
            carry = active;
            for (int b = 0; b < STATE_BITS; ++b) {
                if (carry == 0)
                    break;
                    
                carry_next = (~ta_state[id + b]) & carry; // Sets carry bits (overflow) passing on to next bit
                ta_state[id + b] = ta_state[id + b] ^ carry; // Performs increments with XOR
                carry = carry_next;
            }

            if (carry > 0) {
                for (int b = 0; b < STATE_BITS; ++b) {
                    ta_state[id + b] &= ~carry;
                }
            } 
        }

        __device__ inline void update_clause_message(
            curandState *localState,
            float s,
            int target_sign,
            unsigned int *ta_state,
            int clause_output,
            int clause_node,
            int number_of_include_actions,
            int *X
        )
        {
            if (target_sign > 0) {
                // Type I Feedback
                for (int la_chunk = 0; la_chunk < MESSAGE_CHUNKS; ++la_chunk) {
                    // Generate random bit values
                    unsigned int la_feedback = 0;
                    for (int b = 0; b < INT_SIZE; ++b) {
                        if (curand_uniform(localState) <= 1.0/s) {
                            la_feedback |= (1 << b);
                        }
                    }

                    if (clause_output && number_of_include_actions <= MAX_INCLUDED_LITERALS) {
                        #if BOOST_TRUE_POSITIVE_FEEDBACK == 1
                            inc(ta_state, la_chunk, X[clause_node*MESSAGE_CHUNKS + la_chunk]);
                        #else
                            inc(ta_state, la_chunk, X[clause_node*MESSAGE_CHUNKS + la_chunk] & (~la_feedback));
                        #endif

                        dec(ta_state, la_chunk, (~X[clause_node*MESSAGE_CHUNKS + la_chunk]) & la_feedback);
                    } else {
                        dec(ta_state, la_chunk, la_feedback);
                    }
                }
            } else if (target_sign < 0 && clause_output) {
                // Type II Feedback

                for (int la_chunk = 0; la_chunk < MESSAGE_CHUNKS; ++la_chunk) {
                    inc(ta_state, la_chunk, (~X[clause_node*MESSAGE_CHUNKS + la_chunk]) & (~ta_state[la_chunk*STATE_BITS + STATE_BITS - 1]));
                }
            }
        }

        __device__ inline void update_clause(
            curandState *localState,
            float s,
            int target_sign,
            unsigned int *ta_state,
            int clause_output,
            int clause_node,
            int number_of_include_actions,
            int *X
        )
        {
            if (target_sign > 0) {

                // Type I Feedback
                for (int la_chunk = 0; la_chunk < LA_CHUNKS; ++la_chunk) {
                    // Generate random bit values
                    unsigned int la_feedback = 0;
                    for (int b = 0; b < INT_SIZE; ++b) {
                        if (curand_uniform(localState) <= 1.0/s) {
                            la_feedback |= (1 << b);
                        }
                    }

                    if (clause_output && number_of_include_actions <= MAX_INCLUDED_LITERALS) {
                        #if BOOST_TRUE_POSITIVE_FEEDBACK == 1
                            inc(ta_state, la_chunk, X[clause_node*LA_CHUNKS + la_chunk]);
                        #else
                            inc(ta_state, la_chunk, X[clause_node*LA_CHUNKS + la_chunk] & (~la_feedback));
                        #endif

                        dec(ta_state, la_chunk, (~X[clause_node*LA_CHUNKS + la_chunk]) & la_feedback);
                    } else {
                        dec(ta_state, la_chunk, la_feedback);
                    }
                }
            } else if (target_sign < 0 && clause_output) {
                // Type II Feedback

                for (int la_chunk = 0; la_chunk < LA_CHUNKS; ++la_chunk) {
                    inc(ta_state, la_chunk, (~X[clause_node*LA_CHUNKS + la_chunk]) & (~ta_state[la_chunk*STATE_BITS + STATE_BITS - 1]));
                }
            }
        }

       __global__ void update_message(
            curandState *state,
            float s,
            unsigned int *global_ta_state,
            int number_of_nodes,
            int *clause_node,
            int *number_of_include_actions,
            int *X,
            int *class_clause_update
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            if (index >= NSTATE) {
                // Grid wider than the curand state pool: no RNG state for
                // this thread. Host clamps the grid so this never fires.
                return;
            }

            curandState localState = state[index];

            // Calculate clause output first
            for (unsigned long long clause = index; clause < CLAUSES; clause += stride) {
                unsigned int *ta_state = &global_ta_state[clause*MESSAGE_CHUNKS*STATE_BITS];

                for (unsigned long long class_id = 0; class_id < CLASSES; ++class_id) {
                    update_clause_message(&localState, s, class_clause_update[class_id*CLAUSES + clause], ta_state, clause_node[clause] != -1, clause_node[clause], number_of_include_actions[clause], X);
                }
            }
        
            state[index] = localState;
        }

        __global__ void update(
            curandState *state,
            float s,
            unsigned int *global_ta_state,
            int number_of_nodes,
            int graph_index,
            int *clause_node,
            int *number_of_include_actions,
            int *X,
            int *class_clause_update
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            if (index >= NSTATE) {
                // Grid wider than the curand state pool: no RNG state for
                // this thread. Host clamps the grid so this never fires.
                return;
            }

            curandState localState = state[index];

            X = &X[(unsigned long long)graph_index * LA_CHUNKS];

            // Calculate clause output first
            for (unsigned long long clause = index; clause < CLAUSES; clause += stride) {
                unsigned int *ta_state = &global_ta_state[clause*LA_CHUNKS*STATE_BITS];

                for (unsigned long long class_id = 0; class_id < CLASSES; ++class_id) {
                    update_clause(&localState, s, class_clause_update[class_id*CLAUSES + clause], ta_state, clause_node[clause] != -1, clause_node[clause], number_of_include_actions[clause], X);
                }
            }
        
            state[index] = localState;
        }
    }
"""
code_prepare = """
    extern "C"
    {
        __global__ void prepare_message_ta_state(unsigned int *global_ta_state)
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            for (unsigned long long clause = index; clause < CLAUSES; clause += stride) {
                unsigned int *ta_state = &global_ta_state[clause*MESSAGE_CHUNKS*STATE_BITS];
                for (int message_ta_chunk = 0; message_ta_chunk < MESSAGE_CHUNKS; ++message_ta_chunk) {
                    for (int b = 0; b < STATE_BITS-1; ++b) {
                        ta_state[message_ta_chunk*STATE_BITS + b] = ~0;
                    }
                    ta_state[message_ta_chunk*STATE_BITS + STATE_BITS - 1] = 0;
                }
            }
        }

        __global__ void prepare(curandState *state, unsigned int *global_ta_state, int *clause_weights, int *class_sum)
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            if (index >= NSTATE) {
                // Grid wider than the curand state pool: no RNG state for
                // this thread. Host clamps the grid so this never fires.
                return;
            }

            curandState localState = state[index];

            for (unsigned long long clause = index; clause < CLAUSES; clause += stride) {
                for (unsigned long long class_id = 0; class_id < CLASSES; ++class_id) {
                    #if NEGATIVE_CLAUSES == 1
                        clause_weights[class_id*CLAUSES + clause] = 1 - 2 * (curand(&localState) % 2); // 1 - 2*(clause % CLASSES != class_id);
                    #else
                        clause_weights[class_id*CLAUSES + clause] = 1;
                    #endif
                }

                unsigned int *ta_state = &global_ta_state[clause*LA_CHUNKS*STATE_BITS];
                for (int la_chunk = 0; la_chunk < LA_CHUNKS; ++la_chunk) {
                    for (int b = 0; b < STATE_BITS-1; ++b) {
                        ta_state[la_chunk*STATE_BITS + b] = ~0;
                    }
                    ta_state[la_chunk*STATE_BITS + STATE_BITS - 1] = 0;
                }
            }

            state[index] = localState;
        }
        // Regression variant of prepare(): clause weights = +1 for every
        // output (RTM threshold banks: one weight column per threshold
        // output); TA states identical to the reference prepare() kernel.
        __global__ void prepare_regression(curandState *state,
                                           unsigned int *global_ta_state,
                                           int *clause_weights)
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            if (index >= NSTATE) {
                // Grid wider than the curand state pool: no RNG state for
                // this thread. Host clamps the grid so this never fires.
                return;
            }

            curandState localState = state[index];

            for (unsigned long long clause = index; clause < CLAUSES; clause += stride) {
                for (unsigned long long class_id = 0; class_id < CLASSES; ++class_id) {
                    clause_weights[class_id*CLAUSES + clause] = 1;
                }

                unsigned int *ta_state = &global_ta_state[clause*LA_CHUNKS*STATE_BITS];
                for (int la_chunk = 0; la_chunk < LA_CHUNKS; ++la_chunk) {
                    for (int b = 0; b < STATE_BITS-1; ++b) {
                        ta_state[la_chunk*STATE_BITS + b] = ~0;
                    }
                    ta_state[la_chunk*STATE_BITS + STATE_BITS - 1] = 0;
                }
            }

            state[index] = localState;
        }

    }
"""
code_evaluate = """
    extern "C"
    {

        // Counts number of include actions for a given clause
        __device__ inline int count_number_of_include_actions_message(unsigned int *ta_state)
        {
            int number_of_include_actions = 0;
            for (int k = 0; k < MESSAGE_CHUNKS-1; ++k) {
                unsigned int ta_pos = k*STATE_BITS + STATE_BITS-1;
                number_of_include_actions += __popc(ta_state[ta_pos]);
            }
            unsigned int ta_pos = (MESSAGE_CHUNKS-1)*STATE_BITS + STATE_BITS-1;
            number_of_include_actions += __popc(ta_state[ta_pos] & MESSAGE_FILTER);

            return(number_of_include_actions);
        }


        // Counts number of include actions for a given clause
        __device__ inline int count_number_of_include_actions(unsigned int *ta_state)
        {
            int number_of_include_actions = 0;
            for (int k = 0; k < LA_CHUNKS-1; ++k) {
                unsigned int ta_pos = k*STATE_BITS + STATE_BITS-1;
                number_of_include_actions += __popc(ta_state[ta_pos]);
            }
            unsigned int ta_pos = (LA_CHUNKS-1)*STATE_BITS + STATE_BITS-1;
            number_of_include_actions += __popc(ta_state[ta_pos] & FILTER);

            return(number_of_include_actions);
        }

        __global__ void evaluate(
            int *global_clause_node_output,
            int *clause_weights,
            int number_of_nodes,
            int *class_sum
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            int number_of_node_chunks = (number_of_nodes - 1)/INT_SIZE + 1;
            unsigned int node_filter;
            if ((number_of_nodes % INT_SIZE) != 0) {
                node_filter = (~(0xffffffff << (number_of_nodes % INT_SIZE)));
            } else {
                node_filter = 0xffffffff;
            }

            for (int clause = index; clause < CLAUSES; clause += stride) {
                int clause_output = 0;
                for (int k = 0; k < number_of_node_chunks-1; ++k) {
                    if (global_clause_node_output[clause*NODE_CHUNKS + k]) {
                        clause_output = 1;
                        break;
                    }
                }

                if (global_clause_node_output[clause*NODE_CHUNKS + number_of_node_chunks-1] & node_filter) {
                    clause_output = 1;
                }

                if (clause_output) {
                    for (int class_id = 0; class_id < CLASSES; ++class_id) {
                        int clause_weight = clause_weights[class_id*CLAUSES + clause];
                        atomicAdd(&class_sum[class_id], clause_weight);                 
                    }
                }
            }
        }

        __global__ void select_clause_node(
            curandState *state,
            int *global_clause_node_output,
            int number_of_nodes,
            int *clause_node
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            if (index >= NSTATE) {
                // Grid wider than the curand state pool: no RNG state for
                // this thread. Host clamps the grid so this never fires.
                return;
            }

            curandState localState = state[index];

            int clause_true_node[MAX_NODES];
            int clause_true_node_len;

            for (int clause = index; clause < CLAUSES; clause += stride) {
                clause_true_node_len = 0;
                for (int node = 0; node < number_of_nodes; ++node) {
                    int node_chunk = node / INT_SIZE;
                    int node_pos = node % INT_SIZE;

                    if (global_clause_node_output[clause*NODE_CHUNKS + node_chunk] & (1 << node_pos)) {
                        if (clause_true_node_len < MAX_NODES) {
                            clause_true_node[clause_true_node_len] = node;
                            clause_true_node_len++;
                        }
                    }
                }

                if (clause_true_node_len > 0) {
                    clause_node[clause] = clause_true_node[curand(&localState) % (clause_true_node_len)];
                } else {
                    clause_node[clause] = -1;
                }
            }

            state[index] = localState;
        }

        __global__ void select_clause_updates(
            curandState *state,
            int *clause_weights,
            int *class_sum,
            int *y,
            int example,
            int *clause_node,
            int *class_clause_update
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            if (index >= NSTATE) {
                // Grid wider than the curand state pool: no RNG state for
                // this thread. Host clamps the grid so this never fires.
                return;
            }

            curandState localState = state[index];

            for (int clause = index; clause < CLAUSES; clause += stride) {
                for (int class_id = 0; class_id < CLASSES; ++class_id) {
                    int local_class_sum = class_sum[class_id];
                    if (local_class_sum > THRESHOLD) {
                        local_class_sum = THRESHOLD;
                    } else if (local_class_sum < -THRESHOLD) {
                        local_class_sum = -THRESHOLD;
                    }

                    int target = 1 - 2*(local_class_sum > y[example*CLASSES + class_id]);
                    int sign = (clause_weights[class_id*CLAUSES + clause] >= 0) - (clause_weights[class_id*CLAUSES + clause] < 0);
                    int absolute_prediction_error = abs(y[example*CLASSES + class_id] - local_class_sum);

                    if ((target == -1 && curand_uniform(&localState) > 1.0*Q/max(1, CLASSES-1)) || (curand_uniform(&localState) > 1.0*absolute_prediction_error/(2*THRESHOLD))) {
                        class_clause_update[class_id*CLAUSES + clause] = 0;
                    } else {
                        class_clause_update[class_id*CLAUSES + clause] = target*sign;

                        if (target*sign > 0 && clause_node[clause] != -1 && abs(clause_weights[class_id*CLAUSES + clause]) < INT_MAX) {
                            clause_weights[class_id*CLAUSES + clause] += sign;
                        } else if (target*sign < 0 && clause_node[clause] != -1) {
                            clause_weights[class_id*CLAUSES + clause] -= sign;

                            #if NEGATIVE_CLAUSES == 0
                                if (clause_weights[class_id*CLAUSES + clause] < 1) {
                                    clause_weights[class_id*CLAUSES + clause] = 1;
                                }
                            #endif
                        }
                    }
                }
            }

            state[index] = localState;
        }

        __global__ void calculate_messages(
            unsigned int *global_ta_state,
            int *node_type,
            int number_of_node_types,
            int number_of_nodes,
            int graph_index,
            int *global_clause_node_output,
            int *number_of_include_actions,
            unsigned int *global_X
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            unsigned int clause_node_output;

            int number_of_node_chunks = (number_of_nodes - 1)/INT_SIZE + 1;
            unsigned int node_filter;
            if ((number_of_nodes % INT_SIZE) != 0) {
                node_filter = (~(0xffffffff << (number_of_nodes % INT_SIZE)));
            } else {
                node_filter = 0xffffffff;
            }

            unsigned int *X = &global_X[(unsigned long long)graph_index * LA_CHUNKS];

            for (int clause_node_chunk = index; clause_node_chunk < (CLAUSES)*(NODE_CHUNKS); clause_node_chunk += stride) {
                int clause = clause_node_chunk % CLAUSES;
                int node_chunk = clause_node_chunk / CLAUSES;

                unsigned int *ta_state = &global_ta_state[(unsigned long long)clause*LA_CHUNKS*STATE_BITS];

                if (node_chunk == 0) {
                   number_of_include_actions[clause] = count_number_of_include_actions(ta_state);
                }

                clause_node_output = ~0;
                for (int node_pos = 0; (node_pos < INT_SIZE) && ((node_chunk * INT_SIZE + node_pos) < number_of_nodes); ++node_pos) {
                    int node = node_chunk * INT_SIZE + node_pos;

                    if (node_type[graph_index + node] == (clause % number_of_node_types)) {
                        for (int la_chunk = 0; la_chunk < LA_CHUNKS-1; ++la_chunk) {
                            if ((ta_state[la_chunk*STATE_BITS + STATE_BITS - 1] & X[node*LA_CHUNKS + la_chunk]) != ta_state[la_chunk*STATE_BITS + STATE_BITS - 1]) {
                                clause_node_output &= ~(1 << node_pos);
                            }
                        }

                        if ((ta_state[(LA_CHUNKS-1)*STATE_BITS + STATE_BITS - 1] & X[node*LA_CHUNKS + LA_CHUNKS-1] & FILTER) != (ta_state[(LA_CHUNKS-1)*STATE_BITS + STATE_BITS - 1] & FILTER)) {
                            clause_node_output &= ~(1 << node_pos);
                        }
                    } else {
                        clause_node_output &= ~(1 << node_pos);   
                    }
                }
                
                if (node_chunk == number_of_node_chunks - 1) {
                    global_clause_node_output[clause*NODE_CHUNKS + node_chunk] = clause_node_output & node_filter;
                } else {
                    global_clause_node_output[clause*NODE_CHUNKS + node_chunk] = clause_node_output;
                }
            }
        }

        __global__ void calculate_messages_conditional(
            unsigned int *global_ta_state,
            int *node_type,
            int number_of_node_types,
            int number_of_nodes,
            int graph_index,
            int *global_clause_node_output_condition,
            int *global_clause_node_output,
            int *number_of_include_actions,
            unsigned int *X
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            unsigned int clause_node_output;

            int number_of_node_chunks = (number_of_nodes - 1)/INT_SIZE + 1;
            unsigned int node_filter;
            if ((number_of_nodes % INT_SIZE) != 0) {
                node_filter = (~(0xffffffff << (number_of_nodes % INT_SIZE)));
            } else {
                node_filter = 0xffffffff;
            }

            for (int clause_node_chunk = index; clause_node_chunk < (CLAUSES)*(NODE_CHUNKS); clause_node_chunk += stride) {
                int clause = clause_node_chunk / NODE_CHUNKS;
                int node_chunk = clause_node_chunk % NODE_CHUNKS;

                unsigned int *ta_state = &global_ta_state[(unsigned long long)clause*MESSAGE_CHUNKS*STATE_BITS];

                if (node_chunk == 0) {
                   number_of_include_actions[clause] += count_number_of_include_actions_message(ta_state);
                }

                clause_node_output = ~0;
                for (int node_pos = 0; (node_pos < INT_SIZE) && ((node_chunk * INT_SIZE + node_pos) < number_of_nodes); ++node_pos) {
                    int node = node_chunk * INT_SIZE + node_pos;

                    if (node_type[graph_index + node] == (clause % number_of_node_types)) {
                        for (int la_chunk = 0; la_chunk < MESSAGE_CHUNKS-1; ++la_chunk) {
                            if ((ta_state[la_chunk*STATE_BITS + STATE_BITS - 1] & X[node*MESSAGE_CHUNKS + la_chunk]) != ta_state[la_chunk*STATE_BITS + STATE_BITS - 1]) {
                                clause_node_output &= ~(1 << node_pos);
                            }
                        }

                        if ((ta_state[(MESSAGE_CHUNKS-1)*STATE_BITS + STATE_BITS - 1] & X[node*MESSAGE_CHUNKS + MESSAGE_CHUNKS-1] & MESSAGE_FILTER) != (ta_state[(MESSAGE_CHUNKS-1)*STATE_BITS + STATE_BITS - 1] & MESSAGE_FILTER)) {
                            clause_node_output &= ~(1 << node_pos);
                        }
                    } else {
                        clause_node_output &= ~(1 << node_pos);
                    }
                }
                
                if (node_chunk == number_of_node_chunks - 1) {
                    global_clause_node_output[clause*NODE_CHUNKS + node_chunk] = global_clause_node_output_condition[clause*NODE_CHUNKS + node_chunk] & clause_node_output & node_filter;
                } else {
                    global_clause_node_output[clause*NODE_CHUNKS + node_chunk] = global_clause_node_output_condition[clause*NODE_CHUNKS + node_chunk] & clause_node_output;
                }
            }
        }

        __global__ void prepare_messages(
            int number_of_nodes,
            unsigned int *clause_X_int
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            for (int node_message_bit = index; node_message_bit < number_of_nodes * MESSAGE_SIZE; node_message_bit += stride) {
                int node = node_message_bit / MESSAGE_SIZE;
                int message_bit = node_message_bit % MESSAGE_SIZE;

                clause_X_int[node * MESSAGE_LITERALS + message_bit] = 0;
                clause_X_int[node * MESSAGE_LITERALS + MESSAGE_SIZE + message_bit] = 1;
            }
        }

        __global__ void exchange_messages(
            int number_of_nodes,
            int *hypervectors,
            unsigned int *global_clause_node_output,
            int node_index,
            int global_edge_index,
            int *number_of_graph_node_edges,
            int *edge,
            unsigned int *clause_X_int
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            int bit[MESSAGE_BITS];

            for (int clause = index; clause < CLAUSES; clause += stride) {
                for (int bit_index = 0; bit_index < MESSAGE_BITS; ++bit_index) {
                     bit[bit_index] = hypervectors[clause*MESSAGE_BITS + bit_index];
                }

                int edge_index = global_edge_index;
                for (int source_node = 0; source_node < number_of_nodes; ++source_node) {
                    unsigned int source_node_chunk = source_node / INT_SIZE;
                    unsigned int source_node_pos = source_node % INT_SIZE;
                    
                    if ((global_clause_node_output[clause*NODE_CHUNKS + source_node_chunk] & (1 << source_node_pos)) > 0) { 
                        for (int i = 0; i < number_of_graph_node_edges[node_index + source_node]; ++i) {
                            int destination_node = edge[(edge_index + i) * 2];
                            int edge_type = edge[(edge_index + i)* 2 + 1];

                            for (int bit_index = 0; bit_index < MESSAGE_BITS; ++bit_index) {
                                int shifted_bit = (bit[bit_index] + edge_type) % MESSAGE_SIZE;
                                clause_X_int[destination_node * MESSAGE_LITERALS + shifted_bit] = 1;
                                clause_X_int[destination_node * MESSAGE_LITERALS + MESSAGE_SIZE + shifted_bit] = 0;
                            }
                        }
                    }
                    edge_index += number_of_graph_node_edges[node_index + source_node];
                }
            }
        }

        __global__ void encode_messages(
            int number_of_nodes,
            unsigned int *clause_X_int,
            unsigned int *clause_X
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            for (int node_message_chunk = index; node_message_chunk < number_of_nodes * MESSAGE_CHUNKS; node_message_chunk += stride) {
                int node = node_message_chunk / MESSAGE_CHUNKS;
                int message_chunk = node_message_chunk % MESSAGE_CHUNKS;
                int X_int_base = node*MESSAGE_LITERALS + message_chunk * INT_SIZE;

                int message = 0;
                for (int bit_pos = 0; (bit_pos < INT_SIZE) && (message_chunk * INT_SIZE + bit_pos < MESSAGE_LITERALS); ++bit_pos) {
                    if (clause_X_int[X_int_base + bit_pos]) {
                        message |= (1 << bit_pos);
                    }
                }

                clause_X[node*MESSAGE_CHUNKS + message_chunk] = message;
            }
        }
// =====================================================================
        // RTM threshold-decomposition regression head (CLASSES == number_of_
        // thresholds K). Faithful port of the RegressionTsetlinMachine
        // semantics with hinge threshold targets:
        //
        //   output j has its OWN clause bank: clauses l in
        //   [j*CLAUSES_PER_BANK, (j+1)*CLAUSES_PER_BANK) (tail clauses clamp
        //   to the last bank). Clause weights w_lj live at
        //   clause_weights[j*CLAUSES + l] (the standard per-class layout;
        //   initialized to +1 by prepare_regression).
        //
        //   score_j = sum_{l in bank j} w_l * clause_output_l, CLIPPED to
        //   [0, REG_CLIP[j]] where REG_CLIP[j] = max target of output j
        //   (= T - tau_j in scaled label units). The clip is essential: it
        //   keeps every output's dynamic range reachable, removing the
        //   vote-floor mean-collapse of the single-bank head.
        //
        //   target_ij = (y_i - tau_j)^+ (hinge; precomputed on the host into
        //   encoded_Y[i*K + j]).
        //
        //   Update (per output j, per sample, exactly tm_update_regression):
        //     e = clip(score_j) - target_j;
        //     each clause l of bank j receives feedback with probability
        //     (e/T)^2;
        //       e > 0 (over-prediction): Type II -> clause_node gate: only
        //         FIRING clauses get feedback; weight-- if w > 1.
        //       e < 0 (under-prediction): Type I -> weight++ if w < INT_MAX
        //         (firing gate as in the C: Type Ia increments the weight;
        //         the update kernel applies the max_included_literals budget).
        //
        //   Readout (host): y_hat_scaled = mean_j (clip(score_j) + tau_j),
        //   monotone increasing in y, then train-set quantile calibration.
        //
        // The update/select_clause_node/update_message plumbing is shared
        // with the classification path: class_clause_update[bank*CLAUSES + l]
        // is nonzero only in each clause's own bank slot, and update_clause
        // is a no-op for target_sign == 0.
        // =====================================================================

        __global__ void regression_evaluate(
            int *global_clause_node_output,
            int *clause_weights,
            int number_of_nodes,
            int *class_sum,
            int clauses_per_bank
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            int number_of_node_chunks = (number_of_nodes - 1)/INT_SIZE + 1;
            unsigned int node_filter;
            if ((number_of_nodes % INT_SIZE) != 0) {
                node_filter = (~(0xffffffff << (number_of_nodes % INT_SIZE)));
            } else {
                node_filter = 0xffffffff;
            }

            for (int clause = index; clause < CLAUSES; clause += stride) {
                int clause_output = 0;
                for (int k = 0; k < number_of_node_chunks-1; ++k) {
                    if (global_clause_node_output[clause*NODE_CHUNKS + k]) {
                        clause_output = 1;
                        break;
                    }
                }

                if (global_clause_node_output[clause*NODE_CHUNKS + number_of_node_chunks-1] & node_filter) {
                    clause_output = 1;
                }

                if (clause_output) {
                    int bank = clause/clauses_per_bank;
                    if (bank >= CLASSES) {
                        bank = CLASSES-1;
                    }
                    atomicAdd(&class_sum[bank], clause_weights[bank*CLAUSES + clause]);
                }
            }
        }

        __global__ void regression_select_updates(
            curandState *state,
            int *clause_weights,
            int *class_sum,
            int *y,
            int example,
            int *clause_node,
            int *class_clause_update,
            int *reg_clip,
            int *number_of_include_actions,
            int clauses_per_bank
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            if (index >= NSTATE) {
                // Grid wider than the curand state pool: no RNG state for
                // this thread. Host clamps the grid so this never fires.
                return;
            }

            curandState localState = state[index];

            for (int clause = index; clause < CLAUSES; clause += stride) {
                int bank = clause/clauses_per_bank;
                if (bank >= CLASSES) {
                    bank = CLASSES-1;
                }

                // The update/update_message kernels loop over ALL outputs;
                // a clause only feeds its own bank, zero the rest.
                for (int class_id = 0; class_id < CLASSES; ++class_id) {
                    class_clause_update[class_id*CLAUSES + clause] = 0;
                }

                int votes = class_sum[bank];
                int clip = reg_clip[bank];
                if (votes > clip) {
                    votes = clip;
                }

                int target = y[example*CLASSES + bank];
                int prediction_error = votes - target;
                float pe = 1.0f*prediction_error/THRESHOLD;

                int clause_output = (clause_node[clause] != -1);

                // Each clause of the bank receives feedback with probability
                // pe^2 (tm_update_regression: pow(1.0*prediction_error/T, 2)).
                if (curand_uniform(&localState) > pe*pe) {
                    continue;
                }

                if (prediction_error > 0) {
                    // Type II feedback: only firing clauses (C reference gates
                    // the whole update on clause_output) -> exclude side.
                    if (clause_output) {
                        class_clause_update[bank*CLAUSES + clause] = -1;
                        if (clause_weights[bank*CLAUSES + clause] > 1) {
                            clause_weights[bank*CLAUSES + clause]--;
                        }
                    }
                } else if (prediction_error < 0) {
                    // Type I feedback: grow firing clauses within the literal
                    // budget (Type Ia, weight++ as in the C), shrink the rest
                    // (Type Ib) - the update kernel applies both branches.
                    class_clause_update[bank*CLAUSES + clause] = 1;
                    if (clause_output
                        && number_of_include_actions[clause] <= MAX_INCLUDED_LITERALS
                        && abs(clause_weights[bank*CLAUSES + clause]) < INT_MAX) {
                        clause_weights[bank*CLAUSES + clause]++;
                    }
                }
            }

            state[index] = localState;
        }


    }
"""
code_transform = """
	extern "C" {

	__global__ void transform(int *global_clause_node_output, int number_of_nodes, int *transformed_X) {
		int index = blockIdx.x * blockDim.x + threadIdx.x;
		int stride = blockDim.x * gridDim.x;

		for (int clause = index; clause < CLAUSES; clause += stride) {
			int clause_output = 0;
			for (int n = 0; n < number_of_nodes; n++) {
				int chunk_nr = n / INT_SIZE;
				int chunk_pos = n % INT_SIZE;

				if (global_clause_node_output[clause * NODE_CHUNKS + chunk_nr] & (1 << chunk_pos)) {
					clause_output = 1;
					break;
				}
			}
			if (clause_output)
				transformed_X[clause] = 1;
			else
				transformed_X[clause] = 0;
		}
	}

	__global__ void transform_nodewise(
        unsigned int *global_clause_node_output,
        int number_of_nodes, int *transformed_X
    ) {
		int index = blockIdx.x * blockDim.x + threadIdx.x;
		int stride = blockDim.x * gridDim.x;

		for (int clause = index; clause < CLAUSES; clause += stride) {
			for (int n = 0; n < number_of_nodes; n++) {
				unsigned int chunk_nr = n / INT_SIZE;
				unsigned int chunk_pos = n % INT_SIZE;

				transformed_X[clause * number_of_nodes + n] =
					(global_clause_node_output[clause * NODE_CHUNKS + chunk_nr] & (1 << chunk_pos)) > 0;
			}
		}
	}

	}

"""
code_clauses = """
extern "C" {

__global__ void get_ta_states(unsigned int *ta_state, unsigned int chunks, unsigned int literals, unsigned int *out) {
    // :param: global_ta_state
    // Array of TAs for each literal.
    //
    // :param: chunks
    // Number of chunks.
    //
    // :param: literals
    // Number of literals.
    //
    // Shape:
    // For Clauses:
    //        (         CLAUSES,        LA_CHUNKS,           STATE_BITS)
    //        (number of clauses, number of chunks, number of state bits)
    // For Messages:
    //        (         CLAUSES,            MESSAGE_CHUNKS,           STATE_BITS)
    //        (number of clauses, number of message chunks, number of state bits)
    //
    //
    // :param: out
    // Output array to store the state values of each TA.
    // Shape: (CLAUSES, literals)
    int index = blockIdx.x * blockDim.x + threadIdx.x;
    int stride = blockDim.x * gridDim.x;

    for (int clause = index; clause < CLAUSES; clause += stride) {
        unsigned int *local_ta_state = &ta_state[(unsigned long long)clause * chunks * STATE_BITS];

        for (int literal = 0; literal < literals; ++literal) {
            unsigned int state = 0;
            int chunk_nr = literal / INT_SIZE;
            int chunk_pos = literal % INT_SIZE;

            for (int bit = 0; bit < STATE_BITS; ++bit)
                if (local_ta_state[chunk_nr * STATE_BITS + bit] & (1 << chunk_pos)) state |= (1 << bit);

            out[(unsigned long long)clause * literals + literal] = state;
        }
    }

}


__global__ void get_hyperliterals(unsigned int *ta_state, unsigned int chunks, unsigned int literals, unsigned int *out) {
    // :param: global_ta_state
    // Array of TAs for each literal.
    //
    // :param: chunks
    // Number of chunks.
    //
    // :param: literals
    // Number of literals.
    //
    // Shape:
    // For Clauses:
    //        (         CLAUSES,        LA_CHUNKS,           STATE_BITS)
    //        (number of clauses, number of chunks, number of state bits)
    // For Messages:
    //        (         CLAUSES,            MESSAGE_CHUNKS,           STATE_BITS)
    //        (number of clauses, number of message chunks, number of state bits)
    //
    //
    // :param: out
    // Output array to store the include/exclude action of each TA.
    // Shape: (CLAUSES, literals)
    int index = blockIdx.x * blockDim.x + threadIdx.x;
    int stride = blockDim.x * gridDim.x;

    for (int clause = index; clause < CLAUSES; clause += stride) {
        unsigned int *local_ta_state = &ta_state[(unsigned long long)clause * chunks * STATE_BITS];

        for (int literal = 0; literal < literals; ++literal) {
            int chunk_nr = literal / INT_SIZE;
            int chunk_pos = literal % INT_SIZE;
            out[(unsigned long long)clause * literals + literal] = (local_ta_state[chunk_nr * STATE_BITS + STATE_BITS - 1] & (1 << chunk_pos)) > 0;
        }
    }

}

}

"""


# ============================================================================
# CPU-side graph encoder (self-contained: stdlib + numpy + molecule_graph;
# produces the exact array layout the CUDA kernels consume, byte-compatible
# with cair/GraphTsetlinMachine graphs.Graphs - no import of that package).
# ============================================================================

import hashlib


class GraphsLite:
    """Compact re-implementation of the reference ``Graphs`` encoding.

    Produces the same uint32 arrays as graphs.py: X (per-node hypervector
    bits: literals [0, size) set / [size, 2*size) cleared), node_index,
    number_of_graph_node_edges, edge_index, edge (dst, edge_type_id) pairs,
    node_type, and the sha256(X, edge) signature used for buffer reuse.
    """

    def __init__(self, node_symbols, edges, vocab, hypervector_size=128,
                 hypervector_bits=2, one_hot_encoding=False, seed=0,
                 init_with=None):
        self.number_of_graphs = len(node_symbols)
        self.number_of_graph_nodes = np.zeros(self.number_of_graphs, dtype=np.uint32)
        for i, syms in enumerate(node_symbols):
            self.number_of_graph_nodes[i] = len(syms)

        if init_with is not None:
            self.edge_type_id = init_with.edge_type_id
            self.node_type_id = init_with.node_type_id
            self.symbol_id = init_with.symbol_id
            self.vocab = init_with.vocab
            self.hypervector_size = init_with.hypervector_size
            self.hypervector_bits = init_with.hypervector_bits
            self.hypervectors = init_with.hypervectors
            self.number_of_hypervector_chunks = init_with.number_of_hypervector_chunks
        else:
            self.edge_type_id = {}
            self.node_type_id = {"Plain": 0}
            self.symbol_id = {name: i for i, name in enumerate(vocab)}
            self.vocab = list(vocab)
            self.hypervector_size = hypervector_size
            self.hypervector_bits = hypervector_bits
            if one_hot_encoding:
                self.hypervector_size = len(self.symbol_id)
                self.hypervector_bits = 1
                self.hypervectors = np.zeros((len(self.symbol_id), 1), dtype=np.uint32)
                for i in range(len(self.symbol_id)):
                    self.hypervectors[i, 0] = i
            else:
                self.hypervectors = np.zeros(
                    (len(self.symbol_id), self.hypervector_bits), dtype=np.uint32)
                rs = np.random.RandomState(seed)
                indexes = np.arange(self.hypervector_size)
                for i in range(len(self.symbol_id)):
                    self.hypervectors[i, :] = rs.choice(
                        indexes, size=self.hypervector_bits, replace=False)
            self.number_of_hypervector_chunks = (self.hypervector_size * 2 - 1) // 32 + 1

        self.node_index = np.zeros(self.number_of_graphs, dtype=np.uint32)
        if self.number_of_graphs > 1:
            self.node_index[1:] = np.add.accumulate(self.number_of_graph_nodes[:-1])
        self.max_number_of_graph_nodes = int(self.number_of_graph_nodes.max())
        self.max_number_of_graph_node_chunks = \
            (self.max_number_of_graph_nodes - 1) // 32 + 1
        self.number_of_nodes = int(self.number_of_graph_nodes.sum())
        self.node_type = np.zeros(self.number_of_nodes, dtype=np.uint32)
        self.number_of_graph_node_edges = np.zeros(self.number_of_nodes, dtype=np.uint32)
        self.edge_index = np.zeros(self.number_of_nodes, dtype=np.uint32)
        self.X = np.zeros((self.number_of_nodes, self.number_of_hypervector_chunks),
                          dtype=np.uint32)
        # negation half starts all-1 (a symbol clears its negation bits)
        size = self.hypervector_size
        for k in range(size, size * 2):
            self.X[:, k // 32] |= np.uint32(1 << (k % 32))

        # count outgoing edges per node, build edge array
        total_edges = sum(len(e) for e in edges)
        self.edge = np.zeros((total_edges, 2), dtype=np.uint32)
        node_ptr = 0
        edge_ptr = 0
        for gi, node_edges in enumerate(edges):
            for (src, dst, etype) in node_edges:
                self.number_of_graph_node_edges[node_ptr + src] += 1
            node_ptr += self.number_of_graph_nodes[gi]
        node_ptr = 0
        for gi, node_edges in enumerate(edges):
            n = self.number_of_graph_nodes[gi]
            for k in range(n):
                self.edge_index[node_ptr + k] = edge_ptr
                for (src, dst, etype) in node_edges:
                    if src == k:
                        if etype not in self.edge_type_id:
                            self.edge_type_id[etype] = len(self.edge_type_id)
                        self.edge[edge_ptr, 0] = dst
                        self.edge[edge_ptr, 1] = self.edge_type_id[etype]
                        edge_ptr += 1
            node_ptr += n
        self.number_of_graph_node_edges = self.number_of_graph_node_edges.astype(np.uint32)

        # node properties -> X bits
        node_ptr = 0
        for gi, syms in enumerate(node_symbols):
            for node, sym_list in enumerate(syms):
                for sym in sym_list:
                    if sym not in self.symbol_id:
                        raise KeyError(f"symbol {sym!r} not in vocab "
                                       "(build vocab from the training set)")
                    sid = self.symbol_id[sym]
                    row = node_ptr + node
                    for k in self.hypervectors[sid, :]:
                        self.X[row, k // 32] |= np.uint32(1 << (k % 32))
                        self.X[row, (k + size) // 32] &= np.uint32(~(1 << ((k + size) % 32)))
            node_ptr += self.number_of_graph_nodes[gi]

        self.encoded = True
        m = hashlib.sha256()
        m.update(self.X.data)
        m.update(self.edge.data)
        self.signature = m.digest()

    def number_of_node_types(self):
        return len(self.node_type_id)

    def __len__(self):
        return self.number_of_graphs


def _as_plain(graphs, vocab=None, features="basic"):
    """Normalise items to (node_symbols, edges, vocab) triples.

    When ``vocab`` is given (the TRAIN vocab), SMILES are encoded with it so
    atomic numbers outside the train alphabet map to ``ZUNK`` instead of
    crashing the hypervector encoder at predict time. ``features`` is passed
    to the adapter ('basic' Z/DEG/H, 'rich' adds HYB/AROM/Q/RING).
    """
    import molecule_graph as mg
    from rdkit import Chem
    vocab_list = list(vocab) if vocab is not None else None
    out = []
    for gobj in graphs:
        if isinstance(gobj, str):
            mol = Chem.MolFromSmiles(gobj)
            if mol is None:
                out.append(None)
                continue
            pg = mg.molecules_to_plain_graphs([gobj], vocab=vocab_list,
                                              features=features)[0]
            out.append((pg.node_symbols, pg.edges, pg.vocab))
        elif isinstance(gobj, dict):
            nodes = [n["symbols"] for n in gobj["nodes"]]
            edges = [(e["src"], e["dst"], e["edge_type"]) for e in gobj["edges"]]
            out.append((nodes, edges, gobj.get("vocab", [])))
        elif isinstance(gobj, mg.PlainGraph):
            out.append((gobj.node_symbols, gobj.edges, gobj.vocab))
        elif isinstance(gobj, (list, tuple)):  # (node_symbols, edges) pair
            out.append((gobj[0], gobj[1], []))
        else:
            raise TypeError(f"unsupported graph item type: {type(gobj)!r}")
    return out


def _coerce_graphs(graphs, vocab=None, hypervector_size=128, hypervector_bits=2,
                   one_hot_encoding=False, init_with=None, seed=0, features="basic"):
    """Normalise graph input to a native-layout ``GraphsLite`` object.

    Accepts: SMILES strings, graph dicts (``molecules_to_graph_json`` layout),
    :class:`molecule_graph.PlainGraph`, ``(node_symbols, edges)`` pairs,
    GraphsLite, or an existing reference ``Graphs`` (passed through).
    ``init_with`` shares symbol ids + hypervectors (train/test consistency).
    ``features`` selects the node alphabet: 'basic' (Z/DEG/H) or 'rich'
    (+HYB/AROM/Q/RING); SMILES inputs encode accordingly.
    """
    if graphs is None:
        raise ValueError("graphs is None")
    if len(graphs) == 0:
        raise ValueError("empty graph collection")
    if isinstance(graphs, GraphsLite):
        return graphs
    first = graphs[0]
    if isinstance(first, GraphsLite):
        return graphs
    if hasattr(first, "encode") and hasattr(first, "hypervectors"):
        return graphs  # native reference Graphs passes through
    if init_with is not None and not (
            hasattr(init_with, "hypervectors") and hasattr(init_with, "signature")):
        raise ValueError("init_with must be a Graphs object built by this function")

    triples = _as_plain(graphs, vocab=vocab if vocab is not None
                        else (init_with.vocab if init_with is not None else None),
                        features=features)
    kept = [t for t in triples if t is not None]  # unparseable SMILES skipped
    if len(kept) != len(triples):
        # keep alignment predictable: encode only parseable graphs
        pass
    node_symbols = [t[0] for t in kept]
    edges = [t[1] for t in kept]
    if vocab is None:
        vocab = sorted({sym for gsyms in node_symbols for nsyms in gsyms for sym in nsyms})
    return GraphsLite(node_symbols, edges, vocab=list(vocab),
                      hypervector_size=hypervector_size,
                      hypervector_bits=hypervector_bits,
                      one_hot_encoding=one_hot_encoding,
                      seed=seed, init_with=init_with)


# ============================================================================
# RTM threshold decomposition (pure CPU, testable): RegressionTsetlinMachine
# semantics port. Output j predicts the hinge (y - tau_j)^+ over a K-point
# threshold grid tau_j spanning the scaled label range [0, T]; its clause
# bank is clauses [j*Cpb, (j+1)*Cpb); its vote-sum is clipped to
# [0, T - tau_j]; readout = mean_j (clip_j + tau_j), inverse-scaled to label
# space (optionally quantile-calibrated against training votes).
# ============================================================================

def build_threshold_grid(T, n_thresholds):
    """Equally spaced RTM thresholds tau_0..tau_{K-1} in scaled label units.

    tau_0 = 0 (hence output 0 = the plain label, clip T) and spacing
    T*(K-1)/K** ... canonical grid: tau_j = round(j*T/K) so the targets
    (y - tau_j)^+ cover the full range with resolution T/K.
    """
    T = int(T)
    K = int(n_thresholds)
    assert T >= 1 and K >= 1
    taus = np.round(np.arange(K) * (T / float(K))).astype(np.int32)
    assert taus[0] == 0 and taus[-1] < T
    return taus


def build_hinge_targets(y_scaled, taus):
    """encoded_Y[i, j] = max(y_scaled[i] - taus[j], 0) (the (y - tau_j)^+)."""
    y_scaled = np.asarray(y_scaled, dtype=np.int64)
    taus = np.asarray(taus, dtype=np.int64)
    return np.maximum(y_scaled[:, None] - taus[None, :], 0).astype(np.int32)


def rtm_composite(scores, taus, clips):
    """RTM readout (scaled units): per sample, mean_j clip(score_j, 0, c_j).

    For a perfect fit this equals g(y) = mean_j (y - tau_j)^+, a strictly
    increasing function of y on [0, T] (rtm_inverse maps it back)."""
    scores = np.asarray(scores, dtype=np.float64)
    clips = np.asarray(clips, dtype=np.float64)
    return np.minimum(np.maximum(scores, 0.0), clips).mean(axis=1)


def rtm_g_curve(T, taus):
    """g(y) = mean_j (y - tau_j)^+ over a dense y-grid (monotone increasing)."""
    ys = np.linspace(0.0, float(T), 4097)
    g = np.maximum(ys[:, None] - np.asarray(taus, dtype=np.float64)[None, :],
                   0.0).mean(axis=1)
    return ys, g


def rtm_inverse(composite, T, taus):
    """Invert the hinge-mean map: y_scaled = g^{-1}(mean_j clip(score_j))."""
    ys, g = rtm_g_curve(T, taus)
    return np.interp(np.asarray(composite, dtype=np.float64), g, ys)


def _scale_y(yf, min_y, max_y, T):
    if max_y == min_y:
        return np.zeros(len(yf), dtype=np.int32)
    return np.round((np.asarray(yf, dtype=np.float64) - min_y)
                    / (max_y - min_y) * T).astype(np.int32)


# ============================================================================
# GraphTM: CUDA graph Tsetlin machine with classification + regression heads
# ============================================================================

class GraphTM:
    """Deep Tsetlin Machine over directed labelled hypervector graphs.

    Args:
        n_clauses: number of clause Tsetlin automata. The IMA cap of the
            reference implementation (<=1000, SETUP_REPORT.md 4.7) is fixed:
            stress gates pass at 10,000 clauses x 3,360 graphs
            (CAPACITY_REPORT.md). Paper scale is 10k-80k.
        T: voting threshold (also the regression vote scale).
        s: clause sparsity parameter; a scalar or a tuple with ``depth``
            entries (one per message-passing layer, layer 1 = surface).
        s_norm: normalisation factor for the per-literal Type I feedback
            probability (``1/(s*s_norm)``); default 1.0 = plain Type I.
        reg_mode: regression head variant. ``'rtm'`` = faithful
            RegressionTsetlinMachine threshold decomposition (K hinge
            outputs j with target (y - tau_j)^+, per-threshold clause banks,
            signed bounded weights, per-output clipped vote-sum readout,
            quantile calibration); ``'mean'`` = legacy single-bank RTM
            clamped vote-sum linear inverse map; ``'median'`` = rank-
            calibrated vote sum (empirical quantile matching on training
            votes); ``'bins'`` = K quantile-bin multi-output classification
            (one GraphTM fit, MultiOutput encoding), predictions = expected
            value (mean) of the estimated label CDF (interpolated
            0.5-quantile = median head).
        depth: message-passing layers (>= 1).
        epochs: default number of training epochs per ``fit`` call.
        hypervector_size / hypervector_bits: k-of-n symbol hypervectors.
        bits: Tsetlin automata states = bits + 1 (uint32 chunks; <= 32).
        one_hot: exact one-hot symbol hypervectors (collision-free).
        message_size / message_bits: clause-message hypervector alphabet.
        max_included_literals: sparse-clause cap (paper uses 4-8).
        task: ``'classification'`` (argmax of per-class vote sums) or
            ``'regression'`` (clamped vote sum inverse-scaled to label space).
        seed: RNG seed (numpy RandomState -> curand seeds, symbol and clause
            hypervectors).
        grid/block: CUDA launch config; ``grid=None`` auto-selects
            ``(16*SM_count, 1, 1)`` from the device.
        verbose: print per-epoch progress lines.
    """

    def __init__(self, n_clauses=500, T=1000, s=1.0, s_norm=1.0, depth=2,
                 epochs=25, hypervector_size=128, hypervector_bits=2, bits=8,
                 one_hot=False, message_size=256, message_bits=2,
                 max_included_literals=8, task="classification",
                 reg_mode="rtm", quantile=0.5, n_bins=10, n_thresholds=16,
                 rtm_calibrate=True, features="basic",
                 seed=42,
                 q=1.0, boost_true_positive_feedback=1, double_hashing=False,
                 grid=None, block=(128, 1, 1), verbose=False):
        assert int(n_clauses) >= 1, "n_clauses >= 1"
        assert int(depth) >= 1, "depth >= 1"
        assert task in ("classification", "regression"), f"bad task {task!r}"
        self.number_of_clauses = int(n_clauses)
        self.T = int(T)
        self.depth = int(depth)
        self.s = (s,) * self.depth if not isinstance(s, tuple) else tuple(float(v) for v in s)
        assert len(self.s) == self.depth, "s tuple length must equal depth"
        assert all(v >= 1.0 for v in self.s), \
            "s >= 1.0 required (Type I feedback probability 1/(s*s_norm) <= 1)"
        self.s_norm = float(s_norm)
        self.epochs = int(epochs)
        self.hypervector_size = int(hypervector_size)
        self.hypervector_bits = int(hypervector_bits)
        self.bits = int(bits)
        self.one_hot = bool(one_hot)
        self.message_size = int(message_size)
        self.message_bits = int(message_bits)
        self.max_included_literals = (int(max_included_literals)
                                      if max_included_literals is not None else None)
        self.task = task
        assert reg_mode in ("rtm", "mean", "median", "bins"), f"bad reg_mode {reg_mode!r}"
        self.reg_mode = reg_mode
        self.quantile = float(quantile)
        self.n_bins = int(n_bins)
        self.n_thresholds = int(n_thresholds)
        assert self.n_thresholds >= 1, "n_thresholds >= 1"
        self.rtm_calibrate = bool(rtm_calibrate)
        import molecule_graph as _mg
        self.features = _mg.resolve_features(features).raw  # validates presets
        self.seed = int(seed)
        self.q = float(q)
        self.boost_true_positive_feedback = int(boost_true_positive_feedback)
        self.double_hashing = bool(double_hashing)
        self.grid = grid
        self.block = block
        self.verbose = bool(verbose)
        self.negative_clauses = 1
        self.initialized = False
        self.graphs_signature_train = np.array([])
        self.graphs_signature_test = np.array([])
        self.encoded_Y = np.array([])
        self.ta_state = np.array([])
        self.message_ta_state = [np.array([])] * (self.depth - 1)
        self.clause_weights = np.array([])
        self.min_y = None
        self.max_y = None
        self._reg_clips = np.array([], dtype=np.int32)
        self._rtm_taus = None
        self._rtm_cpb = 0
        self._timings = {"fit_s": 0.0, "predict_s": 0.0}
        self._rng = None

    # -- internals ----------------------------------------------------------

    def __repr__(self):
        return _gpusafe_repr(self)

    def _log(self, *a):
        if self.verbose:
            print(*a, file=sys.stderr, flush=True)

    def _get_rng(self):
        return _rng_for(self.seed)

    def _resolve_grid(self):
        # Kernel threads touch curand state[index] unconditionally; the state
        # pool (pycuda.curandom) has SM_count * 1024 slots. A wider grid
        # reads/writes past that allocation -> intermittent illegal memory
        # access (see CAPACITY_REPORT.md). Clamp grid*block to the pool.
        sms = _cuda_probe.Device(0).get_attribute(
            _cuda_probe.device_attribute.MULTIPROCESSOR_COUNT)
        max_blocks = (sms * 1024) // int(self.block[0])
        if self.grid is not None:
            grid = tuple(self.grid)
            if grid[0] > max_blocks:
                warnings.warn(
                    f"grid {grid} exceeds curand state pool "
                    f"({sms} SM x 1024 slots / block {self.block[0]} = "
                    f"{max_blocks} blocks); clamping to prevent OOB RNG-state "
                    "access.", stacklevel=2)
                grid = (max_blocks,) + grid[1:]
            return grid
        # Auto: cover the largest stride-loop domain - the clause x node-chunk
        # loops in calculate_messages / calculate_messages_conditional - with
        # one thread per work item, capped at the RNG-state pool. (Launching
        # more threads than work items wastes state slots and launch time.)
        node_chunks = (int(self.max_number_of_graph_nodes) + 31) // 32
        domain = max(self.number_of_clauses * node_chunks,
                     self.number_of_clauses,
                     self.number_of_outputs * self.number_of_clauses)
        blocks = min(max(16, -(-domain // int(self.block[0]))), max_blocks)
        return (blocks, 1, 1)

    def _init(self, graphs):
        """Compute dimensions, compile kernels, allocate GPU memory."""
        _require_cuda()

        if self.bits < 8:
            warnings.warn("bits < 8: sparse-clause literal counting uses the "
                          "top TA bit; use bits >= 8 (default 8).", stacklevel=2)
        if self.bits > 32:
            raise ValueError("bits > 32 unsupported (bit-parallel TA state chunks)")
        self.number_of_state_bits = int(self.bits)

        # clause hypervectors (message alphabet) - reference tm.py:94-106
        if self.one_hot:
            # one-hot: message alphabet = clauses x edge types (reference tm.py:416-418)
            n_edge_types = max(1, len(graphs.edge_type_id))
            self.message_size = self.number_of_clauses * n_edge_types
            self.message_bits = 1
            self.hypervectors = np.zeros((self.number_of_clauses, 1), dtype=np.uint32)
            for i in range(self.number_of_clauses):
                self.hypervectors[i, 0] = i * n_edge_types
        elif self.double_hashing:
            from sympy import prevprime
            self.message_bits = 2
            self.hypervectors = np.zeros((self.number_of_clauses, 2), dtype=np.uint32)
            prime = prevprime(self.message_size)
            for i in range(self.number_of_clauses):
                self.hypervectors[i, 0] = i % self.message_size
                self.hypervectors[i, 1] = prime - (i % prime)
        else:
            indexes = np.arange(self.message_size, dtype=np.uint32)
            self.hypervectors = np.zeros((self.number_of_clauses, self.message_bits),
                                         dtype=np.uint32)
            rs = np.random.RandomState(self.seed)
            for i in range(self.number_of_clauses):
                self.hypervectors[i, :] = rs.choice(indexes, size=self.message_bits,
                                                    replace=False)

        self.number_of_features = graphs.hypervector_size
        self.number_of_literals = self.number_of_features * 2
        self.number_of_ta_chunks = (self.number_of_literals - 1) // 32 + 1
        self.number_of_message_features = self.message_size
        self.number_of_message_literals = self.message_size * 2
        self.number_of_message_chunks = (self.number_of_message_literals - 1) // 32 + 1
        self.number_of_clause_chunks = (self.number_of_clauses - 1) // 32 + 1
        if self.max_included_literals is None:
            self.max_included_literals = self.number_of_literals
        self.max_number_of_graph_nodes = int(graphs.max_number_of_graph_nodes)

        self._init_gpu_kernels()
        self.allocate_gpu_memory()
        self.initialized = True

    def _init_gpu_kernels(self):
        from pycuda.compiler import SourceModule
        # curand state pool slots (see _resolve_grid): kernels guard
        # state[index] with NSTATE so an over-wide grid cannot read past it.
        self._nstate = int(self._get_rng().state_slots)
        parameters = """
#define CLASSES %d
#define CLAUSES %d
#define LITERALS %d
#define STATE_BITS %d
#define BOOST_TRUE_POSITIVE_FEEDBACK %d
#define THRESHOLD %d
#define Q %f
#define MAX_INCLUDED_LITERALS %d
#define NEGATIVE_CLAUSES %d
#define MAX_NODES %d
#define MESSAGE_SIZE %d
#define MESSAGE_BITS %d
#define S_NORM %f
#define NSTATE %d
""" % (
            self.number_of_outputs,
            self.number_of_clauses,
            self.number_of_literals,
            self.number_of_state_bits,
            self.boost_true_positive_feedback,
            self.T,
            self.q,
            self.max_included_literals,
            self.negative_clauses,
            self.max_number_of_graph_nodes,
            self.message_size,
            self.message_bits,
            self.s_norm,
            self._nstate,
        )
        # per-instance compiled module parameters (SourceModule is created
        # fresh per GraphTM: a CLAUSES change always re-JITs - asserted in
        # test_capacity_stress.test_gpu_module_rejit_on_clauses_change)
        self._kernel_parameters = parameters
        grid = self._resolve_grid()
        self.grid = grid
        block = tuple(self.block)

        mod_prepare = SourceModule(parameters + code_header + code_prepare, no_extern_c=True)
        self.prepare = mod_prepare.get_function("prepare")
        self.prepare_message_ta_state = mod_prepare.get_function("prepare_message_ta_state")

        mod_update = SourceModule(parameters + code_header + code_update, no_extern_c=True)
        self.update = mod_update.get_function("update")
        self.update.prepare("PfPiiPPPP")
        self.update_message = mod_update.get_function("update_message")
        self.update_message.prepare("PfPiPPPP")

        mod_evaluate = SourceModule(parameters + code_header + code_evaluate, no_extern_c=True)
        self.evaluate = mod_evaluate.get_function("evaluate")
        self.evaluate.prepare("PPiP")
        self.select_clause_node = mod_evaluate.get_function("select_clause_node")
        self.select_clause_node.prepare("PPiP")
        self.select_clause_updates = mod_evaluate.get_function("select_clause_updates")
        self.select_clause_updates.prepare("PPPPiPP")
        self.calculate_messages = mod_evaluate.get_function("calculate_messages")
        self.calculate_messages.prepare("PPiiiPPP")
        self.calculate_messages_conditional = mod_evaluate.get_function("calculate_messages_conditional")
        self.calculate_messages_conditional.prepare("PPiiiPPPP")
        self.prepare_messages = mod_evaluate.get_function("prepare_messages")
        self.prepare_messages.prepare("iP")
        self.exchange_messages = mod_evaluate.get_function("exchange_messages")
        self.exchange_messages.prepare("iPPiiPPP")
        self.encode_messages = mod_evaluate.get_function("encode_messages")
        self.encode_messages.prepare("iPP")
        self.regression_evaluate = mod_evaluate.get_function("regression_evaluate")
        self.regression_evaluate.prepare("PPiPi")
        self.regression_select_updates = mod_evaluate.get_function("regression_select_updates")
        self.regression_select_updates.prepare("PPPPiPPPPi")
        self.prepare_regression = mod_prepare.get_function("prepare_regression")
        self.prepare_regression.prepare("PPP")

        mod_transform = SourceModule(parameters + code_header + code_transform, no_extern_c=True)
        self.transform_gpu = mod_transform.get_function("transform")
        self.transform_gpu.prepare("PiP")

        mod_clauses = SourceModule(parameters + code_header + code_clauses, no_extern_c=True)
        self.get_ta_states_gpu = mod_clauses.get_function("get_ta_states")
        self.get_ta_states_gpu.prepare("PiiP")
        self.get_hyperliterals_gpu = mod_clauses.get_function("get_hyperliterals")
        self.get_hyperliterals_gpu.prepare("PiiP")
        self._grid_block = (grid, block)

    def allocate_gpu_memory(self):
        import pycuda.driver as cuda
        n, m, b = self.number_of_clauses, self.number_of_ta_chunks, self.number_of_state_bits
        self.ta_state_gpu = cuda.mem_alloc(n * m * b * 4)
        self.message_ta_state_gpu = [
            cuda.mem_alloc(n * self.number_of_message_chunks * b * 4)
            for _ in range(self.depth - 1)
        ]
        self.clause_weights_gpu = cuda.mem_alloc(self.number_of_outputs * n * 4)
        # regression: class_sum buffer = [n_outputs vote ints | clause-chunk extras]
        extra = (self.number_of_clauses // 32 + 1) if self.task == "regression" else 0
        self.class_sum_gpu = cuda.mem_alloc((self.number_of_outputs + extra) * 4)
        self.clause_node_gpu = cuda.mem_alloc(n * 4)
        self.number_of_include_actions = cuda.mem_alloc(n * 4)
        self.hypervectors_gpu = cuda.mem_alloc(self.hypervectors.nbytes)
        cuda.memcpy_htod(self.hypervectors_gpu, self.hypervectors)
        if self.task == "regression":
            # per-output vote clip bounds (RTM: T - tau_j; legacy mean: T)
            self.reg_clip_gpu = cuda.mem_alloc(self.number_of_outputs * 4)
            self._rtm_cpb = (self.number_of_clauses // self.number_of_outputs
                             if self.reg_mode == "rtm" else self.number_of_clauses)

    def _init_fit(self, graphs, encoded_Y, incremental):
        import pycuda.driver as cuda
        reg_head = (self.task == "regression" and self.reg_mode in ("rtm", "mean", "median"))
        if not self.initialized:
            self._init(graphs)
            if reg_head:
                self.prepare_regression(self._get_rng().state, self.ta_state_gpu,
                                        self.clause_weights_gpu,
                                        grid=self.grid, block=self.block)
                cuda.memcpy_htod(self.reg_clip_gpu, self._reg_clips)
                cuda.memcpy_htod(self.class_sum_gpu,
                                 np.zeros(self.number_of_outputs, dtype=np.int32))
            else:
                self.prepare(self._get_rng().state, self.ta_state_gpu,
                             self.clause_weights_gpu, self.class_sum_gpu,
                             grid=self.grid, block=self.block)
            for depth in range(self.depth - 1):
                self.prepare_message_ta_state(self.message_ta_state_gpu[depth],
                                              grid=self.grid, block=self.block)
            cuda.Context.synchronize()
        elif incremental is False:
            prep = self.prepare_regression if reg_head else self.prepare
            if reg_head:
                prep(self._get_rng().state, self.ta_state_gpu,
                     self.clause_weights_gpu, grid=self.grid, block=self.block)
                cuda.memcpy_htod(self.reg_clip_gpu, self._reg_clips)
                cuda.memcpy_htod(self.class_sum_gpu,
                                 np.zeros(self.number_of_outputs, dtype=np.int32))
            else:
                prep(self._get_rng().state, self.ta_state_gpu,
                     self.clause_weights_gpu, self.class_sum_gpu,
                     grid=self.grid, block=self.block)
            cuda.Context.synchronize()

        if not np.array_equal(self.graphs_signature_train, graphs.signature):
            self.graphs_signature_train = graphs.signature
            self.encoded_X_train_gpu = cuda.mem_alloc(graphs.X.nbytes)
            cuda.memcpy_htod(self.encoded_X_train_gpu, graphs.X)
            nchunk = graphs.max_number_of_graph_node_chunks
            self.current_clause_node_output_train_gpu = cuda.mem_alloc(
                int(self.number_of_clauses * nchunk) * 4)
            self.next_clause_node_output_train_gpu = cuda.mem_alloc(
                int(self.number_of_clauses * nchunk) * 4)
            self.clause_X_int_train_gpu = cuda.mem_alloc(
                int(graphs.max_number_of_graph_nodes * self.number_of_message_literals) * 4)
            self.clause_X_train_gpu = [
                cuda.mem_alloc(int(graphs.max_number_of_graph_nodes *
                                   self.number_of_message_chunks) * 4)
                for _ in range(self.depth - 1)
            ]
            self.node_type_train_gpu = cuda.mem_alloc(graphs.node_type.nbytes)
            cuda.memcpy_htod(self.node_type_train_gpu, graphs.node_type)
            self.number_of_graph_node_edges_train_gpu = cuda.mem_alloc(
                graphs.number_of_graph_node_edges.nbytes)
            cuda.memcpy_htod(self.number_of_graph_node_edges_train_gpu,
                             graphs.number_of_graph_node_edges)
            if graphs.edge.nbytes > 0:
                self.edge_train_gpu = cuda.mem_alloc(graphs.edge.nbytes)
                cuda.memcpy_htod(self.edge_train_gpu, graphs.edge)
            else:
                self.edge_train_gpu = cuda.mem_alloc(1)
            self.class_clause_update_gpu = cuda.mem_alloc(
                int(self.number_of_outputs * self.number_of_clauses) * 4)

        if not np.array_equal(self.encoded_Y, encoded_Y):
            self.encoded_Y = encoded_Y
            self.encoded_Y_gpu = cuda.mem_alloc(encoded_Y.nbytes)
            cuda.memcpy_htod(self.encoded_Y_gpu, encoded_Y)

    def _score_init(self, graphs):
        import pycuda.driver as cuda
        if not self.initialized:
            raise RuntimeError("Model not trained (call fit() first).")
        if not np.array_equal(self.graphs_signature_test, graphs.signature):
            self.graphs_signature_test = graphs.signature
            self.encoded_X_test_gpu = cuda.mem_alloc(graphs.X.nbytes)
            cuda.memcpy_htod(self.encoded_X_test_gpu, graphs.X)
            # kernels index these buffers with the COMPILE-TIME stride
            # NODE_CHUNKS = (train max nodes - 1)//32 + 1; size for the
            # larger of train/test node counts to stay in bounds.
            max_nodes = max(int(self.max_number_of_graph_nodes),
                            int(graphs.max_number_of_graph_nodes))
            nchunk = (max_nodes - 1) // 32 + 1
            self.current_clause_node_output_test_gpu = cuda.mem_alloc(
                int(self.number_of_clauses * nchunk) * 4)
            self.next_clause_node_output_test_gpu = cuda.mem_alloc(
                int(self.number_of_clauses * nchunk) * 4)
            self.clause_X_int_test_gpu = cuda.mem_alloc(
                int(max_nodes * self.number_of_message_literals) * 4)
            self.clause_X_test_gpu = [
                cuda.mem_alloc(int(max_nodes *
                                   self.number_of_message_chunks) * 4)
                for _ in range(self.depth - 1)
            ]
            self.node_type_test_gpu = cuda.mem_alloc(graphs.node_type.nbytes)
            cuda.memcpy_htod(self.node_type_test_gpu, graphs.node_type)
            self.number_of_graph_node_edges_test_gpu = cuda.mem_alloc(
                graphs.number_of_graph_node_edges.nbytes)
            cuda.memcpy_htod(self.number_of_graph_node_edges_test_gpu,
                             graphs.number_of_graph_node_edges)
            if graphs.edge.nbytes > 0:
                self.edge_test_gpu = cuda.mem_alloc(graphs.edge.nbytes)
                cuda.memcpy_htod(self.edge_test_gpu, graphs.edge)
            else:
                self.edge_test_gpu = cuda.mem_alloc(1)

    def _evaluate(self, graphs, e, bufs):
        """Forward pass over one graph (reference tm.py:563-662)."""
        import pycuda.driver as cuda
        (current_clause_node_output, next_clause_node_output, clause_X_int,
         clause_X, encoded_X, node_type, n_edges, edge) = bufs
        class_sum = np.zeros(self.number_of_outputs).astype(np.int32)
        cuda.memcpy_htod(self.class_sum_gpu, class_sum)

        number_of_graph_nodes = np.int32(graphs.number_of_graph_nodes[e])
        node_index = np.int32(graphs.node_index[e])
        edge_index = np.int32(graphs.edge_index[graphs.node_index[e]])

        self.calculate_messages.prepared_call(
            self.grid, self.block, self.ta_state_gpu, node_type,
            np.int32(graphs.number_of_node_types()), number_of_graph_nodes,
            node_index, current_clause_node_output,
            self.number_of_include_actions, encoded_X)
        cuda.Context.synchronize()

        for depth in range(self.depth - 1):
            self.prepare_messages.prepared_call(
                self.grid, self.block, number_of_graph_nodes, clause_X_int)
            cuda.Context.synchronize()
            self.exchange_messages.prepared_call(
                self.grid, self.block, number_of_graph_nodes,
                self.hypervectors_gpu, current_clause_node_output,
                node_index, edge_index, n_edges, edge, clause_X_int)
            cuda.Context.synchronize()
            self.encode_messages.prepared_call(
                self.grid, self.block, number_of_graph_nodes,
                clause_X_int, clause_X[depth])
            cuda.Context.synchronize()
            self.calculate_messages_conditional.prepared_call(
                self.grid, self.block, self.message_ta_state_gpu[depth],
                node_type, np.int32(graphs.number_of_node_types()),
                number_of_graph_nodes, node_index, current_clause_node_output,
                next_clause_node_output, self.number_of_include_actions,
                clause_X[depth])
            cuda.Context.synchronize()
            tmp = current_clause_node_output
            current_clause_node_output = next_clause_node_output
            next_clause_node_output = tmp

        if self._reg_forward:
            # RTM threshold banks: sum clause votes into the clause's OWN
            # bank output (reference `evaluate` routes every clause to every
            # output, which would replicate each vote K times).
            self.regression_evaluate.prepared_call(
                self.grid, self.block, current_clause_node_output,
                self.clause_weights_gpu, number_of_graph_nodes,
                self.class_sum_gpu, np.int32(self._rtm_cpb))
        else:
            self.evaluate.prepared_call(
                self.grid, self.block, current_clause_node_output,
                self.clause_weights_gpu, number_of_graph_nodes, self.class_sum_gpu)
        cuda.Context.synchronize()
        return current_clause_node_output

    def _fit(self, graphs, encoded_Y, epochs, incremental):
        import pycuda.driver as cuda
        self._init_fit(graphs, encoded_Y, incremental)
        rng = self._get_rng()
        reg = self.task == "regression" and self.reg_mode != "bins"
        train_bufs = (self.current_clause_node_output_train_gpu,
                      self.next_clause_node_output_train_gpu,
                      self.clause_X_int_train_gpu, self.clause_X_train_gpu,
                      self.encoded_X_train_gpu, self.node_type_train_gpu,
                      self.number_of_graph_node_edges_train_gpu,
                      self.edge_train_gpu)
        class_sum = np.zeros(self.number_of_outputs).astype(np.int32)
        n_graphs = graphs.number_of_graphs
        for epoch in range(epochs):
            t0 = time.time()
            # Epoch shuffle (pyTsetlinMachine regression trains sequentially;
            # shuffling per epoch is standard TM practice and avoids ordering
            # artefacts in the vote-sum head).
            order = np.arange(n_graphs)
            np.random.RandomState(self.seed + epoch).shuffle(order)
            for e in order:
                e = int(e)
                class_sum[:] = 0
                cuda.memcpy_htod(self.class_sum_gpu, class_sum)
                current = self._evaluate(graphs, e, train_bufs)
                self.select_clause_node.prepared_call(
                    self.grid, self.block, rng.state, current,
                    np.int32(graphs.number_of_graph_nodes[e]), self.clause_node_gpu)
                cuda.Context.synchronize()
                if reg:
                    self.regression_select_updates.prepared_call(
                        self.grid, self.block, rng.state,
                        self.clause_weights_gpu, self.class_sum_gpu,
                        self.encoded_Y_gpu, np.int32(e),
                        self.clause_node_gpu,
                        self.class_clause_update_gpu,
                        self.reg_clip_gpu,
                        self.number_of_include_actions,
                        np.int32(self._rtm_cpb))
                else:
                    self.select_clause_updates.prepared_call(
                        self.grid, self.block, rng.state, self.clause_weights_gpu,
                        self.class_sum_gpu, self.encoded_Y_gpu, np.int32(e),
                        self.clause_node_gpu, self.class_clause_update_gpu)
                cuda.Context.synchronize()
                self.update.prepared_call(
                    self.grid, self.block, rng.state, np.float32(self.s[0]),
                    self.ta_state_gpu, np.int32(graphs.number_of_graph_nodes[e]),
                    np.int32(graphs.node_index[e]), self.clause_node_gpu,
                    self.number_of_include_actions, self.encoded_X_train_gpu,
                    self.class_clause_update_gpu)
                cuda.Context.synchronize()
                for depth in range(self.depth - 1):
                    self.update_message.prepared_call(
                        self.grid, self.block, rng.state,
                        np.float32(self.s[depth + 1]),
                        self.message_ta_state_gpu[depth],
                        np.int32(graphs.number_of_graph_nodes[e]),
                        self.clause_node_gpu, self.number_of_include_actions,
                        self.clause_X_train_gpu[depth],
                        self.class_clause_update_gpu)
                    cuda.Context.synchronize()
            self._log(f"[graph_tm_single] epoch {epoch+1}/{epochs} "
                      f"fit {time.time()-t0:.2f}s ({n_graphs} graphs)")
        self.ta_state = np.array([])
        self.clause_weights = np.array([])

    def _score(self, graphs):
        import pycuda.driver as cuda
        self._score_init(graphs)
        test_bufs = (self.current_clause_node_output_test_gpu,
                     self.next_clause_node_output_test_gpu,
                     self.clause_X_int_test_gpu, self.clause_X_test_gpu,
                     self.encoded_X_test_gpu, self.node_type_test_gpu,
                     self.number_of_graph_node_edges_test_gpu,
                     self.edge_test_gpu)
        class_sum = np.zeros((graphs.number_of_graphs, self.number_of_outputs),
                             dtype=np.int32)
        for e in range(graphs.number_of_graphs):
            cuda.memcpy_htod(self.class_sum_gpu, class_sum[e, :])
            self._evaluate(graphs, e, test_bufs)
            cuda.memcpy_dtoh(class_sum[e, :], self.class_sum_gpu)
        return class_sum

    # -- public API ---------------------------------------------------------

    def fit(self, graphs, y, epochs=None, incremental=False, vocab=None):
        """Fit on graphs + labels. ``epochs`` defaults to the ctor value."""
        _require_cuda()
        epochs = self.epochs if epochs is None else int(epochs)
        g = _coerce_graphs(graphs, vocab=vocab,
                           hypervector_size=self.hypervector_size,
                           hypervector_bits=self.hypervector_bits,
                           one_hot_encoding=self.one_hot, seed=self.seed,
                           features=self.features)
        self._train_graphs = g
        y = np.asarray(y).ravel()
        if y.shape[0] != g.number_of_graphs:
            # unparseable SMILES are dropped by the encoder; keep labels of
            # the parseable rows in the same order
            from rdkit import Chem
            mask = [not isinstance(x, str) or Chem.MolFromSmiles(x) is not None
                    for x in graphs]
            y = y[np.array(mask, dtype=bool)]
        assert y.shape[0] == g.number_of_graphs, \
            f"labels {y.shape[0]} vs graphs {g.number_of_graphs}"

        if self.task == "classification":
            Y = y.astype(np.int32)
            assert np.all(Y >= 0), "classification labels must be >= 0"
            self.number_of_outputs = int(np.max(Y) + 1)
            self.min_y = None
            self.max_y = None
            self._reg_forward = False
            encoded_Y = np.empty((Y.shape[0], self.number_of_outputs), dtype=np.int32)
            for i in range(self.number_of_outputs):
                encoded_Y[:, i] = np.where(Y == i, self.T, -self.T)
        else:
            yf = y.astype(np.float64)
            assert np.all(np.isfinite(yf)), "regression labels must be finite"
            self.min_y, self.max_y = float(np.min(yf)), float(np.max(yf))
            if self.reg_mode == "bins":
                # K quantile-bin multi-output binary classifiers in ONE fit
                # (reference MultiOutputGraphTsetlinMachine encoding:
                # Y (n, K) binary -> +/-T, tm.py:1007).
                qs = np.linspace(0.0, 1.0, self.n_bins + 1)[1:-1]
                self._bin_edges = np.quantile(yf, qs)
                self._bin_edges = np.unique(self._bin_edges)
                self.n_bins = len(self._bin_edges)
                edges = np.concatenate([[self.min_y], self._bin_edges, [self.max_y]])
                mids = 0.5 * (edges[:-1] + edges[1:])
                self._bin_mids = mids
                Y_bin = (yf[:, None] >= self._bin_edges[None, :]).astype(np.int32)
                self.number_of_outputs = self.n_bins
                encoded_Y = np.where(Y_bin == 1, self.T, -self.T).astype(np.int32)
                self._reg_forward = False
            elif self.reg_mode == "rtm":
                # Faithful RTM threshold decomposition: output j target
                # (y_scaled - tau_j)^+, clip bound T - tau_j, clause bank j.
                K = self.n_thresholds
                y_scaled = _scale_y(yf, self.min_y, self.max_y, self.T)
                self._rtm_taus = build_threshold_grid(self.T, K)
                self._reg_clips = (self.T - self._rtm_taus).astype(np.int32)
                self.number_of_outputs = K
                self._rtm_cpb = max(1, self.number_of_clauses // K)
                encoded_Y = build_hinge_targets(y_scaled, self._rtm_taus)
                self._reg_forward = True
            else:
                self.number_of_outputs = 1
                self._rtm_taus = np.zeros(1, dtype=np.int32)
                self._reg_clips = np.array([self.T], dtype=np.int32)
                self._rtm_cpb = self.number_of_clauses
                y_scaled = _scale_y(yf, self.min_y, self.max_y, self.T)
                encoded_Y = y_scaled.reshape(-1, 1).astype(np.int32)
                self._reg_forward = True

        self.graphs_signature_train = np.array([])
        self.graphs_signature_test = np.array([])
        self.encoded_Y = np.array([])
        self.ta_state = np.array([])
        self.clause_weights = np.array([])

        t0 = time.time()
        self._fit(g, encoded_Y, epochs, incremental)
        self._timings["fit_s"] += time.time() - t0
        if self.task == "regression" and self.reg_mode in ("median", "rtm"):
            # Fit-time calibration set for the quantile mapping: the model's
            # composite votes on the TRAINING graphs paired with training y
            # (empirical CDF / rank matching -> predict the training-label
            # quantile at the vote's rank; "median" of the y-bin at that rank).
            self._train_y = yf.copy()
            self._train_medvotes = (self._rtm_composite(self._score(g))
                                    if self.reg_mode == "rtm"
                                    else self._median_votes(g))
            if self.reg_mode == "rtm":
                self._train_comp = self._train_medvotes
                # Shrinkage: rank-calibrated predictions span the full label
                # distribution, which is MAE-optimal ONLY if the vote ranks
                # are perfect. With train-set rank correlation rho (spearman
                # of composite vs y, TRAIN labels only), the MAE-optimal map
                # shrinks toward the training median: y_hat = med + a*(f-med),
                # a ~ rho (joint-Gaussian optimum; a=1 -> 1.41x baseline
                # amplification at rho=1... a=rho yields ~sqrt(1-rho^2) x base).
                from scipy.stats import spearmanr
                rho = spearmanr(self._train_comp, self._train_y).statistic
                self._rtm_shrink = float(np.clip(rho, 0.0, 1.0))
                self._y_med = float(np.median(self._train_y))
        return self

    def score(self, graphs):
        """Per-class clause-vote sums, shape (n_graphs, n_outputs)."""
        _require_cuda()
        g = _coerce_graphs(graphs, init_with=self._train_graphs, features=self.features)
        t0 = time.time()
        out = self._score(g)
        self._timings["predict_s"] += time.time() - t0
        return out

    def predict(self, graphs):
        """Classification: argmax class label. Regression: inverse-scaled value."""
        _require_cuda()
        if self.task == "classification":
            return np.argmax(self.score(graphs), axis=1)
        return self.predict_value(graphs)

    def predict_value(self, graphs):
        """Regression: predicted continuous values (identity for classifier)."""
        _require_cuda()
        if self.task == "classification":
            return self.score(graphs)
        if self.reg_mode == "bins":
            return self._bins_to_value(self.score(graphs))
        if self.reg_mode == "rtm":
            return self._rtm_to_value(self.score(graphs))
        if self.reg_mode == "median":
            g = _coerce_graphs(graphs, init_with=self._train_graphs, features=self.features)
            return self._calibrate_median(self._median_votes(g))
        return self._vote_to_value(self._score(_coerce_graphs(graphs, init_with=self._train_graphs, features=self.features))[:, 0])

    def _bins_to_value(self, scores):
        """Multi-output bin margins -> expected label value (mean) via the
        estimated CDF. p_k = P(y >= edge_k) from a logistic squash of the
        per-output vote margin (same transform as the classification driver);
        enforce monotonicity (isotonic by sorting) and integrate the step CDF
        over bin midpoints. Median head: 0.5-quantile by interpolation."""
        margins = np.asarray(scores, dtype=np.float64)  # (n, n_bins)
        p = 1.0 / (1.0 + np.exp(-margins / 8.0))        # P(y >= edge_k)
        p = np.flip(np.sort(p, axis=1), axis=1)         # enforce decreasing
        ones = np.ones((p.shape[0], 1))
        zeros = np.zeros((p.shape[0], 1))
        p_full = np.concatenate([ones, p, zeros], axis=1)  # P(y >= e), e = [min, edges, max]
        pmass = p_full[:, :-1] - p_full[:, 1:]             # P(edge_{k-1} <= y < edge_k)
        yhat = pmass @ self._bin_mids
        self._last_p_full = p_full
        return yhat

    def _bins_median(self):
        edges = np.concatenate([[self.min_y], self._bin_edges, [self.max_y]])
        p = self._last_p_full
        # first bin where cumulative-from-top P(y >= edge) <= 0.5 -> interpolate
        idx = np.argmax(p <= 0.5, axis=1)
        lo = edges[np.minimum(idx, len(edges) - 1)]
        hi = edges[np.minimum(idx + 1, len(edges) - 1)]
        p0 = np.take_along_axis(p, idx[:, None], 1).ravel()
        p1 = np.take_along_axis(p, np.minimum(idx + 1, p.shape[1] - 1)[:, None], 1).ravel()
        frac = np.where(p0 > p1, (p0 - 0.5) / np.maximum(p0 - p1, 1e-9), 0.0)
        return lo + frac * (hi - lo)

    def _median_votes(self, graphs):
        """Per-graph vote sums used by the 'median' (quantile-calibrated) head.

        The clamped vote SUM saturates near the middle of label space (mean-
        collapse) because every graph fires the generic high-weight clauses.
        The sum's RANK across graphs carries the signal, so the 'median' head
        maps each graph's vote sum to the empirical-quantile (median of the
        training y values at that rank) of the training labels.
        """
        return self._score(graphs)[:, 0].astype(np.float64)

    def _calibrate_median(self, v):
        """Map median votes to label space by empirical quantile matching
        against the (median votes, y) pairs recorded on the training set."""
        tv = np.asarray(self._train_medvotes, dtype=np.float64)
        ty = np.asarray(self._train_y, dtype=np.float64)
        order = np.argsort(tv)
        tv, ty = tv[order], ty[order]
        pos = np.searchsorted(tv, v, side="left")
        pct = (pos + 0.5) / len(tv)
        return np.quantile(ty, np.clip(pct, 0.0, 1.0))

    def _vote_to_value(self, votes):
        votes = np.minimum(np.asarray(votes, dtype=np.float64), float(self.T))
        return self.min_y + votes * (self.max_y - self.min_y) / float(self.T)

    def _rtm_composite(self, scores):
        """RTM readout in SCALED units: mean_j (clip(score_j, 0, T-tau_j) + tau_j).

        A perfect score_j = (y - tau_j)^+ gives mean_j y for every j; the
        clip keeps each output within its reachable range (low-y samples get
        low scores across all thresholds, high-y large scores at low
        thresholds — no vote floor)."""
        return rtm_composite(scores, self._rtm_taus, self._reg_clips)

    def _rtm_to_value(self, scores):
        """Composite -> label space. If fit-time training composites are
        available, quantile-calibrate (empirical rank matching), which
        corrects the systematic vote-sum bias of TM sampling; otherwise the
        exact monotone inverse of g(y) = mean_j (y - tau_j)^+ plus a linear
        scale back to label units."""
        comp = self._rtm_composite(scores)
        if (self.rtm_calibrate and getattr(self, "_train_comp", None) is not None
                and len(self._train_comp) >= 8):
            f = self._calibrate_median(comp)
            a = getattr(self, "_rtm_shrink", 1.0)
            med = getattr(self, "_y_med", float(np.median(self._train_y)))
            return med + a * (f - med)
        y_scaled = rtm_inverse(comp, self.T, self._rtm_taus)
        return self.min_y + y_scaled * (self.max_y - self.min_y) / float(self.T)

    def transform(self, graphs):
        """Clause outputs (n_graphs, n_clauses) binary + class sums."""
        _require_cuda()
        import pycuda.driver as cuda
        g = _coerce_graphs(graphs, init_with=self._train_graphs, features=self.features)
        self._score_init(g)
        test_bufs = (self.current_clause_node_output_test_gpu,
                     self.next_clause_node_output_test_gpu,
                     self.clause_X_int_test_gpu, self.clause_X_test_gpu,
                     self.encoded_X_test_gpu, self.node_type_test_gpu,
                     self.number_of_graph_node_edges_test_gpu,
                     self.edge_test_gpu)
        class_sum = np.zeros((g.number_of_graphs, self.number_of_outputs), dtype=np.int32)
        transformed_X = np.zeros((g.number_of_graphs, self.number_of_clauses), dtype=np.int32)
        for e in range(g.number_of_graphs):
            cuda.memcpy_htod(self.class_sum_gpu, class_sum[e, :])
            current = self._evaluate(g, e, test_bufs)
            sample_gpu = _cuda_probe.mem_alloc(self.number_of_clauses * 4)
            self.transform_gpu.prepared_call(
                self.grid, self.block, current,
                np.int32(g.number_of_graph_nodes[e]), sample_gpu)
            cuda.memcpy_dtoh(class_sum[e, :], self.class_sum_gpu)
            cuda.memcpy_dtoh(transformed_X[e, :], sample_gpu)
        return transformed_X, class_sum

    def transform_clauses(self, graphs, votes=False):
        """Per-graph BINARY clause-firing matrix, int8 (n_graphs, n_clauses).

        Same forward pass as ``score``/``transform`` (full message-passing
        depth): for each graph the final ``clause_node_output`` bitset is
        materialised per clause by the reference ``transform`` kernel (a
        clause FIRES if it matches any node of the graph). Unlike
        ``transform`` this writes all rows into ONE persistent GPU buffer
        (row pointer offset, no per-graph alloc) and does a single DtoH
        transfer - a full train split (3.4k graphs x 2k clauses) costs
        ~27 MB GPU + ~0.5 s.

        ``votes=True`` also returns the (n_graphs, n_outputs) vote sums
        (per-class for classification; per RTM threshold bank for
        reg_mode='rtm'), needed by the two-stage count features.
        """
        _require_cuda()
        import pycuda.driver as cuda
        g = _coerce_graphs(graphs, init_with=self._train_graphs, features=self.features)
        self._score_init(g)
        test_bufs = (self.current_clause_node_output_test_gpu,
                     self.next_clause_node_output_test_gpu,
                     self.clause_X_int_test_gpu, self.clause_X_test_gpu,
                     self.encoded_X_test_gpu, self.node_type_test_gpu,
                     self.number_of_graph_node_edges_test_gpu,
                     self.edge_test_gpu)
        n, C = g.number_of_graphs, self.number_of_clauses
        firing_gpu = cuda.mem_alloc(n * C * 4)
        base_ptr = int(firing_gpu)
        firing = np.zeros((n, C), dtype=np.int32)
        class_sum = np.zeros((n, self.number_of_outputs), dtype=np.int32)
        zeros = np.zeros(self.number_of_outputs, dtype=np.int32)
        t0 = time.time()
        for e in range(n):
            cuda.memcpy_htod(self.class_sum_gpu, zeros)
            current = self._evaluate(g, e, test_bufs)
            # 'P' accepts a raw device pointer: persistent buffer + row offset
            self.transform_gpu.prepared_call(
                self.grid, self.block, current,
                np.int32(g.number_of_graph_nodes[e]),
                base_ptr + e * C * 4)
            if votes:
                cuda.memcpy_dtoh(class_sum[e, :], self.class_sum_gpu)
        cuda.Context.synchronize()
        cuda.memcpy_dtoh(firing, firing_gpu)
        firing_gpu.free()
        self._timings["predict_s"] += time.time() - t0
        firing8 = firing.astype(np.int8)
        return (firing8, class_sum) if votes else firing8

    def clause_bank_counts(self, firing):
        """RTM per-bank firing counts from a clause-firing matrix.

        Clause l belongs to threshold bank ``l // clauses_per_bank``
        (regression_kernels_rtm.cuh; tail clauses clamp to the last bank).
        Returns (n_graphs, n_thresholds) int counts; empty for
        non-rtm models.
        """
        if self.task != "regression" or self.reg_mode != "rtm":
            return np.zeros((firing.shape[0], 0), dtype=np.int32)
        cpb = int(self._rtm_cpb)
        banks = np.minimum(np.arange(self.number_of_clauses) // cpb,
                           self.number_of_outputs - 1)
        counts = np.zeros((firing.shape[0], self.number_of_outputs),
                          dtype=np.int32)
        for j in range(self.number_of_outputs):
            sel = banks == j
            if sel.any():
                counts[:, j] = firing[:, sel].sum(axis=1)
        return counts

    def get_weights(self):
        import pycuda.driver as cuda
        w = np.empty(self.number_of_outputs * self.number_of_clauses, dtype=np.int32)
        cuda.memcpy_dtoh(w, self.clause_weights_gpu)
        return w.reshape((self.number_of_outputs, self.number_of_clauses))

    def set_weights(self, weights):
        import pycuda.driver as cuda
        w = np.asarray(weights, dtype=np.int32).ravel()
        cuda.memcpy_htod(self.clause_weights_gpu, w)

    def get_clause_literals(self, symbol_hv):
        """Decode hypervector clauses to per-symbol counts (reference tm.py:213)."""
        hv_clauses = self.get_hyperliterals(0)
        clause_literals = np.zeros((self.number_of_clauses, 2 * symbol_hv.shape[0]))
        expanded_sym = np.zeros((self.number_of_literals // 2, symbol_hv.shape[0]),
                                dtype=np.uint8)
        for sym_id in range(symbol_hv.shape[0]):
            expanded_sym[symbol_hv[sym_id].ravel(), sym_id] = 1
        clause_literals[:, :symbol_hv.shape[0]] = (
            hv_clauses[:, :self.number_of_literals // 2] @ expanded_sym)
        clause_literals[:, symbol_hv.shape[0]:] = (
            hv_clauses[:, self.number_of_literals // 2:] @ expanded_sym)
        return clause_literals

    def get_hyperliterals(self, depth):
        import pycuda.driver as cuda
        if depth == 0:
            literals_gpu = cuda.mem_alloc(self.number_of_clauses * self.number_of_literals * 4)
            self.get_hyperliterals_gpu(self.ta_state_gpu,
                                       np.int32(self.number_of_ta_chunks),
                                       np.int32(self.number_of_literals),
                                       literals_gpu, grid=self.grid, block=self.block)
            out = np.empty(self.number_of_clauses * self.number_of_literals, dtype=np.uint32)
            cuda.memcpy_dtoh(out, literals_gpu)
            return out.reshape((self.number_of_clauses, self.number_of_literals))
        literals_gpu = cuda.mem_alloc(self.number_of_clauses * self.number_of_message_literals * 4)
        self.get_hyperliterals_gpu(self.message_ta_state_gpu[depth - 1],
                                   np.int32(self.number_of_message_chunks),
                                   np.int32(self.number_of_message_literals),
                                   literals_gpu, grid=self.grid, block=self.block)
        out = np.empty(self.number_of_clauses * self.number_of_message_literals, dtype=np.uint32)
        cuda.memcpy_dtoh(out, literals_gpu)
        return out.reshape((self.number_of_clauses, self.number_of_message_literals))

    def save(self, fname):
        import pycuda.driver as cuda
        self.ta_state = np.empty(
            self.number_of_clauses * self.number_of_ta_chunks * self.number_of_state_bits,
            dtype=np.uint32)
        cuda.memcpy_dtoh(self.ta_state, self.ta_state_gpu)
        self.message_ta_state = []
        for depth in range(self.depth - 1):
            a = np.empty(self.number_of_clauses * self.number_of_message_chunks
                         * self.number_of_state_bits, dtype=np.uint32)
            cuda.memcpy_dtoh(a, self.message_ta_state_gpu[depth])
            self.message_ta_state.append(a)
        self.clause_weights = np.empty(
            self.number_of_outputs * self.number_of_clauses, dtype=np.int32)
        cuda.memcpy_dtoh(self.clause_weights, self.clause_weights_gpu)
        state = {
            "ta_state": self.ta_state,
            "message_ta_state": self.message_ta_state,
            "clause_weights": self.clause_weights,
            "hypervectors": self.hypervectors,
            "number_of_outputs": self.number_of_outputs,
            "number_of_literals": self.number_of_literals,
            "number_of_message_literals": self.number_of_message_literals,
            "min_y": self.min_y, "max_y": self.max_y,
            "bin_edges": getattr(self, "_bin_edges", None),
            "bin_mids": getattr(self, "_bin_mids", None),
            "rtm_taus": getattr(self, "_rtm_taus", None),
            "reg_clips": getattr(self, "_reg_clips", None),
            "train_y": getattr(self, "_train_y", None),
            "train_comp": getattr(self, "_train_comp", None),
            "negative_clauses": self.negative_clauses,
            "max_number_of_graph_nodes": self.max_number_of_graph_nodes,
            "params": {k: getattr(self, k) for k in (
                "number_of_clauses", "T", "s", "s_norm", "depth", "epochs",
                "hypervector_size", "hypervector_bits", "bits", "one_hot",
                "message_size", "message_bits", "max_included_literals",
                "task", "reg_mode", "quantile", "n_bins", "n_thresholds",
                "rtm_calibrate", "features",
                "seed", "q", "boost_true_positive_feedback",
                "double_hashing", "grid", "block", "verbose")},
        }
        with open(fname, "wb") as f:
            pickle.dump(state, f)
        return state

    def load(self, fname):
        import pycuda.driver as cuda
        with open(fname, "rb") as f:
            state = pickle.load(f)
        for k, v in state["params"].items():
            setattr(self, k, v)
        if not isinstance(self.s, tuple):
            self.s = (self.s,) * self.depth
        self.ta_state = state["ta_state"]
        self.message_ta_state = state["message_ta_state"]
        self.clause_weights = state["clause_weights"]
        self.hypervectors = state["hypervectors"]
        self.number_of_outputs = state["number_of_outputs"]
        self.number_of_literals = state["number_of_literals"]
        self.number_of_message_literals = state["number_of_message_literals"]
        self.min_y = state["min_y"]
        self.max_y = state["max_y"]
        self._bin_edges = state.get("bin_edges")
        self._bin_mids = state.get("bin_mids")
        if self._bin_edges is not None:
            self.n_bins = len(self._bin_edges)
        self._rtm_taus = state.get("rtm_taus")
        self._reg_clips = state.get("reg_clips")
        self._train_y = state.get("train_y")
        self._train_comp = state.get("train_comp")
        self.features = state["params"].get("features", "basic")
        self._reg_forward = (self.task == "regression"
                             and self.reg_mode in ("rtm", "mean", "median"))
        if self.task == "regression":
            self.number_of_outputs = (self.n_bins if self.reg_mode == "bins"
                                      else (self.n_thresholds
                                           if self.reg_mode == "rtm" else 1))
        self.negative_clauses = state["negative_clauses"]
        self.max_number_of_graph_nodes = state["max_number_of_graph_nodes"]
        self.number_of_features = self.number_of_literals // 2
        self.number_of_ta_chunks = (self.number_of_literals - 1) // 32 + 1
        self.number_of_message_features = self.number_of_message_literals // 2
        self.number_of_message_chunks = (self.number_of_message_literals - 1) // 32 + 1
        self.number_of_clause_chunks = (self.number_of_clauses - 1) // 32 + 1
        self._init_gpu_kernels()
        self.allocate_gpu_memory()
        cuda.memcpy_htod(self.ta_state_gpu, self.ta_state)
        for depth in range(self.depth - 1):
            cuda.memcpy_htod(self.message_ta_state_gpu[depth],
                             self.message_ta_state[depth])
        cuda.memcpy_htod(self.clause_weights_gpu, self.clause_weights)
        self.initialized = True
        self.graphs_signature_train = np.array([])
        self.graphs_signature_test = np.array([])
        self.encoded_Y = np.array([])
        self._train_graphs = None  # caller must re-fit or pass graphs w/ matching vocab
        return self


# ============================================================================
# self-referencing RNG helper
# ============================================================================

def _rng_for(seed):
    """Build (and cache by seed) a module-level curand state generator."""
    _require_cuda()
    if seed not in _RNG_CACHE:
        _RNG_CACHE[seed] = _make_curand_state(seed)
    return _RNG_CACHE[seed]


_RNG_CACHE = {}
