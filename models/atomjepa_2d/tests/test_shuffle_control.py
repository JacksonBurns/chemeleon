"""Shuffled-target control arm semantics (CPU, tiny default JEPA2D)."""
import torch
from atomjepa2d.model import JEPA2D, _permute_atom_features
from atomjepa2d.data import collate_fn


def test_permute_preserves_row_multiset_and_stats():
    H = torch.randn(500, 16)
    P = _permute_atom_features(H, torch.Generator().manual_seed(0))
    assert P.shape == H.shape
    a = H.sort(dim=0).values
    b = P.sort(dim=0).values
    assert torch.allclose(a, b)                      # row multiset identical
    assert torch.allclose(H.mean(0), P.mean(0), atol=1e-6)
    assert torch.allclose(H.std(0), P.std(0), atol=1e-6)
    assert not torch.allclose(H, P)                  # signal permuted away


def test_forward_shuffle_changes_loss_not_scale():
    torch.manual_seed(0)
    model = JEPA2D()
    batch = collate_fn(["CCO", "c1ccccc1O", "CC(=O)Oc1ccccc1C(=O)C", "CCN",
                        "CCOC(=O)C", "Nc1ccccc1C=O"])
    with torch.no_grad():
        l0, _ = model(batch, shuffle_targets=False)
        l1, _ = model(batch, shuffle_targets=True)
    assert torch.isfinite(l0) and torch.isfinite(l1)
    r = (l1 / l0).item()
    assert 0.2 < r < 5.0                              # same scale
    assert not torch.allclose(l0, l1)                 # not the identity
