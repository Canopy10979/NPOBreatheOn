"""Stage 7: figures summarising all results."""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
R, F, S = ROOT / "results", ROOT / "figures", ROOT / "structured"
F.mkdir(exist_ok=True)
plt.rcParams.update({"figure.dpi": 130, "font.size": 9, "axes.grid": True,
                     "grid.alpha": .3, "axes.spines.top": False,
                     "axes.spines.right": False})
C = {"LogisticRegression": "#4C72B0", "RandomForest": "#DD8452",
     "HistGradientBoosting": "#55A868"}

# ---- 1. model comparison across tasks ----
summ = pd.read_csv(R / "01_epoch_model_summary.csv")
summ = summ[~summ.model.str.startswith("_")]
tasks = list(dict.fromkeys(summ.task))
mets = ["balanced_accuracy", "kappa", "auc", "f1_macro"]
fig, axes = plt.subplots(1, 4, figsize=(14, 3.6))
for ax, met in zip(axes, mets):
    w = 0.26
    for i, m in enumerate(C):
        v = [summ[(summ.task == t) & (summ.model == m)][met].values for t in tasks]
        v = [x[0] if len(x) else np.nan for x in v]
        ax.bar(np.arange(len(tasks)) + (i - 1) * w, v, w, label=m, color=C[m])
    ax.set_xticks(range(len(tasks))); ax.set_xticklabels(tasks, rotation=20)
    ax.set_title(met); ax.set_ylim(0, 1)
axes[0].legend(fontsize=7, loc="lower right")
fig.suptitle("Leave-One-Subject-Out performance by model and task", y=1.02)
fig.tight_layout(); fig.savefig(F / "fig1_model_comparison.png", bbox_inches="tight")
plt.close(fig)

# ---- 2. per-subject variability ----
ps = pd.read_csv(R / "02_per_subject_scores.csv")
fig, axes = plt.subplots(1, len(tasks), figsize=(3.4 * len(tasks), 3.4), sharey=True)
for ax, t in zip(np.atleast_1d(axes), tasks):
    d = ps[ps.task == t]
    data = [d[d.model == m]["balanced_accuracy"].dropna().values for m in C]
    bp = ax.boxplot(data, tick_labels=[m[:4] for m in C], patch_artist=True, widths=.6)
    for patch, m in zip(bp["boxes"], C):
        patch.set_facecolor(C[m]); patch.set_alpha(.75)
    for j, dd in enumerate(data, 1):
        ax.scatter(np.random.normal(j, .05, len(dd)), dd, s=9, c="k", alpha=.5, zorder=3)
    ax.set_title(t); ax.axhline(0.5, ls="--", c="r", lw=.8)
np.atleast_1d(axes)[0].set_ylabel("balanced accuracy (per subject)")
fig.suptitle("Between-subject variability — each dot is one person's night", y=1.02)
fig.tight_layout(); fig.savefig(F / "fig2_per_subject.png", bbox_inches="tight")
plt.close(fig)

