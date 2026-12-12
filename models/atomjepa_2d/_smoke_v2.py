import os

os.environ["ATOMJEPA_D_H"] = "768"

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch

from atomjepa2d.model import D_H, PRED_D_H, JEPA2D

print("D_H:", D_H, "PRED_D_H:", PRED_D_H)
assert D_H == 768 and PRED_D_H == 384

torch.manual_seed(0)
model = JEPA2D(d_v=52, d_e=2, d_h=D_H, depth=6, pred_d_h=PRED_D_H,
               pred_depth=3).to("cuda")
n = sum(p.numel() for p in model.encoder.parameters()) / 1e6
np_ = sum(p.numel() for p in model.predictor.parameters()) / 1e6
print(f"params: encoder {n:.2f}M predictor {np_:.2f}M")

from atomjepa2d.data import collate_fn

smis = ["CCO", "c1ccccc1C(=O)O", "CC(=O)Oc1ccccc1C(=O)O", "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"] * 4
batch = collate_fn(smis)
from atomjepa2d.train import move_batch
batch = move_batch(batch, "cuda")

for lg in (0.0, 1.0):
    loss, parts = model(batch, lambda_atom=1.0, lambda_sub=1.0,
                        lambda_global=lg)
    print(f"lambda_global={lg}: loss={float(loss):.4f} "
          f"L_sub={float(parts['L_sub']):.4f} "
          f"L_atom={float(parts['L_atom']):.4f} "
          f"L_global={float(parts['L_global']):.4f}")
    assert torch.isfinite(loss)

# strict state-dict identity: encoder ckpt shape == chemprop 2.3.1
from chemprop.nn import BondMessagePassing
mp = BondMessagePassing(d_v=52, d_e=2, d_h=768, depth=6, bias=False)
mp.load_state_dict(model.encoder.state_dict(), strict=True)
print("STRICT-LOAD identity OK (d_h=768 product path verified)")
