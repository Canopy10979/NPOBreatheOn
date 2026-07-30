"""Stage 5: subject-level clinical modelling on Dataset B (n = 32).

IMPORTANT CONTEXT (established in stage 3): every subject in this cohort has
AHI < 5, i.e. NOT ONE meets the clinical threshold for obstructive sleep apnoea.
A subject-level OSA classifier is therefore unidentifiable. What we can honestly
ask instead is:

  T1  regression: do radar-derived night features track sub-clinical AHI?
  T2  classification: high vs low AHI within this normal range (median split)
  T3  classification: insomnia label (4 positives -- reported, heavily caveated)
  T4  regression: sleep efficiency (a well-populated continuous target)

n = 32 with ~590 candidate features means feature selection MUST happen inside
each CV fold, and every result needs a permutation test, otherwise the numbers
are meaningless. Both are done here.
"""
from pathlib import Path
import numpy as np, pandas as pd, json, warnings
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import (RandomForestClassifier, RandomForestRegressor,
                              HistGradientBoostingClassifier,
                              HistGradientBoostingRegressor)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.feature_selection import SelectKBest, f_regression, f_classif
from sklearn.model_selection import LeaveOneOut, cross_val_predict, StratifiedKFold
from sklearn.metrics import (mean_absolute_error, r2_score, roc_auc_score,
                             accuracy_score, balanced_accuracy_score)
from scipy import stats

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
S, R = ROOT / "structured", ROOT / "results"
R.mkdir(exist_ok=True)
RNG = 42
K = 8                     # features selected inside each fold
N_PERM = 20               # permutations for the null distribution
# n=32 means model capacity is irrelevant; these are kept small purely so the
# permutation nulls (the part that makes the numbers interpretable) stay cheap.

sb = pd.read_csv(S / "radar_subject_features.csv")
CLIN = {"Age", "AHI", "BMI", "sleep_eff", "lmi", "insomniac", "sex_M", "osa",
        "osa_mod", "Sex", "subject", "n_epochs"}
ARCH = [c for c in sb.columns if c.startswith("frac_")] + ["stage_trans_rate"]
RADAR = [c for c in sb.columns if c not in CLIN and c not in ARCH
         and sb[c].dtype.kind == "f"]
print(f"n subjects={len(sb)}  radar night-features={len(RADAR)}  "
      f"architecture-features={len(ARCH)}")

rep = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); rep.append(s)


def reg_models():
    return {
        "Ridge(linear)": Pipeline([
            ("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()),
            ("sel", SelectKBest(f_regression, k=K)), ("m", Ridge(alpha=10.0))]),
        "RandomForest": Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("sel", SelectKBest(f_regression, k=K)),
            ("m", RandomForestRegressor(n_estimators=60, min_samples_leaf=2,
                                        random_state=RNG, n_jobs=1))]),
        "HistGradientBoosting": Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("sel", SelectKBest(f_regression, k=K)),
            ("m", HistGradientBoostingRegressor(max_iter=40, learning_rate=0.15,
                                                max_leaf_nodes=5,
                                                early_stopping=False,
                                                random_state=RNG))]),
    }


def clf_models():
    return {
        "LogisticRegression": Pipeline([
            ("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()),
            ("sel", SelectKBest(f_classif, k=K)),
            ("m", LogisticRegression(max_iter=5000, C=0.5,
                                     class_weight="balanced", random_state=RNG))]),
        "RandomForest": Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("sel", SelectKBest(f_classif, k=K)),
            ("m", RandomForestClassifier(n_estimators=60, min_samples_leaf=2,
                                         class_weight="balanced",
                                         random_state=RNG, n_jobs=1))]),
        "HistGradientBoosting": Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("sel", SelectKBest(f_classif, k=K)),
            ("m", HistGradientBoostingClassifier(max_iter=40, learning_rate=0.15,
                                                 max_leaf_nodes=5,
                                                 early_stopping=False,
                                                 class_weight="balanced",
                                                 random_state=RNG))]),
    }


def perm_test(fn, X, y, obs, n=200, better="high"):
    """Null distribution by shuffling y."""
    rng = np.random.default_rng(RNG)
    null = []
    for _ in range(n):
        null.append(fn(X, rng.permutation(y)))
    null = np.array(null)
    pv = ((null >= obs).sum() + 1) / (n + 1) if better == "high" else \
         ((null <= obs).sum() + 1) / (n + 1)
    return float(pv), float(null.mean()), float(null.std())


rows = []

