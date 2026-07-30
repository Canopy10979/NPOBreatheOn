# OSA-ML-2 — Findings, Correlations and Conclusions

Analysis of two independent PhysioNet sleep datasets for BreatheOn. Pipeline and
validation protocol are in `METHODOLOGY.md`; all numbers below trace to files in
`results/`.

**Scale:** 63 subjects, 60,737 PSG-scored 30-second epochs, ~3.9 GB of raw
signal reduced to 184 engineered features. Three model families, four
epoch-level classification tasks, seven subject-level clinical tasks, plus a
nine-part validation battery (`results/14_deep_analysis_report.txt`).

---

## 1. Headline result — contactless radar beats the wrist wearable

| Task | Sensor | Best model | Balanced acc. | Cohen's κ [95% CI] | AUC |
|---|---|---|---|---|---|
| Sleep vs wake | Apple Watch | Random Forest | 0.740 | 0.525 [0.458, 0.593] | 0.901 |
| Sleep vs wake | **Bioradar** | **HistGradientBoosting** | **0.857** | **0.700 [0.633, 0.753]** | **0.934** |
| Wake/NREM/REM | Apple Watch | Random Forest | 0.617 | 0.406 [0.334, 0.475] | 0.818 |
| Wake/NREM/REM | **Bioradar** | **Random Forest** | 0.620 | **0.468 [0.409, 0.520]** | 0.830 |

Cohen's kappa is the honest headline because both datasets are imbalanced (91%
and 77% sleep). **The bootstrap confidence intervals for sleep/wake do not
overlap** (watch upper bound 0.593 < radar lower bound 0.633), so the gap is not
a sampling artefact. CIs come from resampling *subjects*, not epochs — epochs
within a night are heavily dependent, and an epoch-level bootstrap would produce
falsely narrow intervals.

### Where the advantage actually comes from

The gap is almost entirely in **detecting wakefulness**, not sleep:

| | Wake recall | Wake precision | Sleep recall |
|---|---|---|---|
| Apple Watch (RF) | **0.509** | 0.632 | 0.971 |
| Bioradar (RF) | **0.758** | 0.758 | 0.928 |

The watch misses **half of all wake epochs**. This is actigraphy's textbook
failure mode and it is mechanically obvious: an accelerometer infers sleep from
*absence of movement*, so someone lying still but awake is indistinguishable
from someone asleep. Radar does not share that blind spot — it measures
breathing, and wakeful breathing is irregular.

The effect-size analysis (`results/13_feature_effect_sizes.csv`) confirms the
mechanism quantitatively. Wake vs sleep, Cohen's d:

- **Watch:** stillness fraction **−1.65**, ENMO **+1.19**, log motion **+0.93**,
  but heart rate only **+0.52** and HR variability **+0.54**.
- **Radar:** respiratory amplitude-drop ratio **+0.84**, relative cardiac power
  **+0.76**, relative respiratory power **−0.72**, respiratory peak frequency
  **−0.69**, respiratory envelope CV **+0.62** — *and gross body motion only
  +0.34.*

That last number is the crux. **Radar's motion channel is a far weaker
discriminator than the watch's (d = 0.34 vs 0.93), yet radar still wins overall
— because it has five independent respiratory and cardiac features in the
0.6–0.85 range that the watch simply cannot measure.** Radar is not a better
movement sensor; it wins by not relying on movement.

**Why this matters for BreatheOn:** the clinically interesting quantity is
usually *fragmentation* — how often someone wakes — and that is precisely what a
wrist wearable estimates worst. A consumer watch will systematically report
sleep as better-consolidated than it truly is.

---

## 2. Validation battery — do these results hold up?

Nine checks, in `results/14_deep_analysis_report.txt`. Three changed how I read
the results.

### V3. Quantifying the leakage risk

Identical data, identical model, only the CV split changed:

