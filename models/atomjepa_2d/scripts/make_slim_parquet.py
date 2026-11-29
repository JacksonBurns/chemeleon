"""Build a memory-safe slim PCBA parquet: SMILES + 1328 assay columns cast to FLOAT4.

MONROE's pcba_prep loads the full parquet (3 int64 cols + 1328 float64 = ~17 GB
in RAM) then copies the SMILES+assay subset and downcasts to float32 -> ~40 GB
peak on a 31 GB box (OOM-killed; a single DuckDB COPY cast also OOMs). Casting
to float32 in row-group chunks with pyarrow is exactly the same value mapping
MONROE performs (0.0/1.0/NaN are exact in float32), so the downstream pipeline
is bit-identical.

Integrity: per-column n_pos/n_neg signatures + SMILES multiset hash source vs
slim must match exactly.
"""
import hashlib

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

SRC = "/media/jackson/pciedisk/pcba/raw/PCBA_1328_1564k.parquet"
DST = "/media/jackson/pciedisk/pcba/raw/PCBA_1328_1564k_slim_f32.parquet"

pf = pq.ParquetFile(SRC)
schema = pf.schema_arrow
names = [f.name for f in schema]
assays = [c for c in names if c.startswith("assayID-")]
print(f"rows={pf.metadata.num_rows} cols={len(names)} assays={len(assays)}", flush=True)

out_schema = pa.schema([("SMILES", pa.string())] + [(c, pa.float32()) for c in assays])
writer = pq.ParquetWriter(DST, out_schema, compression="ZSTD")

npos = np.zeros(len(assays), dtype=np.int64)
nneg = np.zeros(len(assays), dtype=np.int64)
smi_hash = hashlib.sha256()
n_rows = 0
for i, rg in enumerate(pf.iter_batches(columns=["SMILES", *assays], batch_size=131072)):
    tbl = pa.Table.from_batches([rg])
    cols = {c: tbl.column(c) for c in assays}
    arrs = []
    for j, c in enumerate(assays):
        a = cols[c].to_numpy(zero_copy_only=False).astype(np.float32)
        npos[j] += np.count_nonzero(a == 1.0)
        nneg[j] += np.count_nonzero(a == 0.0)
        arrs.append(pa.chunked_array([a]))
    smi = tbl.column("SMILES").combine_chunks()
    smi_hash.update(smi.to_pylist().__str__().encode())
    out = pa.table({"SMILES": smi}, schema=pa.schema([("SMILES", pa.string())]))
    for c, a in zip(assays, arrs):
        out = out.append_column(c, a)
    writer.write_table(out)
    n_rows += tbl.num_rows
    if i % 4 == 0:
        print(f"  batch {i}: {n_rows:,} rows", flush=True)
writer.close()
print(f"wrote {DST}: {n_rows:,} rows", flush=True)

# verify slim file
pf2 = pq.ParquetFile(DST)
npos2 = np.zeros(len(assays), dtype=np.int64)
nneg2 = np.zeros(len(assays), dtype=np.int64)
smi_hash2 = hashlib.sha256()
n2 = 0
for rg in pf2.iter_batches(columns=["SMILES", *assays], batch_size=131072):
    tbl = pa.Table.from_batches([rg])
    for j, c in enumerate(assays):
        a = tbl.column(c).to_numpy(zero_copy_only=False)
        npos2[j] += np.count_nonzero(a == 1.0)
        nneg2[j] += np.count_nonzero(a == 0.0)
    smi_hash2.update(tbl.column("SMILES").combine_chunks().to_pylist().__str__().encode())
    n2 += tbl.num_rows

assert n_rows == n2, (n_rows, n2)
assert np.array_equal(npos, npos2), "npos mismatch"
assert np.array_equal(nneg, nneg2), "nneg mismatch"
assert smi_hash.hexdigest() == smi_hash2.hexdigest(), "SMILES order/hash mismatch"
print(f"OK integrity: rows={n2:,} total_pos={npos.sum():,} total_neg={nneg.sum():,}")
import os
print(f"size: {os.path.getsize(DST)/1e6:.1f} MB")