def run_reg(tag, feats, target):
    X = sb[feats].to_numpy(float)
    y = sb[target].to_numpy(float)
    ok = ~np.isnan(y)
    X, y = X[ok], y[ok]
    p(f"\n--- REGRESSION {tag}: target={target}  X={X.shape}")
    p(f"    target: mean={y.mean():.2f} sd={y.std():.2f} range=[{y.min():.2f},{y.max():.2f}]")
    for name, mod in reg_models().items():
        yp = cross_val_predict(mod, X, y, cv=LeaveOneOut(), n_jobs=1)
        r2 = r2_score(y, yp); mae = mean_absolute_error(y, yp)
        r, pr = stats.pearsonr(y, yp)
        base = mean_absolute_error(y, np.full_like(y, np.median(y)))
        f = lambda Xa, ya: r2_score(ya, cross_val_predict(mod, Xa, ya,
                                                          cv=LeaveOneOut(), n_jobs=1))
        pv, nm, ns = perm_test(f, X, y, r2, n=N_PERM)
        p(f"  {name:22s} R2={r2:+.3f}  MAE={mae:.3f} (median-baseline MAE={base:.3f})"
          f"  pearson r={r:+.3f} (p={pr:.3f})  perm-p={pv:.3f} [null R2={nm:+.3f}]")
        rows.append(dict(task=tag, target=target, kind="regression", model=name,
                         r2=r2, mae=mae, baseline_mae=base, pearson_r=r,
                         pearson_p=pr, perm_p=pv, null_r2_mean=nm))


def run_clf(tag, feats, target, ybin=None):
    X = sb[feats].to_numpy(float)
    y = sb[target].to_numpy() if ybin is None else ybin
    p(f"\n--- CLASSIFICATION {tag}: target={target}  X={X.shape}  "
      f"positives={int(np.sum(y))}/{len(y)}")
    cv = StratifiedKFold(n_splits=min(8, int(min(np.bincount(y)))), shuffle=True,
                         random_state=RNG)
    for name, mod in clf_models().items():
        pr = cross_val_predict(mod, X, y, cv=cv, method="predict_proba", n_jobs=1)[:, 1]
        yp = (pr >= 0.5).astype(int)
        auc = roc_auc_score(y, pr); bacc = balanced_accuracy_score(y, yp)
        f = lambda Xa, ya: roc_auc_score(ya, cross_val_predict(
            mod, Xa, ya, cv=StratifiedKFold(n_splits=cv.n_splits, shuffle=True,
                                            random_state=RNG),
            method="predict_proba", n_jobs=1)[:, 1])
        pv, nm, ns = perm_test(f, X, y, auc, n=N_PERM)
        p(f"  {name:22s} AUC={auc:.3f}  bal_acc={bacc:.3f}  "
          f"perm-p={pv:.3f} [null AUC={nm:.3f}+-{ns:.3f}]")
        rows.append(dict(task=tag, target=target, kind="classification", model=name,
                         auc=auc, balanced_accuracy=bacc, perm_p=pv,
                         null_auc_mean=nm, n_pos=int(np.sum(y))))


p("=" * 72)
p("SUBJECT-LEVEL MODELLING (Dataset B, n=32)")
p("=" * 72)
p("COHORT CAVEAT: AHI range is 0.0-4.9. Zero subjects reach the AHI>=5")
p("clinical OSA threshold, so no OSA-vs-control model is possible. Targets")
p("below are sub-clinical proxies and must be read as exploratory.")

# T1: AHI regression from radar features
run_reg("T1_AHI_radar", RADAR, "AHI")
# T1b: AHI regression from radar + demographics
run_reg("T1b_AHI_radar+demo", RADAR + ["Age", "BMI", "sex_M"], "AHI")
# T1c: demographics only (is radar adding anything?)
run_reg("T1c_AHI_demo_only", ["Age", "BMI", "sex_M"], "AHI")
# T2: high vs low AHI (median split)
med = sb["AHI"].median()
run_clf("T2_AHI_highlow", RADAR, f"AHI>{med}", ybin=(sb["AHI"] > med).astype(int).to_numpy())
# T3: insomnia
run_clf("T3_insomnia", RADAR, "insomniac", ybin=sb["insomniac"].astype(int).to_numpy())
# T4: sleep efficiency regression
run_reg("T4_sleepeff_radar", RADAR, "sleep_eff")
# T5: obesity (BMI>=30) -- sanity check that radar sees body habitus
run_clf("T5_obesity", RADAR, "BMI>=30", ybin=(sb["BMI"] >= 30).astype(int).to_numpy())

df = pd.DataFrame(rows)
df.to_csv(R / "04_subject_model_metrics.csv", index=False)

# univariate association screen: which single features track AHI at all?
p("\n" + "=" * 72)
p("UNIVARIATE SCREEN: Spearman correlation of each radar night-feature with AHI")
cors = []
for c in RADAR:
    v = sb[c].to_numpy(float)
    if np.std(v) < 1e-12 or np.isnan(v).any():
        continue
    r, pv = stats.spearmanr(v, sb["AHI"])
    cors.append((c, r, pv))
cd = pd.DataFrame(cors, columns=["feature", "spearman_r", "p"]).dropna()
cd["p_bonferroni"] = np.minimum(1.0, cd["p"] * len(cd))
cd = cd.reindex(cd.spearman_r.abs().sort_values(ascending=False).index)
cd.to_csv(R / "05_ahi_univariate_screen.csv", index=False)
p(cd.head(15).to_string(index=False))
p(f"\nfeatures tested: {len(cd)}   raw p<0.05: {(cd.p<0.05).sum()}   "
  f"expected by chance: {0.05*len(cd):.1f}   survive Bonferroni: "
  f"{(cd.p_bonferroni<0.05).sum()}")

(R / "04_subject_level_report.txt").write_text("\n".join(rep), encoding="utf-8")
print("\nwrote", R / "04_subject_level_report.txt")
