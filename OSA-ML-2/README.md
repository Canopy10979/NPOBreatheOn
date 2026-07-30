# OSA-ML-2

ML analysis of two PhysioNet sleep datasets for BreatheOn.

- **[FINDINGS.md](FINDINGS.md)** — results, correlations, inferences, conclusions. Start here.
- **[METHODOLOGY.md](METHODOLOGY.md)** — how the data was extracted, featurised and validated.

| Folder | Contents |
|---|---|
| `raw/` | extracted source archives (3.9 GB, not for editing) |
| `structured/` | analysis-ready CSVs built from the raw signals |
| `results/` | metrics, confusion matrices, per-subject scores, importances, ablation |
| `figures/` | 8 summary figures |
| `scripts/` | the pipeline, numbered in run order |
| `logs/` | run logs |

Run order: `00_extract` → `01_inspect` → `02_inspect_edf` → `03_features_apple`
→ `04_features_radar` → `05_validate_features` → `06_models_epoch`
→ `07_models_subject` → `08_ablation` → `09_figures`
(`10_finish_B3` completes the B_3 task and assembles the epoch summary).
