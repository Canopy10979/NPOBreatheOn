"""Stage 8: deep analysis + validation of the model outputs.

The stage-4/6/7 outputs give point estimates. This stage asks whether they hold
up, and what they actually mean:

  V1  Bootstrap confidence intervals (resampling SUBJECTS, not epochs)
  V2  Are model differences statistically real? (paired Wilcoxon on per-subject kappa)
  V3  Leakage demonstration: random-epoch CV vs subject-wise CV on identical data
  V4  Label-shuffle sanity check: does the pipeline invent signal from noise?
  V5  Probability calibration
  C1  Does accuracy depend on WHO the subject is? (clinical + architecture correlates)
  C2  Where do errors live? (stage-transition boundaries)
  C3  Effect sizes of top features by stage (Cohen's d)
  C4  Feature redundancy

Everything except V3/V4 reuses the saved per-epoch predictions, so it is cheap.
"""
from pathlib import Path
import numpy as np, pandas as pd, warnings, json
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold, KFold
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, cohen_kappa_score,
                             roc_auc_score, f1_score, recall_score, brier_score_loss)

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
S, R, F = ROOT / "structured", ROOT / "results", ROOT / "figures"
RNG = np.random.default_rng(42)
MODELS = ["LogisticRegression", "RandomForest", "HistGradientBoosting"]
TASKS = ["A_sleep", "A_3", "B_sleep", "B_3"]

rep = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); rep.append(s)

preds = {t: pd.read_csv(R / f"predictions_{t}.csv") for t in TASKS}
for t, d in preds.items():
    d["subject"] = d["subject"].astype(str)

p("=" * 78)
p("STAGE 8 — DEEP ANALYSIS AND VALIDATION OF MODEL OUTPUTS")
p("=" * 78)

# ---------------------------------------------------------------- V1 bootstrap
p("\n" + "=" * 78)
p("V1. BOOTSTRAP 95% CONFIDENCE INTERVALS (resampling subjects, B=1000)")
p("=" * 78)
p("Resampling SUBJECTS (not epochs) is the correct unit -- epochs within a night")
p("are strongly dependent, so epoch-bootstrap CIs would be far too narrow.\n")

def boot_ci(d, model, metric, B=1000):
    """Subject-level bootstrap. Works on integer-coded numpy arrays and
    precomputed per-subject row indices -- pandas concat per iteration was the
    bottleneck and is not needed."""
    cats = sorted(set(d.y_true.astype(str)) | set(d[model].astype(str)))
    code = {c: i for i, c in enumerate(cats)}
    yt = d.y_true.astype(str).map(code).to_numpy(np.int8)
    yp = d[model].astype(str).map(code).to_numpy(np.int8)
    subj = d.subject.to_numpy()
    idx_by = [np.where(subj == s)[0] for s in d.subject.unique()]
    n = len(idx_by)
    out = []
    for _ in range(B):
        pick = RNG.integers(0, n, n)
        sel = np.concatenate([idx_by[i] for i in pick])
        try:
            out.append(metric(yt[sel], yp[sel]))
        except Exception:
            pass
    return np.percentile(out, [2.5, 97.5])

ci_rows = []
for t in TASKS:
    d = preds[t]
    for m in MODELS:
        if m not in d.columns:
            continue
        k = cohen_kappa_score(d.y_true, d[m])
        b = balanced_accuracy_score(d.y_true, d[m])
        lo, hi = boot_ci(d, m, cohen_kappa_score)
        lo2, hi2 = boot_ci(d, m, balanced_accuracy_score)
        ci_rows.append(dict(task=t, model=m, kappa=k, kappa_lo=lo, kappa_hi=hi,
                            bal_acc=b, bal_acc_lo=lo2, bal_acc_hi=hi2))
        p(f"  {t:8s} {m:22s} kappa={k:.3f} [{lo:.3f}, {hi:.3f}]   "
          f"bal_acc={b:.3f} [{lo2:.3f}, {hi2:.3f}]")
pd.DataFrame(ci_rows).to_csv(R / "07_bootstrap_ci.csv", index=False)

p("\nINFERENCE: the watch and radar sleep/wake kappa intervals are compared below.")
kw = [r for r in ci_rows if r["task"] == "A_sleep"]
kr = [r for r in ci_rows if r["task"] == "B_sleep"]
bw = max(kw, key=lambda r: r["kappa"]); br = max(kr, key=lambda r: r["kappa"])
p(f"  best watch : {bw['model']:22s} kappa={bw['kappa']:.3f} "
  f"[{bw['kappa_lo']:.3f}, {bw['kappa_hi']:.3f}]")
