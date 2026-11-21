        // Regression variant of prepare(): clause weights = +1 for every
        // output (RTM threshold banks: one weight column per threshold
        // output); TA states identical to the reference prepare() kernel.
        __global__ void prepare_regression(curandState *state,
                                           unsigned int *global_ta_state,
                                           int *clause_weights)
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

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
