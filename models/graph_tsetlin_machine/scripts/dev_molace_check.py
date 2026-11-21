import sys
sys.path.insert(0, ".")
import pandas as pd, numpy as np
from rdkit import Chem
import molecule_graph as mg
from graph_tm_single import _coerce_graphs

df = pd.read_csv("https://raw.githubusercontent.com/molML/MoleculeACE/7e6de0bd2968c56589c580f2a397f01c531ede26/MoleculeACE/Data/benchmark_data/CHEMBL1862_Ki.csv")
for split in ("train", "test"):
    smis = df[df["split"] == split]["smiles"].to_numpy()
    ms = [Chem.MolFromSmiles(s) for s in smis]
    n = [m.GetNumAtoms() for m in ms if m is not None]
    print(split, len(smis), "max nodes", max(n))
smiles_tr = df[df["split"] == "train"]["smiles"].to_numpy()
smiles_te = df[df["split"] == "test"]["smiles"].to_numpy()
vocab = mg.build_symbol_vocab(smiles_tr)
gtr = _coerce_graphs(smiles_tr, vocab=vocab)
gte = _coerce_graphs(smiles_te, init_with=gtr)
print("train max nodes", gtr.max_number_of_graph_nodes, "test max nodes", gte.max_number_of_graph_nodes)
print("n graphs", len(gtr), len(gte))
