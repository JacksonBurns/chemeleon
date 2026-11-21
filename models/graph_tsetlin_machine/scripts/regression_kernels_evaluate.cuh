
        // =====================================================================
        // Regression head (GraphTM adaptation of pyTsetlinMachine
        // RegressionTsetlinMachine: single set of POSITIVE clause weights,
        // vote sum clamped to T, linear inverse scaling to label space).
        //
        // With CLASSES == 1 the standard evaluate kernel sums the clause
        // weights of firing clauses into class_sum[0] (unclamped); this
        // kernel consumes it:
        //   prediction_error = min(votes, T) - y[example]
        //   > 0 (over-prediction): target_sign -1 -> Type II feedback
        //       (update kernel: inc the Exclude side on the selected true
        //        node; weight decremented here, floor 1).
        //   < 0 (under-prediction): target_sign +1 -> Type I feedback
        //       (update kernel: grow the clause on the selected true node;
        //        weight incremented here).
        // Sampling probability per clause = (prediction_error/T)^2, matching
        // ConvolutionalTsetlinMachine.c tm_update_regression.
        // =====================================================================

        __global__ void regression_select_updates(
            curandState *state,
            int *clause_weights,
            int *class_sum,
            int *y,
            int example,
            int *class_clause_update
        )
        {
            int index = blockIdx.x * blockDim.x + threadIdx.x;
            int stride = blockDim.x * gridDim.x;

            curandState localState = state[index];

            int votes = class_sum[0];
            if (votes > THRESHOLD) {
                votes = THRESHOLD;
            }

            int target = y[example];
            int prediction_error = votes - target;
            float pe = 1.0f*prediction_error/THRESHOLD;

            for (int clause = index; clause < CLAUSES; clause += stride) {
                // Each clause receives feedback with probability pe^2
                // (pyTsetlinMachine regression). class_clause_update[clause]
                // is the target_sign consumed by update/update_message.
                if (curand_uniform(&localState) > pe*pe) {
                    class_clause_update[clause] = 0;
                    continue;
                }

                if (prediction_error > 0) {
                    class_clause_update[clause] = -1;
                    if (clause_weights[clause] > 1) {
                        clause_weights[clause]--;
                    }
                } else if (prediction_error < 0) {
                    class_clause_update[clause] = 1;
                    if (abs(clause_weights[clause]) < INT_MAX) {
                        clause_weights[clause]++;
                    }
                } else {
                    class_clause_update[clause] = 0;
                }
            }

            state[index] = localState;
        }

