# Release Notes — 2026-12-11

**Feature-branch release** (no merge to `main`, per Jackson's direction):
this campaign lives on `dev/atomjepa2d-bio`, `dev/gritjepa2d`,
`dev/gritjepa2d-bio`; results tables + generators tracked in `analysis/`.

## Final table (Dec 11)

`analysis/packets/final_2026-12-11.png` (+ `wtl_final_table.json`):
five rows, all four suites, winner-set (W+T) counts, totals.
Generator: `models/atomjepa_2d/scripts/wtl_final_table.py`
(deterministic; reads committed `analysis/{hsd,cliffs}/source_data.csv`,
monroe v2 JSONs, and study predictions).

## Product & demo

- **`encoder_step52238.pt`** — Bio_AtomJEPA-2D chemprop message-passing
  encoder (4 tensors, 8,607,744 params, sha256 2bc1819b03f1…): drop-in
  `chemprop.nn.BondMessagePassing(d_v=52, d_e=2, d_h=2048, depth=6,
  bias=False)`, strict-load verified. Weights live in the campaign
  outputs; ship via Zenodo when publishing.
- **`models/atomjepa_2d/demos/`** — `demo_dropin.py` (load proof),
  `demo_finetune.sh` (H.1.4 recipe wrapper), `README.md`.

## What's tracked

Encoders, pretraining + fine-tuning code, result ledgers, hsd/cliffs
notebooks + source data, table generators, MVC drivers + studies
(`model-validation-central@grit2dbio`), Monroe v2 pipeline
(`~/src/monroe/scripts/evaluation/`), campaign runbooks/STATUS docs.

## Known limitations (logged)

- GRIT arms cut from the final table (see
  `models/grit_jepa_2d/STATUS.md` for the full record).
- CheMeleon MVC is MT-only (its study arm); ego/Chemprop MVC ST arms
  score 0 on biogen — reported, not hidden.
- MVC "ST/MT" per row: the row's best fitting mode(s) shown; Monroe v2
  refit replaces the published v3 row (v3 stays in the scoring pool).
