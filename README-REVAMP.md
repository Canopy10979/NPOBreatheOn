# Breathe-On website revamp

## Local preview
This is a static website. Open index.html in a browser, or serve the repository directory with a local static HTTP server. The public comparison lives at screening.html#demo.

## Design
A research-first hero routes directly to the comparison. A scrubber explores the stored L2 model on synthetic feature perturbations. The animated lung artwork is independent of the model. Geist is self-hosted under the SIL Open Font License (Geist-LICENSE.txt). Scroll reveals, progress bar, restrained photo parallax, accessible carousel controls, and reduced-motion support are included. Existing founder and community photographs are reused. External published patient stories are linked and never represented as Breathe-On testimonials.

Reference patterns (not copies): Anthropic's research-first information hierarchy, Resend's interactive product presentation, and Hello Heart's human-centered health storytelling. The 2026 Exploding Topics San Francisco list uses search interest as a growth proxy; Inc.'s regional ranking provides a supplementary revenue-growth context. No definitive top-20 revenue comparison is asserted.

## Research demo
- STOP-Bang: illustrative sum of published scoring factors, using fictional adult profiles, not the official questionnaire. Permission for clinical/instrument use must be obtained from the developer (https://www.stopbang.ca/).
- NoSAS: published weighting from Marti-Soler et al. (2016), PMID 27321086.
- osa_ml: original Apnea-ECG L2 logistic regression estimator from https://github.com/Canopy10979/osa_ml/tree/14b147b1d3f1f7d08f0876ea377c4f15d76767e1 . The median, mean, scale, coefficients, and intercept in ecg-model.js were matched against the saved joblib artifact without executing the serialized object. The previously exported intercept was corrected to -0.2738052956456683.
- The ECG estimator requires 64 independent engineered physiological features. It does not accept the questionnaire variables and does not produce a combined risk estimate. The two point totals and the estimator's logit are distinct and not directly comparable.
- This is educational research only; do not use personal or patient data. Neither an OSA diagnosis nor a risk or severity classification is provided. See AASM diagnostic guidelines (https://pmc.ncbi.nlm.nih.gov/articles/PMC5337595/).

## Tests
On macOS with JavaScriptCore:
```sh
cat ecg-model.js screening.js compare.js tests/comparison-check.js > /tmp/breatheon-check.js
/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc /tmp/breatheon-check.js
```
Or run the concatenated test file with Node.js. Tests cover the full point-score ranges, boundary differences, and exact model intercept. Static internal links and IDs were also checked.
