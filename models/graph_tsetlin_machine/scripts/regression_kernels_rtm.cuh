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