| Dataset | Random-epoch 5-fold (leaky) | Subject-wise 5-fold | Inflation |
|---|---|---|---|
| Apple Watch | κ 0.408 | κ 0.307 | **+0.101** |
| Bioradar | κ 0.681 | κ 0.571 | **+0.110** |

Splitting epochs randomly rather than by subject inflates kappa by roughly
**0.10 on both datasets** — about a 25–33% relative overstatement. Adjacent
30-second epochs from one night are near-duplicates, so a random split puts
near-copies of the test data into training. Every number in this report uses
subject-wise splits. This is the single most common way wearable-sleep results
get overstated in the literature.

### V4. Label-shuffle floor — and a subtlety worth knowing

Shuffling labels *within* each subject (destroying physiology, preserving class
balance) gave κ = **+0.047** (watch) and **+0.094** (radar) — near zero, but not
exactly zero.

That residual is real and explainable: shuffling within subject preserves each
person's *base rate* of wake, and subject-level signal characteristics let a
model partially infer that base rate even for a held-out person. So the true
floor for these tasks is ~0.05–0.09, not 0. The observed kappas (0.525, 0.700)
sit far above it, but **radar has the higher floor** (more subject-identifying
features), which is a small caveat on the size — not the direction — of its
advantage.

### V2. Are the model differences real?

Paired Wilcoxon on per-subject kappa, 7 of 12 comparisons significant:

- **Both tree ensembles beat logistic regression** on three of four tasks
  (A_sleep p=0.0001/0.0005; B_sleep p<0.0001 both; B_3 p=0.0047/0.0118).
- **Random Forest vs HistGradientBoosting is never significant** except on A_3
  (p=0.0058). They are interchangeable.

So the model hierarchy is "trees > linear, and the choice among trees doesn't
matter" — but see §4, because that ordering flips on balanced accuracy.

---

## 3. The ablation — most reported wearable accuracy is partly an illusion

Random-Forest importances were dominated by `t_frac`/`t_hours` (elapsed time in
the recording), which encodes the trivial prior "people are asleep in the middle
of the night" rather than physiology. The ablation (`results/06_ablation.csv`):

| Feature set | Watch bal. acc. | Radar bal. acc. |
|---|---|---|
| All features | 0.736 | 0.844 |
| No elapsed-time | 0.756 | 0.827 |
| **Elapsed-time ONLY (2 features)** | **0.659** | **0.575** |
| Motion only | 0.771 | — |
| Heart rate only | 0.582 | — |
| Respiration only | — | 0.809 |
| Movement only | — | 0.824 |
| Cardiac only | — | 0.813 |

1. **A clock alone reaches 0.659 balanced accuracy on the watch dataset** — most
   of the way to the full model's 0.736 — but only 0.575 on radar. The wearable
   result leans heavily on knowing *when* in the night it is; radar reads
   physiology. Removing time barely hurts radar (0.844 → 0.827) and actually
   *helps* the watch (0.736 → 0.756), meaning the time feature was inducing
   overfitting to subject-specific schedules.
2. **Heart rate is nearly worthless alone** (0.582, AUC 0.584 — barely above
   chance), matching its weak effect size (d ≈ 0.52). Motion alone (0.771) beats
   the full watch feature set.
3. **Radar is robust to which band you use.** Respiration (0.809), movement
   (0.824) and cardiac (0.813) *each independently* outperform the entire watch
   feature set.

Point 3 is reinforced by the redundancy analysis (`C4`): radar's 146 features
contain **101 pairs correlated above |r| > 0.95**, and just **20 principal
components carry 90% of the variance**. The information is massively
redundantly encoded — which is exactly what you want in a cheap deployable
sensor, because it means channel dropout or a partially obstructed antenna
degrades performance gracefully rather than catastrophically.

---

## 4. Model comparison — and why "best" depends on the metric

Tree ensembles win on kappa (§2, V2). But on **balanced accuracy** the ordering
inverts on the watch data: Random Forest has the *highest* raw accuracy (0.929)
and the *lowest* balanced accuracy (0.740), while logistic regression has the
lowest accuracy (0.837) and the highest balanced accuracy (0.768).

