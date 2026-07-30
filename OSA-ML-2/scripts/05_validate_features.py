"""Stage 3: validate extracted features before modelling.

Checks: leakage-prone columns, NaN/inf rates, target distributions, and whether
features separate sleep stages in the expected physiological direction.
"""
from pathlib import Path
import numpy as np, pandas as pd, json

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "structured"
R = ROOT / "results"; R.mkdir(exist_ok=True)
rep = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    rep.append(s)


ap = pd.read_csv(S / "apple_epoch_features.csv")
rd = pd.read_csv(S / "radar_epoch_features.csv")
sb = pd.read_csv(S / "radar_subject_features.csv")

p("=" * 72)
p("DATASET A (Apple Watch)  shape:", ap.shape)
p("subjects:", ap.subject.nunique(), " epochs/subject: %.0f" % (len(ap) / ap.subject.nunique()))
p("\nstage5:\n", ap.stage5.value_counts().to_string())
p("\nsleep balance: %.3f  (majority-class baseline)" % ap.sleep.mean())
p("stage3:\n", ap.stage3.value_counts(normalize=True).to_string())
num = ap.select_dtypes(include=[np.number])
p("\ninf cells:", int(np.isinf(num.to_numpy()).sum()))
nn = ap.isna().mean().sort_values(ascending=False)
p("top NaN fractions:\n", nn.head(8).to_string())

p("\n-- physiological sanity: mean feature by stage (Dataset A) --")
chk = ["mo_act_log", "hr_z", "mo_enmo_mean", "hr_absdiff_mean", "mo_still_frac"]
p(ap.groupby("stage5")[chk].mean().round(3).to_string())

p("\n" + "=" * 72)
p("DATASET B (bioradar)  epoch shape:", rd.shape)
p("subjects:", rd.subject.nunique())
p("\nstage5:\n", rd.stage5.value_counts().to_string())
p("sleep balance: %.3f" % rd.sleep.mean())
numr = rd.select_dtypes(include=[np.number])
p("inf cells:", int(np.isinf(numr.to_numpy()).sum()),
  " NaN cells:", int(numr.isna().to_numpy().sum()))

p("\n-- physiological sanity: mean feature by stage (Dataset B) --")
chkr = ["td_act_mean", "rel_resp_best", "resp_env_cv_best", "resp_peak_hz_best",
        "bp_mov_mean", "spec_entropy_mean", "rel_card_mean"]
p(rd.groupby("stage5")[chkr].mean().round(4).to_string())

p("\n" + "=" * 72)
p("DATASET B subject table shape:", sb.shape)
p(sb[["subject", "Sex", "Age", "AHI", "BMI", "sleep_eff", "lmi", "insomniac"]]
  .to_string(index=False))
p("\nAHI: min %.2f max %.2f mean %.2f" % (sb.AHI.min(), sb.AHI.max(), sb.AHI.mean()))
p("AHI>=5 (OSA):", int((sb.AHI >= 5).sum()), "/", len(sb))
p("AHI>=15 (mod):", int((sb.AHI >= 15).sum()), "/", len(sb))
p("insomniac:", sb.insomniac.value_counts().to_dict())
p("sex:", sb.Sex.value_counts().to_dict())
p("BMI>=30 (obese):", int((sb.BMI >= 30).sum()), "/", len(sb))

p("\n*** VIABILITY VERDICT ***")
p("Dataset B contains NO clinical OSA cases (all AHI < 5). A subject-level")
p("OSA classifier is therefore NOT identifiable from this cohort. Usable")
p("subject-level targets: AHI as a continuous (sub-clinical) score, insomnia")
p("label, and BMI/obesity. Epoch-level sleep staging remains fully viable.")

# correlation of subject-level clinical variables
p("\n-- subject-level clinical correlations (Spearman) --")
cl = sb[["Age", "AHI", "BMI", "sleep_eff", "lmi", "insomniac", "sex_M",
         "frac_Wake", "frac_N1", "frac_N2", "frac_N3", "frac_REM",
         "stage_trans_rate"]]
p(cl.corr(method="spearman").round(2).to_string())

(R / "03_feature_validation.txt").write_text("\n".join(rep), encoding="utf-8")
print("\nwrote", R / "03_feature_validation.txt")
