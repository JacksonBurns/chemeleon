import json, sys, time, resource
sys.path.insert(0, "."); sys.path.insert(0, "../atomjepa_2d")
import numpy as np, torch
torch.set_num_threads(4)
import train_finetune_g as tf

def fake_load(name, seed):
    smi = np.array([l.strip() for i, l in zip(range(96),
                  open("/media/jackson/pciedisk/unimol/unimol_2d/train_canonical.smiles"))])
    y = np.random.RandomState(42).rand(96)
    return None, (smi[:64], y[:64], smi[64:]), {
        "benchmark_set": "moleculeace", "smiles_col": "smiles",
        "target_col": "y", "is_cls": False,
        "test_y": y[64:], "cliff_mol": np.zeros(32, dtype=int)}

tf.load_benchmark_data = fake_load
import os
os.environ["TM_LEDGER_DIR"] = "/tmp/spec_smoke_g_ledger"
args = tf.parse_args([
    "--benchmark", "tdcommons/spec_smoke", "--seed", "42", "--impl", "pretrained",
    "--ckpt", "/home/jackson/chemeleon-working/models/grit_jepa_2d/output/pretrain_grit_joint/encoder_step100000.pt",
    "--max-epochs", "1", "--warmup-epochs", "1", "--frozen-encoder-epochs", "0",
    "--patience", "1", "--batch-size", "16", "--num-workers", "0",
    "--out", "/tmp/spec_smoke_g"])
t0 = time.time()
m = tf.fit_one(args)
wall = time.time() - t0
print(json.dumps(dict(
    wall_s=round(wall, 1),
    peak_gb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2),
    val_loss=m["val_loss"], val_mae=m["val_mae"], n_train=m["n_train"])))