The reason: trees buy accuracy by leaning on the 91% majority class. Kappa and
balanced accuracy penalise that differently — kappa rewards the trees' better
overall agreement, balanced accuracy rewards logistic regression's more
even-handed treatment of the rare wake class.

**Practical implications:**

- **Never report plain accuracy on these datasets.** Always-predict-"asleep"
  scores 0.909 on the watch data and would look like a good model.
- **Sensor choice dominates algorithm choice.** Logistic regression on radar
  (κ 0.592) beats gradient boosting on watch features (κ 0.514). Changing the
  sensor is worth more than changing — or tuning — the model.
- If wake detection is the goal, prefer the linear model or explicitly
  threshold-tune the trees for wake recall.

---

## 5. Where the errors actually live — models fail where humans do

Splitting every epoch by whether it sits adjacent to a stage change
(`results/12_transition_errors.csv`):

| Task | Boundary acc. | Interior acc. | Gap | Boundary share |
|---|---|---|---|---|
| Watch sleep/wake | 0.676 | 0.944 | **+0.268** | 5.8% |
| Watch 3-class | 0.531 | 0.748 | +0.217 | 8.6% |
| Radar sleep/wake | 0.635 | 0.913 | **+0.279** | 8.0% |
| Radar 3-class | 0.574 | 0.727 | +0.153 | 9.8% |

**Errors are heavily concentrated at stage transitions.** On stable interior
epochs radar reaches 91.3% and the watch 94.4% — but at boundaries both collapse
to 63–68%.

This reframes the whole result. Transition epochs are exactly where *human*
scorers disagree most: the 30-second epoch grid forces a discrete label onto a
continuous process, and an epoch spanning a genuine wake-to-sleep transition has
no single correct answer. A substantial share of the remaining error is
therefore **ground-truth ambiguity, not model failure** — which means headline
accuracy is closer to its practical ceiling than the raw numbers suggest, and
further model tuning will yield little. The productive direction is finer time
resolution or soft labels, not a bigger model.

---

## 6. Between-subject variability and the deployment question

Per-subject balanced accuracy (`results/02_per_subject_scores.csv`), best model:

| Task | Mean | SD | Worst subject | Best subject |
|---|---|---|---|---|
| Watch sleep/wake | 0.802 | 0.106 | 0.558 | 0.963 |
| Radar sleep/wake | 0.864 | 0.087 | 0.605 | 0.958 |
| Watch 3-class | 0.654 | 0.132 | 0.145 | 0.866 |
| Radar 3-class | 0.657 | 0.078 | 0.419 | 0.763 |

Radar is not only more accurate but **more consistent** (SD 0.087 vs 0.106;
0.078 vs 0.132). The watch's worst three-class subject scores 0.145 — worse than
chance. For rural screening where re-testing is hard, that tail matters more
than the mean.

**The deployment question — does the model fail on the people who sleep worst?**
Per-subject kappa correlated against clinical and architectural variables
(`results/11_accuracy_correlations.csv`, n = 31/32):

| Variable | Spearman r vs kappa | p |
|---|---|---|
| Sleep fragmentation (radar) | −0.305 | 0.090 |
| Male sex | −0.329 | 0.066 |
| BMI | +0.220 | 0.226 |
| Age | +0.214 | 0.240 |
| AHI | +0.096 | 0.601 |
| Sleep efficiency | −0.116 | 0.528 |
| Insomnia label | +0.082 | 0.656 |
| Wake fraction | +0.190 | 0.297 |

**No correlation reaches significance.** This is a genuinely reassuring null:
accuracy does not measurably degrade with age, obesity, AHI, insomnia or poor
sleep efficiency. The model is not quietly failing on the sickest patients.