p(f"  best radar : {br['model']:22s} kappa={br['kappa']:.3f} "
  f"[{br['kappa_lo']:.3f}, {br['kappa_hi']:.3f}]")
p(f"  intervals overlap: {not (bw['kappa_hi'] < br['kappa_lo'])}")

# ------------------------------------------------------- V2 model comparisons
p("\n" + "=" * 78)
p("V2. ARE MODEL DIFFERENCES REAL? (paired Wilcoxon on per-subject kappa)")
p("=" * 78)
ps = pd.read_csv(R / "02_per_subject_scores.csv")
ps["subject"] = ps["subject"].astype(str)
cmp_rows = []
for t in TASKS:
    d = ps[ps.task == t]
    piv = d.pivot_table(index="subject", columns="model", values="kappa")
    p(f"\n  {t}:")
    for i in range(len(MODELS)):
        for j in range(i + 1, len(MODELS)):
            a, b = MODELS[i], MODELS[j]
            if a not in piv or b not in piv:
                continue
            x, y = piv[a].dropna(), piv[b].dropna()
            idx = x.index.intersection(y.index)
            st, pv = stats.wilcoxon(piv.loc[idx, a], piv.loc[idx, b])
            diff = (piv.loc[idx, a] - piv.loc[idx, b]).mean()
            sig = "*" if pv < 0.05 else " "
            p(f"    {a[:12]:12s} vs {b[:12]:12s} mean d(kappa)={diff:+.4f} "
              f"p={pv:.4f} {sig}")
            cmp_rows.append(dict(task=t, model_a=a, model_b=b, mean_kappa_diff=diff,
                                 wilcoxon_p=pv, significant=pv < 0.05))
pd.DataFrame(cmp_rows).to_csv(R / "08_model_comparisons.csv", index=False)
nsig = sum(1 for r in cmp_rows if r["significant"])
p(f"\n  {nsig}/{len(cmp_rows)} pairwise model differences significant at p<0.05.")

# ------------------------------------------------------ V3 leakage demo (refit)
p("\n" + "=" * 78)
p("V3. LEAKAGE DEMONSTRATION — random-epoch CV vs subject-wise CV")
p("=" * 78)
p("Identical data, identical model. The ONLY change is whether the split")
p("respects subject boundaries. This quantifies the claim in METHODOLOGY.md.\n")
DROP = {"subject", "epoch", "t_sec", "stage_raw", "stage5", "sleep", "stage3", "best_ch"}
leak_rows = []
for tag, fn, target in [("Apple Watch", "apple_epoch_features.csv", "sleep"),
                        ("Bioradar", "radar_epoch_features.csv", "sleep")]:
    df = pd.read_csv(S / fn)
    feats = [c for c in df.columns if c not in DROP and df[c].dtype.kind in "fi"]
    X = df[feats].to_numpy(float); y = df[target].to_numpy(); g = df["subject"].astype(str).to_numpy()
    mod = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()),
                    ("clf", LogisticRegression(max_iter=1000, class_weight="balanced",
                                               random_state=42, n_jobs=-1))])
    for scheme, cv in [("random 5-fold (LEAKY)", KFold(5, shuffle=True, random_state=42)),
                       ("subject-wise 5-fold", GroupKFold(n_splits=5))]:
        yp = np.empty(len(y))
        for tr, te in (cv.split(X, y, g) if scheme.startswith("subject") else cv.split(X, y)):
            yp[te] = mod.fit(X[tr], y[tr]).predict(X[te])
        k = cohen_kappa_score(y, yp); b = balanced_accuracy_score(y, yp)
        leak_rows.append(dict(dataset=tag, scheme=scheme, kappa=k, bal_acc=b))
        p(f"  {tag:12s} {scheme:24s} kappa={k:.4f}  bal_acc={b:.4f}")
ld = pd.DataFrame(leak_rows)
ld.to_csv(R / "09_leakage_check.csv", index=False)
for tag in ld.dataset.unique():
    s = ld[ld.dataset == tag]
    infl = s[s.scheme.str.contains("LEAKY")].kappa.iloc[0] - \
           s[s.scheme.str.contains("subject")].kappa.iloc[0]
    p(f"  -> {tag}: random-epoch splitting inflates kappa by {infl:+.4f}")

