#!/usr/bin/env python
# Copyright (c) 2026 Jackson Burns. MIT license.
"""DEMO 1 (drop-in): the campaign's product is a plain chemprop D-MPNN
message-passing checkpoint. No custom encoder code on the consumer side:

    pip install chemprop==2.3.1
    python demo_dropin.py path/to/encoder_step52238.pt

Loads STRICT (missing=0, unexpected=0) into chemprop.nn.BondMessagePassing
with the campaign geometry (d_v=52 RIGR atom features, d_e=2, d_h=2048,
depth=6, bias=False -> 8,607,744 params; W_o carries the bias term).

Verified live 2026-12-10 against Bio_AtomJEPA-2D
encoder_step52238.pt (sha256 2bc1819b03f1, the champion arm of the
final table: 61 winner-set wins).
"""
import sys

import torch
from chemprop.nn import BondMessagePassing

# Campaign encoder geometry (must match; see models/atomjepa_2d/DESIGN.md)
GEOM = dict(d_v=52, d_e=2, d_h=2048, bias=False, depth=6, dropout=0.0)


def load_encoder(ckpt_path: str) -> BondMessagePassing:
    """Strict-load a campaign encoder ckpt into stock chemprop."""
    mp = BondMessagePassing(**GEOM)
    sd = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    mp.load_state_dict(sd, strict=True)
    mp.eval()
    return mp


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    mp = load_encoder(sys.argv[1])
    n = sum(p.numel() for p in mp.parameters())
    print(f"STRICT LOAD OK: {n:,} params, keys={sorted(mp.state_dict())}")
    print("Next steps (see README.md): freeze, attach a head, fine-tune "
          "with the H.1.4 recipe — 'regular chemprop' from here.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