Two caveats. First, at n ≈ 32 this test only has power to detect strong effects;
weak degradation could be present and invisible. Second, the two
largest-magnitude correlations — **fragmentation (r = −0.305) and male sex
(r = −0.329)** — both sit just outside significance and both point the same,
plausible direction: more fragmented sleepers and men are somewhat harder to
score. Worth watching in a larger cohort rather than dismissing.

---

## 7. The negative result that matters most — no OSA in this cohort

**Dataset B's 32 subjects have AHI between 0.0 and 4.9. Not one reaches the
AHI ≥ 5 threshold defining obstructive sleep apnoea.** Mean AHI 2.43.

Caught during validation, before modelling. The originally planned OSA-vs-control
classifier is **not identifiable** — there are no positive cases. Any "OSA
detection accuracy" from this dataset would be an artefact.

Rescoped to sub-clinical targets, with feature selection *inside* each CV fold
and permutation tests on everything (`results/04_subject_model_metrics.csv`):

| Target | Best model | Score | Perm. p | Verdict |
|---|---|---|---|---|
| AHI (radar) | RF | R² = −0.130 | 0.286 | **null** |
| AHI (radar + age/BMI/sex) | RF | R² = −0.179 | 0.333 | **null** |
| AHI (demographics only) | Ridge | R² = −0.051 | 0.286 | **null** |
| AHI high vs low (median split) | LR | AUC 0.644 | 0.238 | **null** |
| Insomnia (4 positives) | RF | AUC 0.366 | 0.714 | **null** |
| Obesity (BMI ≥ 30) | RF | AUC 0.740 | 0.095 | suggestive, n.s. |
| **Sleep efficiency** | **RF** | **R² = +0.140, r = +0.458** | **0.048** | **signal** |

Every AHI model performs *worse than predicting the median*. The univariate
screen is equally decisive: of 576 radar night-features tested against AHI, only
**12 reached raw p < 0.05 where 28.8 would be expected by chance alone**, and
**zero survived Bonferroni**. Fewer hits than chance — a clean, well-powered null.

**The one real subject-level signal is sleep efficiency** (R² = +0.140,
r = +0.458, p = 0.006, permutation p = 0.048) — which follows directly from §1:
radar detects wake well, and sleep efficiency *is* the fraction of night asleep.
The model succeeds at exactly the thing it was shown how to do, and fails at the
thing it never had positive examples of. That internal consistency is itself
evidence the pipeline is behaving correctly.

*Degenerate fit flagged:* HistGradientBoosting collapsed to a near-constant
predictor on every subject-level regression (identical R² = −0.066 across
different targets, Pearson r = −1.000). At n = 32 it has far too little data.
Those rows are not interpretable and should be ignored.

---

## 8. Clinical correlations in the cohort

From `results/03_feature_validation.txt` (Spearman, n = 32). Descriptive
associations in a small healthy cohort — not causal claims.

- **Age ↔ BMI: +0.54.** Older subjects here are heavier.
- **Age ↔ sleep efficiency: −0.57**; **age ↔ wake fraction: +0.57.** Older
  subjects sleep worse — consistent with established literature.
- **Age ↔ REM fraction: −0.42**, **↔ N2: −0.34.** Architecture flattens with age.
- **AHI ↔ limb-movement index: +0.45** — the strongest AHI correlate found, and
  notable because it is *not* a breathing variable. Even sub-clinically,
  disordered breathing tracks motor restlessness.
- **AHI ↔ BMI: +0.29**, **AHI ↔ age: +0.31.** Both point the expected direction
  (obesity and age are the classic OSA risk factors) but are weak and
  non-significant across this compressed AHI range.
- **Sleep efficiency ↔ wake fraction: −0.93** — a sanity check that our derived
  sleep architecture agrees with the supplied clinical metadata. It does.

The AHI↔BMI and AHI↔age correlations pointing the right way while too weak to
reach significance is what you would expect if the effect is real but the cohort
lacks the range to express it. Combined with the fact that AHI here spans only
0–4.9, this is further evidence that §7's null is a **cohort limitation, not
evidence that radar cannot detect apnoea**.

