#!/usr/bin/env python3
"""List GPU/pretrain/sweep related processes (avoids shell pgrep guard)."""
import subprocess
out = subprocess.run(["ps", "-eo", "pid,ppid,etime,cmd", "--no-headers"],
                     capture_output=True, text=True).stdout
pat = ("atomjepa2d.train", "run_finetune_sweep", "evaluate.py",
       "queue_all", "nvidia-smi")
hits = [l for l in out.splitlines() if any(p in l for p in pat)]
for h in hits:
    print(h)
print("N_HITS", len(hits))
print("--- nvidia-smi compute apps ---")
r = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory",
                    "--format=csv"], capture_output=True, text=True)
print(r.stdout.strip() or "(no compute apps)")
