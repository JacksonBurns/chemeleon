#!/bin/bash
cd ~/chemeleon-working/models/graph_tsetlin_machine
{
  date
  tail -n 3 output/benchmark_polaris_tuned/sweep.log 2>/dev/null
  echo "polaris_ok=$(grep -c '] OK' output/benchmark_polaris_tuned/sweep.log 2>/dev/null)"
  tail -n 3 output/benchmark_moleculeace_tuned/sweep.log 2>/dev/null
  echo "molace_ok=$(grep -c '] OK' output/benchmark_moleculeace_tuned/sweep.log 2>/dev/null)"
  tail -n 3 output/tuned_sweep_master.log 2>/dev/null
} >> /home/jackson/chemeleon-working/models/graph_tsetlin_machine/output/monitor.log 2>&1