---

## 9. Conclusions

1. **Contactless bioradar substantially outperforms wrist actigraphy + heart
   rate for sleep/wake detection** (κ 0.700 vs 0.525, non-overlapping 95% CIs),
   and the advantage is concentrated in detecting wakefulness (76% vs 51%
   recall) — the measurement that matters most for sleep fragmentation.
2. **Radar wins despite being the *worse* motion sensor** (d = 0.34 vs 0.93). It
   wins on respiratory and cardiac features the watch cannot measure at all.
3. **Consumer-wearable sleep accuracy is inflated from two directions:** a clock
   alone reaches 0.659 balanced accuracy, and random-epoch cross-validation adds
   another ~0.10 kappa. Together these can manufacture most of a "good" result.
   Treat any wearable sleep claim lacking both a time ablation and subject-wise
   CV with scepticism.
4. **Heart rate contributed almost nothing** (0.582 alone); motion did the work.
5. **Sensor choice dominates algorithm choice** — a linear model on radar beats
   gradient boosting on wearable data. Tree ensembles do significantly beat
   logistic regression (7/12 paired tests), but Random Forest and boosting are
   statistically indistinguishable from each other.
6. **Remaining error is concentrated at stage boundaries** (63–68% vs 91–94% on
   stable epochs), where ground truth is itself ambiguous. The models are nearer
   their practical ceiling than raw numbers suggest; better labels or finer time
   resolution will help more than bigger models.
7. **Accuracy does not measurably degrade with age, BMI, AHI, insomnia or poor
   sleep efficiency** — the tool does not fail selectively on sicker patients,
   though n ≈ 32 limits the power of that claim.
8. **Neither dataset can support an OSA screening claim.** Dataset A has no AHI
   labels; Dataset B has no OSA cases. The honest deliverable is sleep/wake and
   sleep-architecture measurement, not apnoea detection.
9. **Radar can estimate sleep efficiency contactlessly** (r = +0.458,
   permutation p = 0.048) — a genuinely deployable endpoint for rural screening:
   no electrodes, no wearable, nothing touching the patient.

## 10. Limitations

- n = 31 and n = 32, single night each. Per-subject SD of 0.08–0.13 means wide
  intervals on everything.
- **The watch-vs-radar comparison is not controlled** — different cohorts,
  hardware and sites; no subject wore both. The non-overlapping CIs establish
  the two systems differ *on their respective cohorts*, not that radar would
  beat a watch on the same people. The mechanistic argument (§1) and the
  ablation (§3) both support the direction, but a same-subject study is needed
  to size it.
- The label-shuffle floor is ~0.05–0.09 rather than 0, slightly higher for
  radar, so a small part of radar's margin reflects better base-rate inference
  rather than better physiology.
- Dataset B's AHI range (0–4.9) precludes any apnoea conclusion.
- REM is never separated well by either sensor (REM F1 0.41 on radar). N1 was
  folded into NREM; five-stage classification was not attempted.
- B_3 and the ablation used subject-wise 5-fold CV rather than full LOSO for
  compute reasons. Where both ran on the same task (B_3 logistic regression)
  they agreed to three decimals (balanced accuracy 0.6484 both ways; AUC 0.8075
  vs 0.8056), so the substitution affects no conclusion.

## 11. Recommended next steps

- Validate on a cohort **containing actual OSA cases** (MESA, SHHS, or
  Apnea-ECG) before any screening claim.
- Run a **same-subject watch-vs-radar comparison** to make the modality
  comparison controlled.
- Target **sleep efficiency and fragmentation** as deployable endpoints — they
  are what the data supports.
- Exploit radar's redundancy (20 PCs carry 90% of variance): a **cheaper
  few-channel radar** would likely retain most performance, which matters for
  rural deployment cost.
- For any wearable tool BreatheOn builds or recommends, **report kappa and wake
  recall, never plain accuracy**, and require a time-ablation.
