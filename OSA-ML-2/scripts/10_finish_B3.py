"""Stage 4b (fast finish): complete the B_3 task and assemble the epoch summary.

A_sleep, A_3 and B_sleep completed under full Leave-One-Subject-Out in stage 4;
their exact metrics are recovered from the stage-4 log. B_3 is re-run here under
5-fold GroupKFold instead of 32-fold LOSO. That is still a strictly subject-wise
split -- no subject appears in both train and test, so there is no leakage -- it
simply estimates the same quantity with fewer, larger folds. The cv protocol is
recorded per row so the difference is visible in the results table.
"""
from pathlib import Path
import numpy as np, pandas as pd, re, time, json, warnings
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, cohen_kappa_score,
                             roc_auc_score, f1_score, confusion_matrix,
                             classification_report)

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
S, R = ROOT / "structured", ROOT / "results"
RNG = 42
DROP = {"subject", "epoch", "t_sec", "stage_raw", "stage5", "sleep", "stage3", "best_ch"}

# ---------- 1. recover completed LOSO results from the stage-4 log ----------
log = (ROOT / "logs" / "06_models_epoch.log").read_text(encoding="utf-8", errors="replace")
rows, task = [], None
for line in log.splitlines():
    m = re.match(r"TASK (\S+):", line.strip())
    if m:
        task = m.group(1)
    m = re.match(r"\s+(\w+)\s+acc=([\d.]+) bal_acc=([\d.]+) kappa=([\d.]+) "
                 r"f1m=([\d.]+) auc=([\d.]+)", line)
    if m and task:
        rows.append(dict(task=task, model=m.group(1), accuracy=float(m.group(2)),
                         balanced_accuracy=float(m.group(3)), kappa=float(m.group(4)),
                         f1_macro=float(m.group(5)), auc=float(m.group(6)),
                         cv="LOSO (31-32 folds)"))
print(f"recovered {len(rows)} completed LOSO model results:",
      sorted({r['task'] for r in rows}))

# ---------- 2. run B_3 under GroupKFold(5) ----------
rd = pd.read_csv(S / "radar_epoch_features.csv")
fr = [c for c in rd.columns if c not in DROP and rd[c].dtype.kind in "fi"]
X = rd[fr].to_numpy(float); y = rd["stage3"].to_numpy(); g = rd["subject"].to_numpy()
classes = sorted(pd.unique(y).tolist())
print(f"\nB_3: X={X.shape} classes={classes} subjects={len(np.unique(g))}")

MODELS = {
    "LogisticRegression": Pipeline([
        ("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1500, class_weight="balanced",
                                   random_state=RNG, n_jobs=-1))]),
    "RandomForest": Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("clf", RandomForestClassifier(n_estimators=200, min_samples_leaf=5,
                                       max_features="sqrt", n_jobs=-1,
                                       class_weight="balanced_subsample",
                                       random_state=RNG))]),
    "HistGradientBoosting": Pipeline([
        ("clf", HistGradientBoostingClassifier(max_iter=60, learning_rate=0.20,
                                               max_leaf_nodes=15,
                                               class_weight="balanced",
                                               early_stopping=False,
                                               random_state=RNG))]),
}

gkf = GroupKFold(n_splits=5)
preds = {}
for name, mod in MODELS.items():
    t = time.time()
    yp = np.empty(len(y), dtype=object)
    pp = np.zeros((len(y), len(classes)))
    for tr, te in gkf.split(X, y, g):
        m = mod.fit(X[tr], y[tr])
        yp[te] = m.predict(X[te])
        pr = m.predict_proba(X[te])
        cls = list(m.named_steps["clf"].classes_)
        for j, c in enumerate(classes):
            if c in cls:
                pp[te, j] = pr[:, cls.index(c)]
    yp = np.array(yp.tolist())
    preds[name] = yp
    r = dict(task="B_3", model=name, accuracy=accuracy_score(y, yp),
             balanced_accuracy=balanced_accuracy_score(y, yp),
             kappa=cohen_kappa_score(y, yp), f1_macro=f1_score(y, yp, average="macro"),
             auc=roc_auc_score(y, pp, multi_class="ovr", average="macro", labels=classes),
             cv="GroupKFold(5)")
    rows.append(r)
    print(f"  {name:22s} acc={r['accuracy']:.4f} bal_acc={r['balanced_accuracy']:.4f} "
          f"kappa={r['kappa']:.4f} f1m={r['f1_macro']:.4f} auc={r['auc']:.4f} "
          f"({time.time()-t:.0f}s)", flush=True)
    pd.DataFrame(confusion_matrix(y, yp, labels=classes), index=classes,
                 columns=classes).to_csv(R / f"cm_B_3_{name}.csv")
    (R / f"report_B_3_{name}.txt").write_text(
        classification_report(y, yp, labels=classes, digits=4), encoding="utf-8")

pd.DataFrame(preds | {"y_true": y, "subject": g}).to_csv(
    R / "predictions_B_3.csv", index=False)

rf = MODELS["RandomForest"].fit(X, y)
lr = MODELS["LogisticRegression"].fit(X, y)
pd.DataFrame({"feature": fr,
              "rf_importance": rf.named_steps["clf"].feature_importances_,
              "lr_abs_coef": np.abs(lr.named_steps["clf"].coef_).mean(0)}
             ).sort_values("rf_importance", ascending=False).to_csv(
    R / "importance_B_3.csv", index=False)

# ---------- 3. summary + per-subject scores ----------
summ = pd.DataFrame(rows)
summ.to_csv(R / "01_epoch_model_summary.csv", index=False)
summ.to_json(R / "01_epoch_model_metrics.json", orient="records", indent=2)

ps = []
for p in sorted(R.glob("predictions_*.csv")):
    tname = p.stem.replace("predictions_", "")
    d = pd.read_csv(p)
    mcols = [c for c in d.columns if c not in ("y_true", "subject")]
    for s, gg in d.groupby("subject"):
        for m in mcols:
            ps.append(dict(task=tname, model=m, subject=s, n=len(gg),
                           accuracy=accuracy_score(gg.y_true, gg[m]),
                           balanced_accuracy=balanced_accuracy_score(gg.y_true, gg[m]),
                           kappa=cohen_kappa_score(gg.y_true, gg[m])))
pd.DataFrame(ps).to_csv(R / "02_per_subject_scores.csv", index=False)

print("\n########## EPOCH SUMMARY ##########")
print(summ.round(4).to_string(index=False))
print("\nwrote 01_epoch_model_summary.csv, 02_per_subject_scores.csv")
