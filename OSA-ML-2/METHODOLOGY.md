# OSA-ML-2 — Methodology

Pipeline for the BreatheOn sleep-analysis study across two independent PhysioNet
datasets. Every stage is a standalone script in `scripts/`, run in order.

## Data sources

| | Dataset A | Dataset B |
|---|---|---|
| Name | Motion & heart rate from a wrist-worn wearable with PSG-labelled sleep | Sleep bioradiolocation database |
| Sensor | Apple Watch: 50 Hz triaxial accelerometer, irregular heart-rate samples, 10-min step bins | 16-channel contactless bioradar @ 50 Hz |
| Subjects | 31 | 32 |
| Scored epochs | 26,773 | 33,964 |
| Ground truth | Full PSG, 30-s epochs | Full PSG, 30-s epochs |
| Extra clinical data | none | AHI, BMI, age, sex, sleep efficiency, limb-movement index, insomnia flag |

Both were supplied as archives and extracted to `raw/`. Note: the archives were
read from the local copies already present in `~/Downloads` (identical filenames
and sizes to the two Google Drive links given), rather than re-downloading
~2.2 GB.

## Stage 0-1 — extraction and format discovery

`00_extract.py`, `01_inspect.py`, `02_inspect_edf.py`

Nothing was assumed about the file formats; each was inspected before a parser
was written. Findings that shaped the pipeline:

- Dataset A timestamps are **seconds relative to PSG start** and can be negative
  (sensor recording begins before the study). Epoch alignment therefore anchors
  on the first label timestamp, not on zero.
- Dataset A stage codes are `0=Wake, 1=N1, 2=N2, 3=N3, 4=N4, 5=REM, -1=unscored`.
  N4 (356 epochs) was merged into N3 per current AASM convention; the 438
  unscored epochs were dropped.
- Dataset B EDFs have 16 identically-sampled channels and **no usable EDF
  annotation channel**; staging lives in separate WFDB `.atr` files whose
  `aux_note` holds `W/1/2/3/R` every 1500 samples (= 30 s at 50 Hz).
- `pyedflib` has no Python 3.14 wheel, so a minimal EDF reader was written
  directly against the EDF spec (`read_edf` in `04_features_radar.py`) and
  cross-checked against the header fields and wfdb's annotation timing.

## Stage 2 — raw signals to structured features

`03_features_apple.py` -> `structured/apple_epoch_features.csv` (26,773 x 38)
`04_features_radar.py` -> `structured/radar_epoch_features.csv` (33,964 x 146)
                       -> `structured/radar_subject_features.csv` (32 x 594)

**Dataset A (38 features).** Per 30-s epoch: ENMO and activity-count summaries
of the accelerometer, per-axis standard deviations and means (posture proxy),
a stillness fraction; heart-rate mean/min/max/spread and a successive-difference
HRV proxy; steps; and elapsed time. Two transformations matter for
generalisation across people:

- Heart rate is **normalised within subject** (median-centred, IQR-scaled, plus
  a percentile rank), because absolute bpm differs far more between people than
  between sleep stages within a person.
- Context windows (rolling means over +/-2, +/-10, +/-20 epochs) and deviations
  from them, because sleep depth depends on recent history, not just the
  instantaneous sample.

**Dataset B (146 features).** Per epoch and per channel: time-domain statistics
(variance, activity, range, kurtosis, zero-crossing rate) and an FFT-based
spectral decomposition into physiologically meaningful bands — respiration
(0.10-0.50 Hz), respiratory harmonics (0.50-0.80 Hz), cardiac-driven motion
(0.80-2.00 Hz), gross movement (2-10 Hz), plus drift and noise-floor bands.
Explicitly computed apnoea-relevant markers: respiratory peak frequency,
spectral purity of the respiratory peak (breathing regularity), respiratory
envelope coefficient of variation, and a within-epoch amplitude-drop ratio
(minimum 5-s sub-window vs epoch mean) — the shape a hypopnoea makes.

The 16 channels are then aggregated four ways (mean, max, std across channels,
and the value at the **best-SNR channel**, defined as the channel with the
highest relative respiratory power for that epoch). This handles the fact that
which antenna sees the chest best changes as the person moves.

## Stage 3 — validation before modelling

`05_validate_features.py` -> `results/03_feature_validation.txt`

Checked for infinities, NaN rates, target distributions, and — most importantly
— whether features move in the physiologically expected direction across stages.
They do, in both datasets independently (wake has the most movement and the most
irregular breathing; N3 has the lowest HR variability and the most regular
breathing). This is the check that the feature extraction is measuring
physiology rather than artefact.

This stage also produced the study's most consequential finding: **Dataset B's
AHI range is 0.0-4.9, so no subject reaches the AHI >= 5 clinical threshold for
obstructive sleep apnoea.** The planned OSA classifier is not identifiable from
this cohort, and the subject-level analysis was rescoped accordingly rather than
reporting a meaningless model.

## Stage 4-6 — models

Three model families throughout, as specified:

1. **Logistic Regression** — linear, L2, `class_weight="balanced"`, standardised inputs.
2. **Random Forest** — 300 trees, `min_samples_leaf=5`, `balanced_subsample`.
3. **HistGradientBoosting** — the third model; 300 boosting iterations, lr 0.06.

**Validation protocol: Leave-One-Subject-Out.** No subject contributes epochs to
both train and test. This is the only defensible split for physiological
time series — adjacent 30-s epochs from one night are near-duplicates, so a
random epoch split leaks the test set into training and inflates accuracy
dramatically. Reported metrics are accuracy, balanced accuracy, Cohen's kappa,
macro-F1 and ROC-AUC, with balanced accuracy and kappa treated as primary
because both datasets are class-imbalanced (91% / 77% sleep).

`06_models_epoch.py` runs four tasks: sleep-vs-wake and Wake/NREM/REM on each
dataset. `08_ablation.py` re-runs with feature groups removed, to separate real
physiological signal from the elapsed-time prior. `07_models_subject.py` handles
the n=32 subject-level clinical questions, where feature selection is performed
**inside** each CV fold and every result is checked against a permutation null —
without both, 576 features on 32 subjects produces confident nonsense.

## Outputs

- `structured/` — the extracted, analysis-ready datasets
- `results/` — metrics, confusion matrices, per-subject scores, importances, ablation
- `figures/` — summary figures
- `FINDINGS.md` — interpretation, correlations, inferences and conclusions
