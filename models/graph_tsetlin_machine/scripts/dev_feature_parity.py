"""One-off legacy-parity check for the preset refactor (not a pytest test)."""
from rdkit import Chem

import molecule_graph as mg

D = ["CC(=O)Oc1ccccc1C(=O)O", "Cn1cnc2c1c(=O)[nH]c(=O)n2C", "CCO", "C#N",
     "O=S(=O)(O)O", "CS(C)(C)(C)=C", "FC(F)(F)F", "B(O)(O)O", "[Se]=C=C",
     "[13CH4]", "C[C@H](N)C(=O)O", "C1CC2CCC1CC2"]


def legacy_vocab(smiles, features):
    zs = set()
    for smi in smiles:
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            continue
        for a in mol.GetAtoms():
            if 1 <= a.GetAtomicNum() <= 118:
                zs.add(a.GetAtomicNum())
    s = [f"Z{z}" for z in sorted(zs)]
    s.append(mg.UNK_Z_SYMBOL)
    s += [f"DEG{d}" for d in range(mg.MAX_DEGREE + 1)]
    s += [f"H{h}" for h in range(mg.MAX_NUM_HS + 1)]
    if features == "rich":
        s += list(mg.RICH_SYMBOLS)
    return s


def legacy_nodes(mol, features, vocab_set):
    syms = []
    for a in mol.GetAtoms():
        z = a.GetAtomicNum()
        sym = f"Z{z}"
        if vocab_set is not None and sym not in vocab_set:
            sym = mg.UNK_Z_SYMBOL
        base = [sym, f"DEG{min(a.GetDegree(), mg.MAX_DEGREE)}",
                f"H{min(a.GetTotalNumHs(), mg.MAX_NUM_HS)}"]
        if features == "rich":
            base += mg.rich_atom_symbols(a, mol.GetRingInfo())
        syms.append(base)
    return syms


def legacy_edges(mol):
    out = []
    for b in mol.GetBonds():
        et = mg.EDGE_TYPE_SYMBOLS.get(b.GetBondType())
        if et is None:
            continue
        a_, b_ = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        out.append((a_, b_, et))
        out.append((b_, a_, et))
    return out


for f in ("basic", "rich"):
    assert mg.build_symbol_vocab(D, features=f) == legacy_vocab(D, f), f
    vs = set(mg.build_symbol_vocab(D, features=f))
    for smi in D:
        mol = Chem.MolFromSmiles(smi)
        assert mg.mol_to_node_symbols(mol, vs, features=f) == legacy_nodes(mol, f, vs), (f, smi)
        assert mg.mol_to_edges(mol, features=f) == legacy_edges(mol), (f, smi)
print("basic/rich byte-identical to legacy encoder: OK")

vs = set(mg.default_symbol_vocab())
for smi in D:
    mol = Chem.MolFromSmiles(smi)
    assert mg.mol_to_node_symbols(mol, vs) == legacy_nodes(mol, "basic", vs)
print("default vocab path parity: OK")

spec = mg.resolve_features("basic,rich,xtra1,xtra2,ringsz,bondx")
print("full spec atom channels:", spec.atom)
print("full spec bond channels:", spec.bond)
print("vocab size full spec:", len(mg.build_symbol_vocab(D, features=spec.raw)))
print("edge-type vocab full spec:", len(mg.edge_type_vocab(spec.raw)))

mol = Chem.MolFromSmiles("C/C=C/c1ccccc1")
print("bondx edge types:", sorted({e[2] for e in mg.mol_to_edges(mol, features="bondx")}))

# new channels sanity on a stereo/isotope/fused-ring molecule
m2 = Chem.MolFromSmiles("[13CH3][C@H](N)c1ccc2ccccc2c1")
vs2 = mg.build_symbol_vocab(["[13CH3][C@H](N)c1ccc2ccccc2c1"],
                            features="basic,xtra1,xtra2,ringsz")
for syms in mg.mol_to_node_symbols(m2, set(vs2), features="basic,xtra1,xtra2,ringsz"):
    print("  ", syms)
print("PARITY CHECK PASSED")
