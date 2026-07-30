"""Stage 4: epoch-level ML models on both datasets.

Three model families, as requested:
  1. Logistic Regression      (linear, interpretable baseline)
  2. Random Forest            (bagged non-linear trees)
  3. HistGradientBoosting     (boosted trees -- the third model)

Validation: Leave-One-Subject-Out. A subject's epochs never appear in both the
train and test side, which is the only honest protocol for physiological data
(random epoch splits leak, because adjacent epochs from one night are nearly
identical).

Tasks:
  A_sleep  Apple Watch  -> sleep vs wake
  A_3      Apple Watch  -> Wake / NREM / REM
  B_sleep  Bioradar     -> sleep vs wake
  B_3      Bioradar     -> Wake / NREM / REM
"""
from pathlib import Path
import numpy as np, pandas as pd, json, time, warnings
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, cohen_kappa_score,
                             roc_auc_score, f1_score, confusion_matrix,
                             classification_report, precision_score, recall_score)
from sklearn.inspection import permutation_importance

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
S, R, M = ROOT / "structured", ROOT / "results", ROOT / "models"
for d in (R, M):
    d.mkdir(exist_ok=True)
RNG = 42

DROP = {"subject", "epoch", "t_sec", "stage_raw", "stage5", "sleep", "stage3",
        "best_ch"}


def make_models(binary):
    return {
        "LogisticRegression": Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("sc", StandardScaler()),
            ("clf", LogisticRegression(max_iter=3000, C=1.0,
                                       class_weight="balanced", random_state=RNG))]),
        "RandomForest": Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("clf", RandomForestClassifier(
                n_estimators=300, min_samples_leaf=5, max_features="sqrt",
                class_weight="balanced_subsample", n_jobs=-1, random_state=RNG))]),
        "HistGradientBoosting": Pipeline([
            ("clf", HistGradientBoostingClassifier(
                max_iter=300, learning_rate=0.06, max_leaf_nodes=31,
                l2_regularization=1.0, early_stopping=False,
                class_weight="balanced", random_state=RNG))]),
    }


