"""Stage 6: ablation study -- how much signal is real physiology?

The stage-4 importances were dominated by t_frac / t_hours (elapsed time in the
recording). That feature is a legitimate circadian proxy but it also encodes the
trivial prior "people are asleep in the middle of the night". If the models lean
on it, reported accuracy overstates what a sensor could achieve on an unknown
schedule. This script re-runs LOSO with feature groups removed to quantify that,
and to compare sensing modalities head to head.
"""
from pathlib import Path
import numpy as np, pandas as pd, json, warnings, time
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold
from sklearn.metrics import (accuracy_score, balanced_accuracy_score,
                             cohen_kappa_score, roc_auc_score, f1_score)

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
S, R = ROOT / "structured", ROOT / "results"
RNG = 42
DROP = {"subject", "epoch", "t_sec", "stage_raw", "stage5", "sleep", "stage3",
        "best_ch"}

MODELS = {
    "LogisticRegression": lambda: Pipeline([
        ("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1200, class_weight="balanced",
                                   random_state=RNG))]),
    "RandomForest": lambda: Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("clf", RandomForestClassifier(n_estimators=120, min_samples_leaf=5,
                                       max_features="sqrt", n_jobs=-1,
                                       class_weight="balanced_subsample",
                                       random_state=RNG))]),
}


def loso(df, feats, target):
    X = df[feats].to_numpy(float); y = df[target].to_numpy(); g = df["subject"].to_numpy()
    out = {}
    for name, mk in MODELS.items():
        yp = np.empty(len(y)); pp = np.zeros(len(y))
        for tr, te in GroupKFold(n_splits=5).split(X, y, g):
            m = mk().fit(X[tr], y[tr])
            yp[te] = m.predict(X[te])
            pp[te] = m.predict_proba(X[te])[:, list(m.named_steps["clf"].classes_).index(1)]
        out[name] = dict(accuracy=accuracy_score(y, yp),
                         balanced_accuracy=balanced_accuracy_score(y, yp),
                         kappa=cohen_kappa_score(y, yp),
                         f1_macro=f1_score(y, yp, average="macro"),
                         auc=roc_auc_score(y, pp))
    return out


ap = pd.read_csv(S / "apple_epoch_features.csv")
rd = pd.read_csv(S / "radar_epoch_features.csv")
fa = [c for c in ap.columns if c not in DROP and ap[c].dtype.kind in "fi"]
fr = [c for c in rd.columns if c not in DROP and rd[c].dtype.kind in "fi"]

TIME_A = [c for c in fa if c.startswith("t_")]
MOTION_A = [c for c in fa if c.startswith(("mo_", "enmo")) or c == "steps"]
HR_A = [c for c in fa if c.startswith("hr_")]

TIME_B = [c for c in fr if c.startswith("t_")]
RESP_B = [c for c in fr if "resp" in c]
MOV_B = [c for c in fr if c.startswith("td_") or "mov" in c or "_mov" in c]
CARD_B = [c for c in fr if "card" in c]

SETS = [
    ("A_sleep", ap, "sleep", "all features",            fa),
    ("A_sleep", ap, "sleep", "no elapsed-time",         [c for c in fa if c not in TIME_A]),
    ("A_sleep", ap, "sleep", "motion only",             MOTION_A),
    ("A_sleep", ap, "sleep", "heart rate only",         HR_A),
    ("A_sleep", ap, "sleep", "elapsed-time ONLY",       TIME_A),
    ("B_sleep", rd, "sleep", "all features",            fr),
    ("B_sleep", rd, "sleep", "no elapsed-time",         [c for c in fr if c not in TIME_B]),
    ("B_sleep", rd, "sleep", "respiration only",        RESP_B),
    ("B_sleep", rd, "sleep", "movement only",           MOV_B),
    ("B_sleep", rd, "sleep", "cardiac only",            CARD_B),
    ("B_sleep", rd, "sleep", "elapsed-time ONLY",       TIME_B),
]

rows = []
for task, df, target, label, feats in SETS:
    feats = [c for c in feats if c in df.columns]
    if not feats:
        continue
    t = time.time()
    res = loso(df, feats, target)
    for m, v in res.items():
        rows.append(dict(task=task, feature_set=label, n_features=len(feats),
                         model=m, **v))
    best = max(res.items(), key=lambda kv: kv[1]["balanced_accuracy"])
    print(f"{task:8s} {label:20s} nf={len(feats):3d}  best={best[0]:20s} "
          f"bal_acc={best[1]['balanced_accuracy']:.4f} auc={best[1]['auc']:.4f} "
          f"({time.time()-t:.0f}s)", flush=True)

out = pd.DataFrame(rows)
out["cv"] = "GroupKFold(5), subject-wise"
out.to_csv(R / "06_ablation.csv", index=False)
print("\n" + out.round(4).to_string(index=False))
print("\nwrote", R / "06_ablation.csv")
