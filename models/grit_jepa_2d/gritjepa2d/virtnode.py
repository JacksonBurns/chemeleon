# Copyright (c) 2026 Jackson Burns. MIT license.
"""Virtual node — global connectivity per molecule.

Convention ported from OpenGT ``opengt/encoder/exp_edge_fixer.py::
ExpanderEdgeFixer`` (lines 71-89) with ``num_virt_node=1``: one extra node
per graph with a learnable node embedding, connected BIDIRECTIONALLY to
every atom of its graph; the vn->atom edges carry a learnable
``virt_edge_out`` embedding and the atom->vn edges a learnable
``virt_edge_in`` embedding (per-bond edge features untouched).

Ordering choice: the new nodes are APPENDED per graph in graph order
(graph 0's vn first), new edges are appended after the existing edges, and
``rev_edge_index`` is rebuilt so the chemprop invariants hold on the
extended batch: every bond appears twice, the virtual pairs are exact
inverses, ``rev[rev[i]] == i`` (involution), and rev swaps (src, dst).

The virtual nodes get RRWP = 0 rows (documented deviation: the spec calls
for the node's own RRWP row to be zero; OpenGT's RRWP transform has no
concept of virtual nodes, and dense walks over the vn-augmented graph
would mix global and local return statistics into every atom's PE — the
PE is defined on the molecule graph proper).
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn


@dataclass
class VirtualNodeGraph:
    """A ``BatchCuikMolGraph`` extended with one virtual node per graph."""
    V: Tensor                  # [N + G, d_v] atom feats ++ stacked emb rows
    E: Tensor                  # [E + 2N, d_e] bond feats ++ dedicated rows
    edge_index: Tensor         # (2, E + 2N)
    rev_edge_index: Tensor     # [E + 2N]
    batch: Tensor              # [N + G]
    virt_mask: Tensor          # [N + G] bool — True at virtual nodes
    n_virt: int                # == number of graphs


class VirtualNodeEncoder(nn.Module):
    """Adds one virtual node per graph (exp_edge_fixer num_virt_node=1)."""

    def __init__(self, d_h: int):
        super().__init__()
        # nn.Embedding(1, d) in the reference == a single learnable row.
        self.virt_node_emb = nn.Embedding(1, d_h)
        self.virt_edge_in_emb = nn.Embedding(1, d_h)    # atom -> vn
        self.virt_edge_out_emb = nn.Embedding(1, d_h)   # vn -> atom
        nn.init.normal_(self.virt_node_emb.weight, 0.0, 1.0)
        nn.init.normal_(self.virt_edge_in_emb.weight, 0.0, 1.0)
        nn.init.normal_(self.virt_edge_out_emb.weight, 0.0, 1.0)

    def forward(self, V: Tensor, E: Tensor, edge_index: Tensor,
                rev_edge_index: Tensor, batch: Tensor) -> VirtualNodeGraph:
        """Transform on POST-encoder features: V, E are already [., d_h]
        (so the virtual rows are the learnable embeddings themselves, exactly
        as exp_edge_fixer injects the embeddings at the hidden width)."""
        N = V.shape[0]
        G = int(batch.max().item()) + 1 if N > 0 else 0
        dev = V.device

        # new node ids: graph g's virtual node = N + g
        virt_nodes = N + batch                       # [N] atom -> vn id
        # atom -> vn edges: (atom i, vn of graph(i))
        e_in = torch.stack([torch.arange(N, device=dev), virt_nodes])
        # vn -> atom edges: (vn of graph(i), atom i)
        e_out = torch.stack([virt_nodes, torch.arange(N, device=dev)])

        new_ei = torch.cat([edge_index, e_in, e_out], dim=1)

        # node features: atoms ++ one emb row per graph
        emb_node = self.virt_node_emb.weight[0].expand(G, -1)   # [G, d_h]
        new_V = torch.cat([V, emb_node], dim=0)

        emb_in = self.virt_edge_in_emb.weight[0].expand(N, -1)
        emb_out = self.virt_edge_out_emb.weight[0].expand(N, -1)
        new_E = torch.cat([E, emb_in, emb_out], dim=0)

        # rev_edge_index: existing rows keep their indices (the bond-edge
        # involution is untouched). New rows:
        #   row Eold + i      (atom i -> vn)  <->  row Eold + N + i (vn -> atom i)
        Eold = edge_index.shape[1]
        idx_a2v = Eold + torch.arange(N, device=dev)
        idx_v2a = Eold + N + torch.arange(N, device=dev)
        new_rev = torch.cat([
            rev_edge_index,
            idx_v2a,        # (atom->vn)[i]  <-> (vn->atom)[i]
            idx_a2v,        # (vn->atom)[i]  <-> (atom->vn)[i]
        ])

        new_batch = torch.cat([batch, torch.arange(G, device=dev)])
        virt_mask = torch.zeros(N + G, dtype=torch.bool, device=dev)
        virt_mask[N:] = True
        return VirtualNodeGraph(V=new_V, E=new_E, edge_index=new_ei,
                                rev_edge_index=new_rev, batch=new_batch,
                                virt_mask=virt_mask, n_virt=G)