# ------------------------------------------------- V4 label-shuffle sanity check
p("\n" + "=" * 78)
p("V4. LABEL-SHUFFLE SANITY CHECK (does the pipeline invent signal?)")
p("=" * 78)
p("Shuffling labels WITHIN each subject destroys the physiology but keeps the")
p("class balance. A valid pipeline must collapse to chance (kappa ~ 0).\n")
for tag, fn in [("Apple Watch", "apple_epoch_features.csv"),
                ("Bioradar", "radar_epoch_features.csv")]:
    df = pd.read_csv(S / fn)
    feats = [c for c in df.columns if c not in DROP and df[c].dtype.kind in "fi"]
    X = df[feats].to_numpy(float); g = df["subject"].astype(str).to_numpy()
    yshuf = df.groupby("subject")["sleep"].transform(
        lambda s: RNG.permutation(s.to_numpy())).to_numpy()
    mod = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()),
                    ("clf", LogisticRegression(max_iter=1000, class_weight="balanced",
                                               random_state=42, n_jobs=-1))])
    yp = np.empty(len(yshuf))
    for tr, te in GroupKFold(n_splits=5).split(X, yshuf, g):
        yp[te] = mod.fit(X[tr], yshuf[tr]).predict(X[te])
    p(f"  {tag:12s} shuffled-label kappa={cohen_kappa_score(yshuf, yp):+.4f}  "
      f"bal_acc={balanced_accuracy_score(yshuf, yp):.4f}   (expected ~0.0 / ~0.5)")

# ------------------------------------------------------------- C1 who fails?
p("\n" + "=" * 78)
p("C1. DOES ACCURACY DEPEND ON WHO THE SUBJECT IS?")
p("=" * 78)
p("The deployment question: does the model fail on the people who sleep worst?\n")

# observed sleep architecture per subject, from ground truth
arch = {}
for t, lab in [("A_sleep", "A"), ("B_sleep", "B")]:
    d = preds[t]
    a = d.groupby("subject").agg(wake_frac=("y_true", lambda s: (s == 0).mean()),
                                 n=("y_true", "size"))
    a["fragmentation"] = d.sort_values(["subject"]).groupby("subject")["y_true"] \
        .apply(lambda s: (s != s.shift()).sum() / len(s))
    arch[t] = a

corr_rows = []
for t in ["A_sleep", "B_sleep"]:
    best = max(MODELS, key=lambda m: cohen_kappa_score(preds[t].y_true, preds[t][m])
               if m in preds[t].columns else -9)
    d = ps[(ps.task == t) & (ps.model == best)].set_index("subject")
    a = arch[t].join(d[["kappa", "balanced_accuracy"]])
    p(f"\n  {t} (best model = {best}), n={len(a)} subjects:")
    for v in ["wake_frac", "fragmentation"]:
        r, pv = stats.spearmanr(a[v], a["kappa"])
        p(f"    kappa vs {v:15s} Spearman r={r:+.3f}  p={pv:.4f}"
          f"{'  *' if pv < 0.05 else ''}")
        corr_rows.append(dict(task=t, model=best, variable=v, spearman_r=r, p=pv))

    if t == "B_sleep":   # clinical metadata available
        sb = pd.read_csv(S / "radar_subject_features.csv")
        sb["subject"] = sb["subject"].astype(str)
        a2 = a.join(sb.set_index("subject")[["Age", "AHI", "BMI", "sleep_eff",
                                             "lmi", "insomniac", "sex_M"]])
        p(f"    -- clinical correlates of per-subject kappa --")
        for v in ["Age", "AHI", "BMI", "sleep_eff", "lmi", "insomniac", "sex_M"]:
            r, pv = stats.spearmanr(a2[v], a2["kappa"], nan_policy="omit")
            p(f"    kappa vs {v:15s} Spearman r={r:+.3f}  p={pv:.4f}"
              f"{'  *' if pv < 0.05 else ''}")
            corr_rows.append(dict(task=t, model=best, variable=v, spearman_r=r, p=pv))
        a2.to_csv(R / "10_subject_accuracy_correlates.csv")
pd.DataFrame(corr_rows).to_csv(R / "11_accuracy_correlations.csv", index=False)