# ---- 3. confusion matrices (best model per task) ----
best = summ.loc[summ.groupby("task")["balanced_accuracy"].idxmax()]
fig, axes = plt.subplots(1, len(best), figsize=(3.3 * len(best), 3.1))
for ax, (_, r) in zip(np.atleast_1d(axes), best.iterrows()):
    cm = pd.read_csv(R / f"cm_{r.task}_{r.model}.csv", index_col=0)
    n = cm.to_numpy().astype(float)
    nn = n / n.sum(1, keepdims=True)
    im = ax.imshow(nn, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(cm))); ax.set_xticklabels(cm.columns, rotation=45)
    ax.set_yticks(range(len(cm))); ax.set_yticklabels(cm.index)
    for i in range(len(cm)):
        for j in range(len(cm)):
            ax.text(j, i, f"{nn[i,j]:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if nn[i, j] > .5 else "black")
    ax.set_title(f"{r.task}\n{r.model}", fontsize=8)
    ax.set_xlabel("predicted"); ax.set_ylabel("true"); ax.grid(False)
fig.suptitle("Row-normalised confusion matrices (best model per task)", y=1.03)
fig.tight_layout(); fig.savefig(F / "fig3_confusion.png", bbox_inches="tight")
plt.close(fig)

# ---- 4. ablation ----
ab = Path(R / "06_ablation.csv")
if ab.exists():
    a = pd.read_csv(ab)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4))
    for ax, t in zip(axes, ["A_sleep", "B_sleep"]):
        d = a[a.task == t]
        sets = list(dict.fromkeys(d.feature_set))
        w = .26
        for i, m in enumerate(C):
            v = [d[(d.feature_set == s) & (d.model == m)]["balanced_accuracy"].values
                 for s in sets]
            v = [x[0] if len(x) else np.nan for x in v]
            ax.bar(np.arange(len(sets)) + (i - 1) * w, v, w, label=m, color=C[m])
        ax.set_xticks(range(len(sets)))
        ax.set_xticklabels(sets, rotation=25, ha="right")
        ax.set_ylim(.4, 1); ax.axhline(.5, ls="--", c="r", lw=.8)
        ax.set_title(f"{t} — feature ablation"); ax.set_ylabel("balanced accuracy")
    axes[0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(F / "fig4_ablation.png", bbox_inches="tight")
    plt.close(fig)

# ---- 5. feature importance ----
figs = sorted(R.glob("importance_*.csv"))
fig, axes = plt.subplots(1, len(figs), figsize=(3.6 * len(figs), 4.2))
for ax, p in zip(np.atleast_1d(axes), figs):
    d = pd.read_csv(p).head(12)[::-1]
    ax.barh(d.feature, d.rf_importance, color="#4C72B0")
    ax.set_title(p.stem.replace("importance_", ""), fontsize=9)
    ax.tick_params(labelsize=7)
fig.suptitle("Random-Forest feature importance (top 12)", y=1.02)
fig.tight_layout(); fig.savefig(F / "fig5_importance.png", bbox_inches="tight")
plt.close(fig)

# ---- 6. physiology by sleep stage (both sensors) ----
ap = pd.read_csv(S / "apple_epoch_features.csv")
rd = pd.read_csv(S / "radar_epoch_features.csv")
order = ["Wake", "N1", "N2", "N3", "REM"]
pairs = [(ap, "mo_act_log", "Watch: log motion activity"),
         (ap, "hr_absdiff_mean", "Watch: HR variability proxy (bpm)"),
         (rd, "rel_resp_best", "Radar: relative respiratory power"),
         (rd, "resp_env_cv_best", "Radar: respiratory amplitude CV"),
         (rd, "td_act_mean", "Radar: log body motion"),
         (rd, "rel_card_mean", "Radar: relative cardiac power")]
fig, axes = plt.subplots(2, 3, figsize=(13, 6.5))
for ax, (df, col, title) in zip(axes.ravel(), pairs):
    data = [df[df.stage5 == s][col].dropna().values for s in order]
    bp = ax.boxplot(data, tick_labels=order, showfliers=False, patch_artist=True)
    for b in bp["boxes"]:
        b.set_facecolor("#55A868"); b.set_alpha(.7)
    ax.set_title(title, fontsize=9)
fig.suptitle("Physiological separation of sleep stages by feature", y=1.01)
fig.tight_layout(); fig.savefig(F / "fig6_physiology.png", bbox_inches="tight")
plt.close(fig)

# ---- 7. subject-level clinical scatter ----
sb = pd.read_csv(S / "radar_subject_features.csv")
fig, axes = plt.subplots(1, 4, figsize=(14, 3.4))
for ax, (x, y) in zip(axes, [("BMI", "AHI"), ("Age", "AHI"),
                             ("lmi", "AHI"), ("Age", "sleep_eff")]):
    ax.scatter(sb[x], sb[y], c=sb["insomniac"].map({0: "#4C72B0", 1: "#C44E52"}), s=28)
    m, b = np.polyfit(sb[x], sb[y], 1)
    xs = np.linspace(sb[x].min(), sb[x].max(), 20)
    ax.plot(xs, m * xs + b, "k--", lw=1)
    from scipy import stats as st
    r, pv = st.spearmanr(sb[x], sb[y])
    ax.set_xlabel(x); ax.set_ylabel(y)
    ax.set_title(f"{y} vs {x}\nSpearman r={r:+.2f}, p={pv:.3f}", fontsize=8)
axes[0].axhline(5, c="r", ls=":", lw=1)
axes[0].text(sb.BMI.min(), 5.1, "AHI=5 clinical OSA threshold (no subject reaches it)",
             fontsize=6, color="r")
fig.suptitle("Dataset B cohort: clinical variables (red = insomnia label)", y=1.04)
fig.tight_layout(); fig.savefig(F / "fig7_clinical.png", bbox_inches="tight")
plt.close(fig)

# ---- 8. hypnogram: true vs predicted ----
pr = pd.read_csv(R / "predictions_B_3.csv") if (R / "predictions_B_3.csv").exists() \
    else pd.read_csv(R / "predictions_A_3.csv")
s = pr.subject.iloc[0]
d = pr[pr.subject == s].reset_index(drop=True)
mp = {"Wake": 2, "REM": 1, "NREM": 0}
fig, ax = plt.subplots(figsize=(12, 2.8))
ax.step(d.index * 0.5 / 60, d.y_true.map(mp), where="post", lw=1.2, label="PSG truth")
mcol = "RandomForest" if "RandomForest" in d.columns else d.columns[0]
ax.step(d.index * 0.5 / 60, d[mcol].map(mp), where="post", lw=1.0, alpha=.7,
        label=f"predicted ({mcol})")
ax.set_yticks([0, 1, 2]); ax.set_yticklabels(["NREM", "REM", "Wake"])
ax.set_xlabel("hours into recording"); ax.legend(fontsize=8)
ax.set_title(f"Hypnogram, subject {s}: PSG ground truth vs model prediction")
fig.tight_layout(); fig.savefig(F / "fig8_hypnogram.png", bbox_inches="tight")
plt.close(fig)

print("figures written to", F)
for p in sorted(F.glob("*.png")):
    print("  ", p.name)