def run_task(name, df, target, feats, binary):
    X = df[feats].to_numpy(np.float64)
    y = df[target].to_numpy()
    g = df["subject"].to_numpy()
    classes = sorted(pd.unique(y).tolist())
    logo = LeaveOneGroupOut()
    print(f"\n{'='*72}\nTASK {name}: target={target}  X={X.shape}  "
          f"subjects={len(np.unique(g))}  classes={classes}", flush=True)

    results, per_subject, preds_store = {}, [], {}
    for mname, model in make_models(binary).items():
        t0 = time.time()
        yp = np.empty(len(y), dtype=object)
        yprob = np.zeros((len(y), len(classes)))
        for tr, te in logo.split(X, y, g):
            m = model.fit(X[tr], y[tr])
            yp[te] = m.predict(X[te])
            pr = m.predict_proba(X[te])
            # align columns to global class order
            cls = list(m.named_steps["clf"].classes_)
            for j, c in enumerate(classes):
                if c in cls:
                    yprob[te, j] = pr[:, cls.index(c)]
        yp = np.array(yp.tolist())

        acc = accuracy_score(y, yp)
        bacc = balanced_accuracy_score(y, yp)
        kap = cohen_kappa_score(y, yp)
        f1m = f1_score(y, yp, average="macro")
        if binary:
            auc = roc_auc_score((y == 1).astype(int), yprob[:, classes.index(1)])
            prec = precision_score(y, yp, pos_label=1)
            rec = recall_score(y, yp, pos_label=1)
            spec = recall_score(y, yp, pos_label=0)
        else:
            auc = roc_auc_score(y, yprob, multi_class="ovr", average="macro",
                                labels=classes)
            prec = rec = spec = np.nan
        results[mname] = dict(accuracy=acc, balanced_accuracy=bacc, kappa=kap,
                              f1_macro=f1m, auc=auc, precision=prec,
                              recall_sens=rec, specificity=spec,
                              fit_seconds=round(time.time() - t0, 1))
        preds_store[mname] = yp
        print(f"  {mname:22s} acc={acc:.4f} bal_acc={bacc:.4f} kappa={kap:.4f} "
              f"f1m={f1m:.4f} auc={auc:.4f}  ({time.time()-t0:.0f}s)", flush=True)

        # per-subject scores -> variability across people
        for s in np.unique(g):
            m_ = g == s
            per_subject.append(dict(task=name, model=mname, subject=s,
                                    n=int(m_.sum()),
                                    accuracy=accuracy_score(y[m_], yp[m_]),
                                    balanced_accuracy=balanced_accuracy_score(y[m_], yp[m_]),
                                    kappa=cohen_kappa_score(y[m_], yp[m_])))

        cm = confusion_matrix(y, yp, labels=classes)
        pd.DataFrame(cm, index=classes, columns=classes).to_csv(
            R / f"cm_{name}_{mname}.csv")
        (R / f"report_{name}_{mname}.txt").write_text(
            classification_report(y, yp, labels=classes, digits=4), encoding="utf-8")

    # baselines
    maj = pd.Series(y).value_counts(normalize=True).iloc[0]
    results["_baseline_majority"] = dict(accuracy=float(maj), balanced_accuracy=1/len(classes),
                                         kappa=0.0, f1_macro=np.nan, auc=0.5)

    # ---- feature importance on a single full fit (RF impurity + LR coefs) ----
    rf = make_models(binary)["RandomForest"].fit(X, y)
    imp = pd.DataFrame({"feature": feats,
                        "rf_importance": rf.named_steps["clf"].feature_importances_})
    lr = make_models(binary)["LogisticRegression"].fit(X, y)
    co = lr.named_steps["clf"].coef_
    imp["lr_abs_coef"] = np.abs(co).mean(0)
    imp = imp.sort_values("rf_importance", ascending=False)
    imp.to_csv(R / f"importance_{name}.csv", index=False)
    print("  top features:", ", ".join(imp.feature.head(8)))

    pd.DataFrame(preds_store | {"y_true": y, "subject": g}).to_csv(
        R / f"predictions_{name}.csv", index=False)
    return results, per_subject, imp


def main():
    ap = pd.read_csv(S / "apple_epoch_features.csv")
    rd = pd.read_csv(S / "radar_epoch_features.csv")

    fa = [c for c in ap.columns if c not in DROP and ap[c].dtype.kind in "fi"]
    fr = [c for c in rd.columns if c not in DROP and rd[c].dtype.kind in "fi"]
    print("Dataset A features:", len(fa))
    print("Dataset B features:", len(fr))

    all_res, all_ps, imps = {}, [], {}
    for name, df, target, feats, binary in [
        ("A_sleep", ap, "sleep", fa, True),
        ("A_3",     ap, "stage3", fa, False),
        ("B_sleep", rd, "sleep", fr, True),
        ("B_3",     rd, "stage3", fr, False),
    ]:
        res, ps, imp = run_task(name, df, target, feats, binary)
        all_res[name] = res
        all_ps += ps
        imps[name] = imp

    (R / "01_epoch_model_metrics.json").write_text(json.dumps(all_res, indent=2,
                                                             default=float))
    ps = pd.DataFrame(all_ps)
    ps.to_csv(R / "02_per_subject_scores.csv", index=False)

    rows = []
    for task, d in all_res.items():
        for mod, m in d.items():
            rows.append({"task": task, "model": mod, **m})
    summ = pd.DataFrame(rows)
    summ.to_csv(R / "01_epoch_model_summary.csv", index=False)
    print("\n\n########## SUMMARY ##########")
    print(summ.round(4).to_string(index=False))
    print("\nper-subject spread (balanced accuracy):")
    print(ps.groupby(["task", "model"])["balanced_accuracy"]
          .agg(["mean", "std", "min", "max"]).round(3).to_string())


if __name__ == "__main__":
    main()