# --------------------------------------------------- C2 errors at transitions
p("\n" + "=" * 78)
p("C2. WHERE DO ERRORS LIVE? (stage-transition boundaries)")
p("=" * 78)
p("Epochs adjacent to a stage change are inherently ambiguous -- even human")
p("scorers disagree there. If errors concentrate at boundaries, the models are")
p("failing where the ground truth is itself soft.\n")
tr_rows = []
for t in TASKS:
    d = preds[t].copy()
    best = max([m for m in MODELS if m in d.columns],
               key=lambda m: cohen_kappa_score(d.y_true, d[m]))
    d["prev"] = d.groupby("subject")["y_true"].shift()
    d["next"] = d.groupby("subject")["y_true"].shift(-1)
    d["boundary"] = ((d.y_true != d.prev) | (d.y_true != d["next"])) & d.prev.notna() & d["next"].notna()
    d["correct"] = d.y_true.astype(str) == d[best].astype(str)
    acc_b = d[d.boundary].correct.mean(); acc_i = d[~d.boundary].correct.mean()
    nb = int(d.boundary.sum())
    p(f"  {t:8s} ({best[:16]:16s}): boundary acc={acc_b:.4f} (n={nb:5d})  "
      f"interior acc={acc_i:.4f} (n={int((~d.boundary).sum()):5d})  "
      f"gap={acc_i-acc_b:+.4f}")
    tr_rows.append(dict(task=t, model=best, boundary_acc=acc_b, interior_acc=acc_i,
                        gap=acc_i - acc_b, n_boundary=nb))
pd.DataFrame(tr_rows).to_csv(R / "12_transition_errors.csv", index=False)

# ------------------------------------------------------- C3 feature effect sizes
p("\n" + "=" * 78)
p("C3. FEATURE EFFECT SIZES BY STAGE (Cohen's d, Wake vs Sleep)")
p("=" * 78)
eff = []
for tag, fn, cols in [
    ("Watch", "apple_epoch_features.csv",
     ["mo_act_log", "mo_enmo_mean", "hr_z", "hr_absdiff_mean", "mo_still_frac"]),
    ("Radar", "radar_epoch_features.csv",
     ["td_act_mean", "rel_resp_best", "resp_env_cv_best", "resp_peak_hz_best",
      "rel_card_mean", "bp_mov_mean", "spec_entropy_mean", "resp_amp_drop_best"])]:
    df = pd.read_csv(S / fn)
    w = df[df.sleep == 0]; s = df[df.sleep == 1]
    p(f"\n  {tag}:")
    for c in cols:
        if c not in df.columns:
            continue
        a, b = w[c].dropna(), s[c].dropna()
        sd = np.sqrt(((len(a)-1)*a.var() + (len(b)-1)*b.var()) / (len(a)+len(b)-2))
        dd = (a.mean() - b.mean()) / sd if sd > 0 else np.nan
        p(f"    {c:24s} Wake={a.mean():+9.4f}  Sleep={b.mean():+9.4f}  "
          f"Cohen's d={dd:+.3f}")
        eff.append(dict(sensor=tag, feature=c, wake_mean=a.mean(),
                        sleep_mean=b.mean(), cohens_d=dd))
pd.DataFrame(eff).to_csv(R / "13_feature_effect_sizes.csv", index=False)

# --------------------------------------------------------------- C4 redundancy
p("\n" + "=" * 78)
p("C4. FEATURE REDUNDANCY")
p("=" * 78)
for tag, fn in [("Watch", "apple_epoch_features.csv"), ("Radar", "radar_epoch_features.csv")]:
    df = pd.read_csv(S / fn)
    feats = [c for c in df.columns if c not in DROP and df[c].dtype.kind in "fi"]
    cm = np.array(df[feats].corr().abs().to_numpy(), copy=True)
    np.fill_diagonal(cm, 0)
    hi = (cm > 0.95).sum() / 2
    ev = np.linalg.eigvalsh(np.nan_to_num(df[feats].corr().to_numpy(), nan=0))[::-1]
    ev = ev[ev > 0]; cumv = np.cumsum(ev) / ev.sum()
    n90 = int(np.searchsorted(cumv, 0.90) + 1)
    p(f"  {tag:6s} {len(feats):3d} features | pairs with |r|>0.95: {int(hi):4d} | "
      f"PCs for 90% variance: {n90}")

(R / "14_deep_analysis_report.txt").write_text("\n".join(rep), encoding="utf-8")
print("\nwrote", R / "14_deep_analysis_report.txt")
